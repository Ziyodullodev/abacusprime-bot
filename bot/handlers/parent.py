from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.models import Student
from apps.competitions.services import students as svc
from apps.competitions.services.errors import ServiceError
from apps.core.models import Organizer
from bot import keyboards, texts
from bot.callbacks import ChildCb
from bot.filters import FREE_TEXT, ParentAccess
from bot.states import ParentLookup
from bot.utils import db, safe_edit, send_main_menu

router = Router(name="parent")
router.message.filter(ParentAccess())
router.callback_query.filter(ParentAccess())


def _child_text(student: Student) -> str:
    participations = list(svc.student_participations(student))
    return texts.student_card(student, for_teacher=False) + "\n" + texts.participation_lines(participations)


@router.message(F.text == texts.BTN_FIND_CHILD)
async def ask_code(message: Message, state: FSMContext, organizer: Organizer):
    await state.set_state(ParentLookup.code)
    await message.answer(
        texts.ASK_CODE.format(example=f"{organizer.code_prefix}-7K3M9"),
        reply_markup=keyboards.cancel_menu(),
    )


@router.message(ParentLookup.code, FREE_TEXT)
async def lookup(message: Message, state: FSMContext, user: TelegramUser, teacher: Teacher | None):
    def run():
        student = svc.find_student_by_code(user, message.text)
        return student, _child_text(student)

    try:
        student, text = await db(run)()
    except ServiceError as exc:
        await message.answer(f"❗️ {exc.message}")
        return
    await state.clear()
    await message.answer(text, reply_markup=keyboards.child_actions(student.id))
    await send_main_menu(message, user, teacher, "Farzand «Farzandlarim» bo'limiga saqlandi ✅")


@router.message(F.text == texts.BTN_MY_CHILDREN)
async def my_children(message: Message, state: FSMContext, user: TelegramUser):
    await state.clear()
    children = await db(lambda: list(svc.parent_children(user)))()
    if not children:
        await message.answer(texts.NO_CHILDREN)
        return
    await message.answer("👶 <b>Farzandlarim</b>", reply_markup=keyboards.children(children))


@router.callback_query(ChildCb.filter(F.action == "view"))
async def child_view(callback: CallbackQuery, callback_data: ChildCb, user: TelegramUser):
    def run():
        student = svc.get_parent_child(user, callback_data.student_id)
        return _child_text(student)

    try:
        text = await db(run)()
    except ServiceError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    await safe_edit(callback.message, text, keyboards.child_actions(callback_data.student_id))
    await callback.answer("Yangilandi")


@router.callback_query(ChildCb.filter(F.action == "unlink"))
async def child_unlink(callback: CallbackQuery, callback_data: ChildCb, user: TelegramUser):
    await db(svc.unlink_child)(user, callback_data.student_id)
    await callback.message.edit_text("➖ Ro'yxatingizdan olib tashlandi. Kod orqali qayta qo'shishingiz mumkin.")
    await callback.answer()
