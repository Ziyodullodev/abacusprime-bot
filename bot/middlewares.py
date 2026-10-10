from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User
from asgiref.sync import sync_to_async
from django.db import close_old_connections

from apps.accounts import services as accounts


def _load_context(organizer_slug: str, tg_user: User) -> dict[str, Any]:
    close_old_connections()  # uzoq ishlaydigan jarayonda eskirgan DB ulanishlarini tozalash
    organizer = accounts.get_organizer(organizer_slug)
    user = accounts.sync_tg_user(organizer, tg_user.id, tg_user.full_name, tg_user.username)
    teacher = accounts.get_teacher(user)
    return {"organizer": organizer, "user": user, "teacher": teacher}


class UserContextMiddleware(BaseMiddleware):
    """Har bir update uchun: organizer, user (TelegramUser) va teacher (yoki None) ni handlerga uzatadi."""

    def __init__(self, organizer_slug: str):
        self.organizer_slug = organizer_slug

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: User | None = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot:
            return None
        context = await sync_to_async(_load_context)(self.organizer_slug, tg_user)
        if context["user"].is_blocked:
            return None
        data.update(context)
        return await handler(event, data)
