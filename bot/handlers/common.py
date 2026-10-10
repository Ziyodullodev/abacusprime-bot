from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from apps.accounts.models import TelegramUser, Teacher
from apps.core.models import Organizer
from bot import texts
from bot.texts import h
from bot.utils import send_main_menu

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
