import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from apps.accounts import services as accounts
from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.services.errors import ServiceError
from apps.core.models import Organizer
from bot import keyboards, texts
from bot.callbacks import TeacherReviewCb
from bot.texts import h
from bot.utils import db

logger = logging.getLogger(__name__)
router = Router(name="admin")


@router.message(F.text == texts.BTN_ADMIN_PENDING)
async def pending_list(message: Message, state: FSMContext, user: TelegramUser, organizer: Organizer):
    if not user.is_admin:
        return
    await state.clear()
    teachers = await db(lambda: list(accounts.pending_teachers(organizer)))()
    if not teachers:
        await message.answer("Kutilayotgan arizalar yo'q ✅")
        return
    await message.answer(f"Kutilayotgan arizalar: <b>{len(teachers)}</b>")
    for teacher in teachers[:30]:
        await message.answer(texts.teacher_application(teacher), reply_markup=keyboards.teacher_review(teacher.id))


@router.callback_query(TeacherReviewCb.filter())
async def review(callback: CallbackQuery, callback_data: TeacherReviewCb, bot: Bot, user: TelegramUser):
    try:
        teacher, changed = await db(accounts.review_teacher)(user, callback_data.teacher_id, callback_data.approve)
    except ServiceError as exc:
        await callback.answer(exc.message, show_alert=True)
        return

    status_label = "✅ Tasdiqlandi" if teacher.status == Teacher.Status.APPROVED else "❌ Rad etildi"
    reviewer = await db(lambda: teacher.reviewed_by and teacher.reviewed_by.full_name)()
    await callback.message.edit_text(
        f"{callback.message.html_text}\n\n<b>{status_label}</b> — {h(reviewer or '')}",
        reply_markup=None,
    )
    if not changed:
        await callback.answer("Bu ariza allaqachon ko'rib chiqilgan.", show_alert=True)
        return
    await callback.answer(status_label)

    text = texts.REG_APPROVED if teacher.status == Teacher.Status.APPROVED else texts.REG_REJECTED
    try:
        await bot.send_message(
            teacher.user.telegram_id, text, reply_markup=keyboards.main_menu(teacher.user, teacher)
        )
    except TelegramAPIError:
        logger.exception("Ustozga (%s) javob yuborib bo'lmadi", teacher.user.telegram_id)
