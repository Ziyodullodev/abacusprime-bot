import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, ErrorEvent
from django.conf import settings

from apps.broadcasts.services import mark_interrupted
from bot import texts
from bot.handlers import build_router
from bot.utils import db
from bot.middlewares import UserContextMiddleware
from bot.subscription import SubscriptionChecker, SubscriptionMiddleware

logger = logging.getLogger(__name__)


def build_storage() -> BaseStorage:
    if settings.REDIS_URL:
        from aiogram.fsm.storage.redis import RedisStorage

        return RedisStorage.from_url(settings.REDIS_URL)
    logger.warning("REDIS_URL yo'q — FSM xotirada saqlanadi (qayta ishga tushganda holatlar yo'qoladi).")
    return MemoryStorage()


def build_dispatcher(storage: BaseStorage | None = None) -> Dispatcher:
    dp = Dispatcher(storage=storage or build_storage())
    subscription = SubscriptionChecker()
    dp["subscription"] = subscription  # handlerlarga `subscription` sifatida uzatiladi
    for observer in (dp.message, dp.callback_query):
        observer.outer_middleware(UserContextMiddleware(settings.BOT_ORGANIZER_SLUG))
        observer.outer_middleware(SubscriptionMiddleware(subscription))
    dp.include_router(build_router())

    @dp.errors()
    async def on_error(event: ErrorEvent):
        logger.exception("Update ishlovida xato", exc_info=event.exception)
        update = event.update
        try:
            if update.message:
                await update.message.answer(texts.ERROR)
            elif update.callback_query:
                await update.callback_query.answer(texts.ERROR, show_alert=True)
        except Exception:  # noqa: BLE001 - xato haqida xabar berishning o'zi yiqilmasin
            pass
        return True

    return dp


def build_bot() -> Bot:
    if not settings.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN sozlanmagan (.env faylini tekshiring).")
    return Bot(settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


_cached_dispatcher: Dispatcher | None = None


def get_dispatcher() -> Dispatcher:
    """Webhook rejimi uchun jarayon ichida bitta dispatcher (FSM holati shunda saqlanadi).
    Gunicorn 1 worker bilan ishlaganda FSM updatelar orasida saqlanadi."""
    global _cached_dispatcher
    if _cached_dispatcher is None:
        _cached_dispatcher = build_dispatcher()
    return _cached_dispatcher


async def run_polling() -> None:
    bot = build_bot()
    dp = build_dispatcher()
    interrupted = await db(mark_interrupted)()
    if interrupted:
        logger.warning("%s ta yarim qolgan xabar yuborish 'uzildi' deb belgilandi", interrupted)
    await bot.set_my_commands([
        BotCommand(command="start", description="Boshlash"),
        BotCommand(command="menu", description="Asosiy menyu"),
        BotCommand(command="cancel", description="Bekor qilish"),
        BotCommand(command="role", description="Rolni qayta tanlash"),
    ])
    me = await bot.get_me()
    logger.info("Bot ishga tushdi: @%s", me.username)
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
