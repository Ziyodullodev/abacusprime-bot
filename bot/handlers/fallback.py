from aiogram import Router
from aiogram.types import CallbackQuery, Message

from apps.accounts.models import TelegramUser, Teacher
from bot import texts
from bot.utils import send_main_menu

# Eng oxirida ulanadi: hech bir handler ushlamagan xabarlar uchun.
router = Router(name="fallback")


@router.message()
async def unknown_message(message: Message, user: TelegramUser, teacher: Teacher | None):
    await send_main_menu(message, user, teacher, texts.UNKNOWN)


@router.callback_query()
async def stale_callback(callback: CallbackQuery):
    await callback.answer("Bu tugma eskirgan. /menu ni bosing.", show_alert=True)
