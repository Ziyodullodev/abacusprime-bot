from aiogram import F
from aiogram.filters import Filter

from apps.accounts.models import Teacher
from bot import texts

# Holat (FSM) ichidagi erkin matn: menyu tugmalari bundan mustasno, ular o'z handleriga tushadi.
FREE_TEXT = F.text & ~F.text.in_(texts.MENU_BUTTONS) & ~F.text.startswith("/")


class ApprovedTeacher(Filter):
    async def __call__(self, event, teacher: Teacher | None = None) -> bool:
        return bool(teacher and teacher.is_approved)
