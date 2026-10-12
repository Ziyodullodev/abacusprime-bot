"""Majburiy obuna: foydalanuvchi faol Telegram kanallarga a'zo bo'lmaguncha botdan foydalana olmaydi.

Instagram tekshirilmaydi (texnik imkoni yo'q) — faqat havola ko'rsatiladi.
Admin'lar tekshirilmaydi.
"""
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message, TelegramObject

from apps.core import channels as channel_service
from apps.core.models import Organizer, RequiredChannel
from bot import keyboards, texts
from bot.callbacks import SubCheckCb
from bot.utils import db

logger = logging.getLogger(__name__)

MEMBER_STATUSES = {"creator", "administrator", "member"}


class SubscriptionChecker:
    def __init__(self, channels_ttl: float = 60, member_ttl: float = 600):
        self.channels_ttl = channels_ttl
        self.member_ttl = member_ttl
        self._channels: dict[int, tuple[float, list[RequiredChannel]]] = {}
        self._verified_until: dict[int, float] = {}

    def invalidate(self) -> None:
        """Kanallar ro'yxati o'zgarganda chaqiriladi: hamma qayta tekshiriladi."""
        self._channels.clear()
        self._verified_until.clear()

    async def channels(self, organizer: Organizer) -> list[RequiredChannel]:
        cached = self._channels.get(organizer.id)
        if cached and cached[0] > time.monotonic():
            return cached[1]
        channels = await db(channel_service.list_channels)(organizer)
        self._channels[organizer.id] = (time.monotonic() + self.channels_ttl, channels)
        return channels

    async def _is_member(self, bot: Bot, channel: RequiredChannel, user_id: int) -> bool:
        try:
            member = await bot.get_chat_member(channel.chat_id, user_id)
        except TelegramAPIError as exc:
            # Bot kanaldan chiqarilgan yoki admin emas — foydalanuvchini bloklamaymiz.
            logger.warning("Kanal %s (%s) a'zoligini tekshirib bo'lmadi: %s", channel.title, channel.chat_id, exc)
            return True
        if member.status in MEMBER_STATUSES:
            return True
        return member.status == "restricted" and bool(getattr(member, "is_member", False))

    async def missing(self, bot: Bot, organizer: Organizer, user_id: int) -> list[RequiredChannel]:
        """Obuna bo'linmagan Telegram kanallar. Bo'sh ro'yxat — hammasi joyida."""
        if self._verified_until.get(user_id, 0) > time.monotonic():
            return []
        telegram = [c for c in await self.channels(organizer) if c.kind == RequiredChannel.Kind.TELEGRAM]
        missing = [c for c in telegram if not await self._is_member(bot, c, user_id)]
        if not missing:
            self._verified_until[user_id] = time.monotonic() + self.member_ttl
        return missing


class SubscriptionMiddleware(BaseMiddleware):
    def __init__(self, checker: SubscriptionChecker):
        self.checker = checker

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("user")
        message = event.message if isinstance(event, CallbackQuery) else event
        if user is None or user.is_admin or not isinstance(message, Message) or message.chat.type != "private":
            return await handler(event, data)

        organizer: Organizer = data["organizer"]
        bot: Bot = data["bot"]
        missing = await self.checker.missing(bot, organizer, user.telegram_id)
        if not missing:
            return await handler(event, data)

        is_check = isinstance(event, CallbackQuery) and event.data == SubCheckCb().pack()
        if is_check:
            await event.answer(texts.SUBSCRIBE_NOT_YET, show_alert=True)
            return None

        instagram = [c for c in await self.checker.channels(organizer) if c.kind == RequiredChannel.Kind.INSTAGRAM]
        text = texts.SUBSCRIBE_REQUIRED + (texts.SUBSCRIBE_INSTAGRAM_NOTE if instagram else "")
        await message.answer(text, reply_markup=keyboards.subscribe([*missing, *instagram]))
        if isinstance(event, CallbackQuery):
            await event.answer()
        return None
