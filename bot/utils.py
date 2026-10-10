from asgiref.sync import sync_to_async
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message

from apps.accounts.models import TelegramUser, Teacher
from bot import keyboards, texts

db = sync_to_async


async def send_main_menu(message: Message, user: TelegramUser, teacher: Teacher | None, text: str = texts.MAIN_MENU):
    await message.answer(text, reply_markup=keyboards.main_menu(user, teacher))


async def safe_edit(message: Message, text: str, reply_markup=None) -> None:
    """edit_text, lekin matn o'zgarmagan bo'lsa Telegram xatosini e'tiborsiz qoldiradi."""
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc):
            raise
