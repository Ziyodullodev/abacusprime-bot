"""Ommaviy xabar yuborish: copyMessage orqali, Telegram limitlariga rioya qilgan holda (fon vazifasi)."""
import asyncio
import logging
import time

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError, TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter,
)

from apps.broadcasts import services as bc
from apps.broadcasts.models import Broadcast
from apps.core.models import Organizer
from bot import keyboards
from bot.utils import db

logger = logging.getLogger(__name__)

MESSAGES_PER_SECOND = 25  # Telegram umumiy limiti ~30/s
PROGRESS_EVERY_SECONDS = 3
MAX_RETRIES = 3

_tasks: set[asyncio.Task] = set()


class RetryLimitExceeded(Exception):
    pass


def progress_text(b: Broadcast, sent: int, failed: int, blocked: int, *, final: bool = False) -> str:
    done = sent + failed + blocked
    percent = int(done * 100 / b.total) if b.total else 100
    if final:
        head = {
            Broadcast.Status.DONE: "✅ <b>Xabar yuborildi</b>",
            Broadcast.Status.CANCELLED: "⏹ <b>Yuborish to'xtatildi</b>",
        }.get(b.status, "⚠️ <b>Yuborish uzildi</b>")
    else:
        head = f"⏳ <b>Yuborilmoqda...</b> {percent}%"
    return (
        f"{head}\n\n"
        f"👥 Kimga: {b.audience_label}\n"
        f"📨 Jami: {b.total}\n"
        f"✅ Yetkazildi: {sent}\n"
        f"🚫 Botni bloklagan: {blocked}\n"
        f"❌ Xato: {failed}"
    )


async def _send_one(bot: Bot, chat_id: int, b: Broadcast) -> None:
    for attempt in range(MAX_RETRIES):
        try:
            await bot.copy_message(chat_id, b.source_chat_id, b.source_message_id)
            return
        except TelegramRetryAfter as exc:
            logger.warning("Flood limit: %s s kutamiz", exc.retry_after)
            await asyncio.sleep(exc.retry_after + 1)
    raise RetryLimitExceeded


async def run_broadcast(
    bot: Bot, organizer: Organizer, broadcast: Broadcast, recipients: list[int],
    status_chat_id: int, status_message_id: int,
) -> None:
    sent = failed = blocked = 0
    last_progress = time.monotonic()
    status = Broadcast.Status.DONE

    async def report(final: bool = False, b: Broadcast = broadcast):
        try:
            await bot.edit_message_text(
                progress_text(b, sent, failed, blocked, final=final),
                chat_id=status_chat_id, message_id=status_message_id,
                reply_markup=None if final else keyboards.broadcast_stop(broadcast.id),
            )
        except TelegramAPIError:
            pass  # holat xabarini yangilay olmasak ham yuborish davom etadi

    try:
        for chat_id in recipients:
            try:
                await _send_one(bot, chat_id, broadcast)
                sent += 1
            except TelegramForbiddenError:
                blocked += 1
                await db(bc.mark_bot_blocked)(organizer, chat_id)
            except (TelegramBadRequest, RetryLimitExceeded):
                failed += 1
            except TelegramAPIError:
                failed += 1
                logger.exception("Xabar yuborishda xato (chat %s)", chat_id)
            await asyncio.sleep(1 / MESSAGES_PER_SECOND)

            if time.monotonic() - last_progress >= PROGRESS_EVERY_SECONDS:
                last_progress = time.monotonic()
                await db(bc.save_progress)(broadcast.id, sent, failed, blocked)
                if await db(bc.cancel_requested)(broadcast.id):
                    status = Broadcast.Status.CANCELLED
                    break
                await report()
        else:
            if await db(bc.cancel_requested)(broadcast.id):
                status = Broadcast.Status.CANCELLED
    except Exception:
        logger.exception("Broadcast #%s yiqildi", broadcast.id)
        status = Broadcast.Status.INTERRUPTED
    finally:
        await db(bc.save_progress)(broadcast.id, sent, failed, blocked)
        final = await db(bc.finish_broadcast)(broadcast.id, status)
        await report(final=True, b=final)


def start_in_background(*args, **kwargs) -> asyncio.Task:
    task = asyncio.create_task(run_broadcast(*args, **kwargs))
    _tasks.add(task)  # GC yig'ib olmasligi uchun havola saqlaymiz
    task.add_done_callback(_tasks.discard)
    return task


async def wait_all() -> None:
    """Testlar va to'xtatish uchun: barcha fon yuborishlar tugashini kutadi."""
    if _tasks:
        await asyncio.gather(*list(_tasks), return_exceptions=True)
