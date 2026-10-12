from aiogram import F
from aiogram.filters import Filter

from apps.accounts.models import TelegramUser, Teacher
from bot import texts

# Holat (FSM) ichidagi erkin matn: menyu tugmalari bundan mustasno, ular o'z handleriga tushadi.
FREE_TEXT = F.text & ~F.text.in_(texts.MENU_BUTTONS) & ~F.text.startswith("/")


class ApprovedTeacher(Filter):
    async def __call__(self, event, teacher: Teacher | None = None) -> bool:
        return bool(teacher and teacher.is_approved)


class ParentAccess(Filter):
    """Farzand bo'limlari: faqat ota-ona roli. Ustoz va adminlarga ko'rsatilmaydi."""

    async def __call__(self, event, user: TelegramUser | None = None, teacher: Teacher | None = None) -> bool:
        if user is None or teacher is not None or user.is_admin:
            return False
        return user.role == TelegramUser.Role.PARENT


class IsAdmin(Filter):
    async def __call__(self, event, user: TelegramUser | None = None) -> bool:
        return bool(user and user.is_admin)
