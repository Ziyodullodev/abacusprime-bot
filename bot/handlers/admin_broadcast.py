from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from apps.accounts.models import TelegramUser, Teacher
from apps.broadcasts import services as bc
from apps.broadcasts.models import Broadcast
from apps.competitions.models import AgeCategory
from apps.competitions.services import students as svc
from apps.competitions.services.errors import ServiceError
from apps.core.models import Organizer
from bot import broadcaster, keyboards, texts
from bot.callbacks import BroadcastActionCb, BroadcastCb
from bot.filters import FREE_TEXT, IsAdmin
from bot.states import BroadcastFlow
from bot.utils import db, safe_edit, send_main_menu

router = Router(name="admin_broadcast")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


def _audience_label(audience: str, category_id: int | None) -> str:
    label = Broadcast.Audience(audience).label
    if category_id:
        category = AgeCategory.objects.filter(id=category_id).first()
        if category:
            label += f" ({category.name})"
    return label


def _preview(message: Message) -> str:
    text = message.text or message.caption
    if text:
        return text[:200]
    kind = message.content_type
    return f"[{kind}]"


@router.message(F.text == texts.BTN_ADMIN_BROADCAST)
async def broadcast_start(message: Message, state: FSMContext, organizer: Organizer):
    await state.clear()
    running = await db(bc.running_broadcast)(organizer)
    if running:
        await message.answer(
            broadcaster.progress_text(running, running.sent, running.failed, running.blocked),
            reply_markup=keyboards.broadcast_stop(running.id),
        )
        return
    await message.answer(texts.BROADCAST_CHOOSE, reply_markup=keyboards.broadcast_menu())


@router.callback_query(BroadcastCb.filter(F.audience == "menu"))
async def broadcast_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit(callback.message, texts.BROADCAST_CHOOSE, keyboards.broadcast_menu())
    await callback.answer()


@router.callback_query(BroadcastCb.filter(F.audience == "parents_menu"))
async def broadcast_parent_categories(callback: CallbackQuery, organizer: Organizer):
    categories = await db(svc.age_categories)(organizer)
    await safe_edit(callback.message, texts.BROADCAST_CATEGORY, keyboards.broadcast_categories(categories))
    await callback.answer()


@router.callback_query(BroadcastCb.filter(F.audience.in_(Broadcast.Audience.values)))
async def broadcast_audience(callback: CallbackQuery, callback_data: BroadcastCb, state: FSMContext, organizer: Organizer):
    category_id = callback_data.category_id or None

    def load():
        ids = bc.recipient_ids(organizer, callback_data.audience, category_id)
        return len(ids), _audience_label(callback_data.audience, category_id)

    count, label = await db(load)()
    if not count:
        await callback.answer(texts.BROADCAST_EMPTY, show_alert=True)
        return
    await state.set_state(BroadcastFlow.message)
    await state.update_data(audience=callback_data.audience, category_id=category_id, label=label)
    await safe_edit(callback.message, f"✉️ Kimga: <b>{label}</b>")
    await callback.message.answer(
        texts.BROADCAST_ASK_MESSAGE.format(audience=label, count=count), reply_markup=keyboards.cancel_menu(),
    )
    await callback.answer()


@router.message(BroadcastFlow.message, ~F.text | FREE_TEXT)
async def broadcast_message(message: Message, state: FSMContext, organizer: Organizer):
    data = await state.get_data()
    count = len(await db(bc.recipient_ids)(organizer, data["audience"], data["category_id"]))
    await state.update_data(
        source_chat_id=message.chat.id, source_message_id=message.message_id, preview=_preview(message),
    )
    await state.set_state(BroadcastFlow.confirm)
    await message.reply(
        texts.BROADCAST_CONFIRM.format(count=count, audience=data["label"]),
        reply_markup=keyboards.broadcast_confirm(),
    )


@router.callback_query(BroadcastFlow.confirm, BroadcastActionCb.filter(F.action == "send"))
async def broadcast_send(
    callback: CallbackQuery, state: FSMContext, bot: Bot, organizer: Organizer,
    user: TelegramUser, teacher: Teacher | None,
):
    data = await state.get_data()
    await state.clear()

    def create():
        ids = bc.recipient_ids(organizer, data["audience"], data["category_id"])
        broadcast = bc.start_broadcast(
            user, audience=data["audience"], age_category_id=data["category_id"],
            source_chat_id=data["source_chat_id"], source_message_id=data["source_message_id"],
            preview=data["preview"], total=len(ids),
        )
        broadcast = Broadcast.objects.select_related("age_category").get(id=broadcast.id)
        return broadcast, ids

    try:
        broadcast, ids = await db(create)()
    except ServiceError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    await callback.answer("🚀 Boshlandi")
    await callback.message.edit_text(
        broadcaster.progress_text(broadcast, 0, 0, 0), reply_markup=keyboards.broadcast_stop(broadcast.id),
    )
    await send_main_menu(callback.message, user, teacher, "Yuborish fonda davom etadi, bot bilan ishlashingiz mumkin.")
    broadcaster.start_in_background(
        bot, organizer, broadcast, ids,
        status_chat_id=callback.message.chat.id, status_message_id=callback.message.message_id,
    )


@router.callback_query(BroadcastFlow.confirm, BroadcastActionCb.filter(F.action == "cancel"))
async def broadcast_cancel(callback: CallbackQuery, state: FSMContext, user: TelegramUser, teacher: Teacher | None):
    await state.clear()
    await callback.message.edit_text(texts.CANCELLED)
    await callback.answer()
    await send_main_menu(callback.message, user, teacher)


@router.callback_query(BroadcastActionCb.filter(F.action == "stop"))
async def broadcast_stop(callback: CallbackQuery, callback_data: BroadcastActionCb, organizer: Organizer):
    stopped = await db(bc.request_cancel)(organizer, callback_data.broadcast_id)
    await callback.answer("⏹ To'xtatilmoqda..." if stopped else "Bu yuborish allaqachon tugagan.", show_alert=not stopped)
