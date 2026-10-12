import logging
import re

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Chat, Message, MessageOriginChannel

from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.services.errors import ServiceError
from apps.core import channels as channel_service
from apps.core.models import Organizer
from bot import keyboards, texts
from bot.callbacks import ChannelCb
from bot.filters import FREE_TEXT, IsAdmin
from bot.states import AddChannel
from bot.subscription import SubscriptionChecker
from bot.texts import h
from bot.utils import db, safe_edit, send_main_menu

logger = logging.getLogger(__name__)
router = Router(name="admin_channels")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

_TG_LINK_RE = re.compile(r"^(?:https?://)?(?:t\.me|telegram\.me)/([A-Za-z0-9_]{4,32})/?$")


def _channels_text(channels) -> str:
    if not channels:
        return texts.CHANNELS_EMPTY
    lines = ["📢 <b>Majburiy kanallar</b>\n"]
    for c in channels:
        note = "a'zolik tekshiriladi" if c.kind == "telegram" else "tekshirilmaydi, faqat havola"
        icon = "📢" if c.kind == "telegram" else "📸"
        lines.append(f"{icon} {h(c.title)} — <i>{note}</i>")
    lines.append("\n🗑 — o'chirish")
    return "\n".join(lines)


async def _render(organizer: Organizer):
    channels = await db(channel_service.list_channels)(organizer)
    return _channels_text(channels), keyboards.channels_admin(channels)


@router.message(F.text == texts.BTN_ADMIN_CHANNELS)
async def channels_list(message: Message, state: FSMContext, organizer: Organizer):
    await state.clear()
    text, markup = await _render(organizer)
    await message.answer(text, reply_markup=markup)


@router.callback_query(ChannelCb.filter(F.action == "delete"))
async def channel_delete(
    callback: CallbackQuery, callback_data: ChannelCb, organizer: Organizer, subscription: SubscriptionChecker,
):
    await db(channel_service.delete_channel)(organizer, callback_data.channel_id)
    subscription.invalidate()
    text, markup = await _render(organizer)
    await safe_edit(callback.message, text, markup)
    await callback.answer(texts.DELETED)


@router.callback_query(ChannelCb.filter(F.action == "add_tg"))
async def channel_add_tg(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddChannel.telegram)
    await callback.message.answer(texts.CHANNEL_ADD_TG, reply_markup=keyboards.cancel_menu())
    await callback.answer()


@router.callback_query(ChannelCb.filter(F.action == "add_ig"))
async def channel_add_ig(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddChannel.instagram)
    await callback.message.answer(texts.CHANNEL_ADD_IG, reply_markup=keyboards.cancel_menu())
    await callback.answer()


async def _resolve_chat(bot: Bot, message: Message) -> Chat:
    if isinstance(message.forward_origin, MessageOriginChannel):
        return await bot.get_chat(message.forward_origin.chat.id)
    raw = (message.text or "").strip()
    match = _TG_LINK_RE.match(raw)
    username = match.group(1) if match else raw.lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9_]{4,32}", username):
        raise ServiceError("Kanaldan post forward qiling yoki @username yuboring.")
    try:
        return await bot.get_chat(f"@{username}")
    except TelegramAPIError as exc:
        raise ServiceError("Kanal topilmadi. Username to'g'riligini va bot kanalga qo'shilganini tekshiring.") from exc


async def _channel_url(bot: Bot, chat: Chat) -> str:
    if chat.username:
        return f"https://t.me/{chat.username}"
    if chat.invite_link:
        return chat.invite_link
    try:
        return await bot.export_chat_invite_link(chat.id)
    except TelegramAPIError as exc:
        raise ServiceError("Yopiq kanal uchun taklif havolasini olib bo'lmadi. Botga «Invite users» huquqini bering.") from exc


@router.message(AddChannel.telegram, FREE_TEXT | F.forward_origin)
async def channel_add_tg_save(
    message: Message, state: FSMContext, bot: Bot, organizer: Organizer, user: TelegramUser,
    teacher: Teacher | None, subscription: SubscriptionChecker,
):
    try:
        chat = await _resolve_chat(bot, message)
        if chat.type != "channel":
            raise ServiceError("Bu kanal emas. Faqat Telegram kanal qo'shish mumkin.")
        try:
            me = await bot.get_chat_member(chat.id, bot.id)
        except TelegramAPIError as exc:
            raise ServiceError("Bot bu kanalga qo'shilmagan. Avval botni kanalga admin qiling.") from exc
        if me.status != "administrator":
            raise ServiceError("Bot kanalda admin emas. Botni kanalga admin qilib, qayta urinib ko'ring.")
        url = await _channel_url(bot, chat)
        channel = await db(channel_service.add_telegram_channel)(organizer, chat.id, chat.title or url, url)
    except ServiceError as exc:
        await message.answer(f"❗️ {exc.message}")
        return

    subscription.invalidate()
    await state.clear()
    await send_main_menu(message, user, teacher, f"✅ «{h(channel.title)}» qo'shildi.")
    text, markup = await _render(organizer)
    await message.answer(text, reply_markup=markup)


@router.message(AddChannel.instagram, FREE_TEXT)
async def channel_add_ig_save(
    message: Message, state: FSMContext, organizer: Organizer, user: TelegramUser,
    teacher: Teacher | None, subscription: SubscriptionChecker,
):
    try:
        channel = await db(channel_service.add_instagram)(organizer, message.text)
    except ServiceError as exc:
        await message.answer(f"❗️ {exc.message}")
        return
    subscription.invalidate()
    await state.clear()
    await send_main_menu(message, user, teacher, f"✅ Instagram {h(channel.title)} qo'shildi.")
    text, markup = await _render(organizer)
    await message.answer(text, reply_markup=markup)
