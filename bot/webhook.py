"""Webhook rejimi: Telegram update'ini (JSON) aiogram dispatcher'ga uzatadi.

WSGI (gunicorn) sinxron, aiogram esa async — shuning uchun har bir so'rovda
asyncio.run ishlatiladi. Dispatcher jarayon ichida keshlangan (FSM saqlanadi),
Bot esa har so'rovda yangi (aiohttp sessiyasi shu loop'ga bog'lanadi)."""
import asyncio

from aiogram.types import Update

from bot.main import build_bot, get_dispatcher


async def _process(data: dict) -> None:
    bot = build_bot()
    try:
        update = Update.model_validate(data, context={"bot": bot})
        await get_dispatcher().feed_update(bot, update)
    finally:
        await bot.session.close()


def process_update(data: dict) -> None:
    asyncio.run(_process(data))
