import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from apps.accounts import services as accounts
from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.services.errors import ServiceError
from apps.competitions.services.students import clean_full_name
from apps.core.models import Organizer, Region
from bot import keyboards, texts
from bot.callbacks import ConfirmCb, RegionCb
from bot.filters import FREE_TEXT
from bot.states import TeacherRegistration
from bot.texts import h
from bot.utils import db, send_main_menu

logger = logging.getLogger(__name__)
router = Router(name="teacher_register")


@router.message(F.text == texts.BTN_APPLICATION_STATUS)
async def application_status(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher | None):
    await state.clear()
    status_text = {
        Teacher.Status.PENDING: texts.REG_PENDING,
        Teacher.Status.APPROVED: texts.REG_APPROVED,
        Teacher.Status.REJECTED: texts.REG_REJECTED,
    }
    text = status_text[teacher.status] if teacher else "Siz hali ariza topshirmagansiz."
    await send_main_menu(message, user, teacher, text)


@router.message(F.text == texts.BTN_BECOME_TEACHER)
async def start_registration(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher | None):
    if teacher and teacher.status != Teacher.Status.REJECTED:
        await application_status(message, state, user, teacher)
        return
    await begin_registration(message, state)


async def begin_registration(message: Message, state: FSMContext) -> None:
    await state.set_state(TeacherRegistration.full_name)
    await message.answer(texts.REG_ASK_NAME, reply_markup=keyboards.cancel_menu())


@router.message(TeacherRegistration.full_name, FREE_TEXT)
async def reg_full_name(message: Message, state: FSMContext):
    try:
        name = clean_full_name(message.text)
    except ServiceError as exc:
        await message.answer(exc.message)
        return
    await state.update_data(full_name=name)
    await state.set_state(TeacherRegistration.phone)
    await message.answer(texts.REG_ASK_PHONE, reply_markup=keyboards.contact_menu())


@router.message(TeacherRegistration.phone, F.contact)
@router.message(TeacherRegistration.phone, FREE_TEXT)
async def reg_phone(message: Message, state: FSMContext, organizer: Organizer):
    if message.contact:
        if message.contact.user_id != message.from_user.id:
            await message.answer(texts.REG_WRONG_CONTACT)
            return
        raw = message.contact.phone_number
    else:
        raw = message.text
    try:
        phone = accounts.clean_phone(raw)
    except ServiceError as exc:
        await message.answer(exc.message)
        return
    await state.update_data(phone=phone)
    await state.set_state(TeacherRegistration.region)
    regions = await db(accounts.registration_regions)(organizer)
    await message.answer("✅", reply_markup=keyboards.cancel_menu())
    await message.answer(texts.REG_ASK_REGION, reply_markup=keyboards.regions(regions))


@router.callback_query(TeacherRegistration.region, RegionCb.filter())
async def reg_region(callback: CallbackQuery, callback_data: RegionCb, state: FSMContext):
    region = await db(Region.objects.filter(id=callback_data.region_id).first)()
    if region is None:
        await callback.answer("Hudud topilmadi", show_alert=True)
        return
    await state.update_data(region_id=region.id, region_name=region.name)
    await state.set_state(TeacherRegistration.center_name)
    await callback.message.edit_text(f"📍 {h(region.name)}")
    await callback.message.answer(texts.REG_ASK_CENTER)
    await callback.answer()


@router.message(TeacherRegistration.center_name, FREE_TEXT)
async def reg_center(message: Message, state: FSMContext):
    center = " ".join(message.text.split())
    if len(center) < 2:
        await message.answer("O'quv markazi nomi juda qisqa.")
        return
    await state.update_data(center_name=center[:200])
    await state.set_state(TeacherRegistration.confirm)
    data = await state.get_data()
    await message.answer(
        texts.teacher_application_preview(data, data["region_name"]),
        reply_markup=keyboards.confirm(yes="✅ Yuborish"),
    )


@router.callback_query(TeacherRegistration.confirm, ConfirmCb.filter())
async def reg_confirm(
    callback: CallbackQuery, callback_data: ConfirmCb, state: FSMContext, bot: Bot,
    user: TelegramUser, organizer: Organizer,
):
    data = await state.get_data()
    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()

    if callback_data.action != "yes":
        teacher = await db(accounts.get_teacher)(user)
        await send_main_menu(callback.message, user, teacher, texts.CANCELLED)
        return

    try:
        teacher = await db(accounts.submit_teacher_application)(
            user,
            full_name=data["full_name"],
            phone=data["phone"],
            region_id=data["region_id"],
            center_name=data["center_name"],
        )
    except ServiceError as exc:
        teacher = await db(accounts.get_teacher)(user)
        await send_main_menu(callback.message, user, teacher, exc.message)
        return

    await send_main_menu(callback.message, user, teacher, texts.REG_SUBMITTED)
    await notify_admins(bot, organizer, teacher)


async def notify_admins(bot: Bot, organizer: Organizer, teacher: Teacher) -> None:
    teacher = await db(Teacher.objects.select_related("user", "region").get)(id=teacher.id)
    admins = await db(lambda: list(accounts.admin_users(organizer)))()
    if not admins:
        logger.warning("Ustoz arizasi #%s: bot adminlari yo'q (BOT_ADMIN_IDS ni sozlang)", teacher.id)
        return
    for admin in admins:
        try:
            await bot.send_message(
                admin.telegram_id,
                texts.teacher_application(teacher),
                reply_markup=keyboards.teacher_review(teacher.id),
            )
        except TelegramAPIError:
            logger.exception("Adminga (%s) xabar yuborib bo'lmadi", admin.telegram_id)


@router.message(TeacherRegistration.region)
async def reg_region_hint(message: Message):
    await message.answer("Iltimos, hududni yuqoridagi tugmalardan tanlang 👆")


@router.message(TeacherRegistration.confirm)
async def reg_confirm_hint(message: Message):
    await message.answer("Iltimos, yuqoridagi tugmalardan birini bosing 👆")

