from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from apps.accounts import services as accounts
from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.services.errors import ServiceError
from apps.core.models import Organizer
from bot import keyboards, texts
from bot.callbacks import RoleCb, SubCheckCb
from bot.handlers.teacher_register import begin_registration
from bot.texts import h
from bot.utils import db, send_main_menu

router = Router(name="common")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher | None, organizer: Organizer):
    await state.clear()
    text = texts.WELCOME.format(name=h(message.from_user.first_name), organizer=h(organizer.name))
    await send_main_menu(message, user, teacher, text)


@router.message(Command("cancel"), StateFilter("*"))
@router.message(F.text == texts.BTN_CANCEL, StateFilter("*"))
async def cancel(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher | None):
    await state.clear()
    await send_main_menu(message, user, teacher, texts.CANCELLED)


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher | None):
    await state.clear()
    await send_main_menu(message, user, teacher)


@router.message(Command("role"))
async def cmd_role(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher | None):
    """Rolni qayta tanlash (masalan, ota-ona noto'g'ri tanlagan bo'lsa)."""
    await state.clear()
    try:
        await db(accounts.reset_role)(user, teacher)
    except ServiceError as exc:
        await send_main_menu(message, user, teacher, exc.message)
        return
    await send_main_menu(message, user, teacher, "Rolni qayta tanlang.")


@router.callback_query(RoleCb.filter())
async def choose_role(
    callback: CallbackQuery, callback_data: RoleCb, state: FSMContext, user: TelegramUser, teacher: Teacher | None,
):
    await callback.answer()
    if not accounts.needs_role_choice(user, teacher):  # eski tugma qayta bosildi
        await callback.message.edit_reply_markup(reply_markup=None)
        await send_main_menu(callback.message, user, teacher)
        return

    if callback_data.role == TelegramUser.Role.PARENT:
        await db(accounts.set_role)(user, TelegramUser.Role.PARENT)
        await callback.message.edit_text(texts.ROLE_PARENT_CHOSEN)
        await send_main_menu(callback.message, user, teacher)
        return

    # Ustoz: rol ariza yuborilganda saqlanadi; bekor qilsa — rol tanlashga qaytadi.
    await callback.message.edit_text("👨‍🏫 Ustoz sifatida ro'yxatdan o'tish")
    await begin_registration(callback.message, state)


@router.message(F.text == texts.BTN_CONTACT_ADMIN)
async def contact_admin(message: Message, state: FSMContext, organizer: Organizer):
    await state.clear()
    contacts = await db(accounts.admin_contacts)(organizer)
    text = texts.admin_contacts(contacts) if contacts else texts.NO_CONTACTS
    await message.answer(text, reply_markup=keyboards.contact_links(contacts))


@router.callback_query(SubCheckCb.filter())
async def subscription_checked(callback: CallbackQuery, user: TelegramUser, teacher: Teacher | None):
    # Bu yerga faqat obuna tasdiqlangandan keyin yetib keladi (SubscriptionMiddleware).
    await callback.answer(texts.SUBSCRIBE_OK)
    await callback.message.edit_text(texts.SUBSCRIBE_OK)
    await send_main_menu(callback.message, user, teacher)
