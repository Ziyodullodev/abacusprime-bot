"""Admin bo'limlari: majburiy kanallar, ro'yxat olish (Excel), xabar yuborish; obuna tekshiruvi."""
import io

import pytest
from aiogram.methods import CopyMessage, EditMessageText, SendDocument, SendMessage
from aiogram.types import Chat
from openpyxl import load_workbook

from apps.accounts.models import TelegramUser, Teacher
from apps.broadcasts.models import Broadcast
from apps.competitions.models import AgeCategory, ParentLink
from apps.competitions.services import students as svc
from apps.core.models import RequiredChannel
from bot import broadcaster, texts
from bot.callbacks import (
    BroadcastActionCb, BroadcastCb, ChannelCb, ExportCb, RoleCb, SubCheckCb,
)
from tests.botkit import ADMIN_ID, BOT_ID, PARENT_ID, TEACHER_ID, Harness, menu_buttons
from tests.conftest import make_teacher

CHANNEL_ID = -100777


def _rows(doc: SendDocument) -> list[tuple]:
    wb = load_workbook(io.BytesIO(doc.document.data))
    return list(wb.active.iter_rows(values_only=True))[1:]


def _last_document(s, chat_id) -> SendDocument:
    return [r for r in s.sent_to(chat_id) if isinstance(r, SendDocument)][-1]


@pytest.fixture
def admin_ready(harness: Harness):
    harness.send(ADMIN_ID, "/start")
    harness.session.clear()
    return harness


# ---------- Admin menyusi ----------

@pytest.mark.django_db(transaction=True)
def test_admin_menu(harness: Harness):
    harness.send(ADMIN_ID, "/start")
    flat = [b for row in menu_buttons(harness.session, ADMIN_ID) for b in row]
    for btn in (texts.BTN_ADMIN_PENDING, texts.BTN_ADMIN_CHANNELS, texts.BTN_ADMIN_EXPORT, texts.BTN_ADMIN_BROADCAST):
        assert btn in flat
    assert texts.BTN_FIND_CHILD not in flat and texts.BTN_MY_CHILDREN not in flat


@pytest.mark.django_db(transaction=True)
def test_non_admin_cannot_use_admin_buttons(harness: Harness):
    s = harness.session
    harness.send(PARENT_ID, "/start")
    harness.click(PARENT_ID, RoleCb(role="parent").pack())
    for btn in (texts.BTN_ADMIN_CHANNELS, texts.BTN_ADMIN_EXPORT, texts.BTN_ADMIN_BROADCAST):
        harness.send(PARENT_ID, btn)
        assert s.last_text(PARENT_ID) == texts.UNKNOWN
    harness.click(PARENT_ID, ExportCb(kind="teachers").pack())
    assert not any(isinstance(r, SendDocument) for r in s.sent_to(PARENT_ID))


# ---------- Majburiy kanallar ----------

@pytest.mark.django_db(transaction=True)
def test_add_and_delete_channels(admin_ready: Harness, organizer):
    h, s = admin_ready, admin_ready.session
    h.send(ADMIN_ID, texts.BTN_ADMIN_CHANNELS)
    assert s.last_text(ADMIN_ID) == texts.CHANNELS_EMPTY

    s.chats["@abacus_news"] = Chat(id=CHANNEL_ID, type="channel", title="Abacus News", username="abacus_news")

    # Bot kanalda admin emas — qo'shilmaydi
    h.click(ADMIN_ID, ChannelCb(action="add_tg").pack())
    h.send(ADMIN_ID, "@abacus_news")
    assert "admin emas" in s.last_text(ADMIN_ID)

    s.members[(CHANNEL_ID, BOT_ID)] = "administrator"
    h.send(ADMIN_ID, "https://t.me/abacus_news")
    channel = RequiredChannel.objects.get(organizer=organizer, kind="telegram")
    assert (channel.chat_id, channel.title, channel.url) == (CHANNEL_ID, "Abacus News", "https://t.me/abacus_news")

    h.click(ADMIN_ID, ChannelCb(action="add_ig").pack())
    h.send(ADMIN_ID, "noto'g'ri havola")
    assert "noto'g'ri" in s.last_text(ADMIN_ID)
    h.send(ADMIN_ID, "https://www.instagram.com/abacusprime/")
    ig = RequiredChannel.objects.get(organizer=organizer, kind="instagram")
    assert (ig.title, ig.url) == ("@abacusprime", "https://instagram.com/abacusprime")

    list_text = s.last_text(ADMIN_ID)
    assert "Abacus News" in list_text and "@abacusprime" in list_text

    h.click(ADMIN_ID, ChannelCb(action="delete", channel_id=channel.id).pack())
    assert list(RequiredChannel.objects.values_list("kind", flat=True)) == ["instagram"]


@pytest.mark.django_db(transaction=True)
def test_subscription_required(harness: Harness, organizer):
    s = harness.session
    RequiredChannel.objects.create(
        organizer=organizer, kind="telegram", title="Abacus News", chat_id=CHANNEL_ID, url="https://t.me/abacus_news",
    )
    RequiredChannel.objects.create(
        organizer=organizer, kind="instagram", title="@abacusprime", url="https://instagram.com/abacusprime",
    )

    harness.send(PARENT_ID, "/start")
    msg = [r for r in s.sent_to(PARENT_ID) if isinstance(r, SendMessage)][-1]
    assert texts.SUBSCRIBE_REQUIRED in msg.text and "Instagram" in msg.text
    urls = [row[0].url for row in msg.reply_markup.inline_keyboard if row[0].url]
    assert urls == ["https://t.me/abacus_news", "https://instagram.com/abacusprime"]
    assert not TelegramUser.objects.filter(telegram_id=PARENT_ID, role="parent").exists()

    # Obuna bo'lmay "Tekshirish" bosdi
    s.clear()
    harness.click(PARENT_ID, SubCheckCb().pack())
    assert not any(isinstance(r, SendMessage) for r in s.sent_to(PARENT_ID))

    # Obuna bo'ldi
    s.members[(CHANNEL_ID, PARENT_ID)] = "member"
    harness.click(PARENT_ID, SubCheckCb().pack())
    assert s.last_text(PARENT_ID) == texts.ASK_ROLE

    # Admin tekshirilmaydi
    s.clear()
    harness.send(ADMIN_ID, "/start")
    assert all(texts.SUBSCRIBE_REQUIRED not in r.text for r in s.sent_to(ADMIN_ID) if isinstance(r, SendMessage))


@pytest.mark.django_db(transaction=True)
def test_subscription_fails_open_when_bot_removed(harness: Harness, organizer):
    """Bot kanaldan chiqarilsa (tekshirib bo'lmasa) foydalanuvchilar bloklanib qolmaydi."""
    RequiredChannel.objects.create(
        organizer=organizer, kind="telegram", title="Old", chat_id=-100999, url="https://t.me/old",
    )

    async def broken(*args, **kwargs):
        from aiogram.exceptions import TelegramBadRequest
        from aiogram.methods import GetChatMember
        raise TelegramBadRequest(method=GetChatMember(chat_id=-100999, user_id=PARENT_ID), message="chat not found")

    harness.bot.get_chat_member = broken
    harness.send(PARENT_ID, "/start")
    assert harness.session.last_text(PARENT_ID) == texts.ASK_ROLE


# ---------- Ro'yxat olish ----------

@pytest.fixture
def populated(organizer, region):
    t1 = make_teacher(organizer, region, telegram_id=TEACHER_ID)
    t2 = make_teacher(organizer, region, telegram_id=3333, status=Teacher.Status.PENDING)
    for name, age in [("Aliyev Ali", 7), ("Valiyev Vali", 8), ("Karimova Madina", 10), ("Bola Kichik", 4)]:
        svc.create_student(t1, name, age)
    return t1, t2


@pytest.mark.django_db(transaction=True)
def test_export_students_and_teachers(admin_ready: Harness, populated):
    h, s = admin_ready, admin_ready.session
    h.send(ADMIN_ID, texts.BTN_ADMIN_EXPORT)
    h.click(ADMIN_ID, ExportCb(kind="categories").pack())
    assert s.last_text(ADMIN_ID) == texts.EXPORT_CATEGORY

    h.click(ADMIN_ID, ExportCb(kind="students").pack())
    assert {r[2] for r in _rows(_last_document(s, ADMIN_ID))} == {
        "Aliyev Ali", "Valiyev Vali", "Karimova Madina", "Bola Kichik",
    }

    cat = AgeCategory.objects.get(name="7-8 yosh")
    h.click(ADMIN_ID, ExportCb(kind="students", category_id=cat.id).pack())
    doc = _last_document(s, ADMIN_ID)
    assert sorted(r[2] for r in _rows(doc)) == ["Aliyev Ali", "Valiyev Vali"]
    assert "7-8 yosh" in doc.caption

    h.click(ADMIN_ID, ExportCb(kind="teachers").pack())
    rows = _rows(_last_document(s, ADMIN_ID))
    assert len(rows) == 2
    assert {(r[6], r[7]) for r in rows} == {("Tasdiqlangan", 4), ("Kutilmoqda", 0)}


# ---------- Xabar yuborish ----------

def _link_parent(organizer, telegram_id, student):
    parent = TelegramUser.objects.create(organizer=organizer, telegram_id=telegram_id, role="parent")
    ParentLink.objects.create(parent=parent, student=student)
    return parent


def _broadcast(h: Harness, *, audience_click: str, text: str = "Ertaga musobaqa!"):
    h.send(ADMIN_ID, texts.BTN_ADMIN_BROADCAST)
    h.click(ADMIN_ID, audience_click)
    h.send(ADMIN_ID, text)
    h.click(ADMIN_ID, BroadcastActionCb(action="send").pack())
    h.run(broadcaster.wait_all())
    return Broadcast.objects.latest("id")


@pytest.mark.django_db(transaction=True)
def test_broadcast_audiences(admin_ready: Harness, organizer, populated):
    h, s = admin_ready, admin_ready.session
    t1, _ = populated
    students = {st.full_name: st for st in svc.teacher_students(t1)}
    _link_parent(organizer, 5001, students["Aliyev Ali"])        # 7-8
    _link_parent(organizer, 5002, students["Karimova Madina"])   # 9-10
    p3 = _link_parent(organizer, 5003, students["Valiyev Vali"])  # 7-8, botni bloklagan
    s.blocked.add(5003)

    def copied_to():
        return sorted(r.chat_id for r in s.requests if isinstance(r, CopyMessage))

    # O'quvchilarga — 7-8 toifa
    cat = AgeCategory.objects.get(name="7-8 yosh")
    b = _broadcast(h, audience_click=BroadcastCb(audience="parents", category_id=cat.id).pack())
    assert copied_to() == [5001, 5003]
    assert (b.status, b.total, b.sent, b.blocked, b.failed) == ("done", 2, 1, 1, 0)
    p3.refresh_from_db()
    assert p3.bot_blocked
    assert "Xabar yuborildi" in s.last_text(ADMIN_ID)

    # Bloklagan foydalanuvchi keyingi safar ro'yxatga kirmaydi
    s.clear()
    b = _broadcast(h, audience_click=BroadcastCb(audience="parents").pack())
    assert copied_to() == [5001, 5002]
    assert b.total == 2

    # O'qituvchilarga — faqat tasdiqlanganlar
    s.clear()
    _broadcast(h, audience_click=BroadcastCb(audience="teachers").pack())
    assert copied_to() == [TEACHER_ID]

    # Barchaga — admin, 2 ustoz (kutilayotgan ham), 2 ota-ona; bloklagan yo'q
    s.clear()
    _broadcast(h, audience_click=BroadcastCb(audience="all").pack())
    assert copied_to() == sorted([ADMIN_ID, TEACHER_ID, 3333, 5001, 5002])


@pytest.mark.django_db(transaction=True)
def test_broadcast_cancel_before_send(admin_ready: Harness, populated):
    h, s = admin_ready, admin_ready.session
    h.send(ADMIN_ID, texts.BTN_ADMIN_BROADCAST)
    h.click(ADMIN_ID, BroadcastCb(audience="teachers").pack())
    h.send(ADMIN_ID, "test")
    h.click(ADMIN_ID, BroadcastActionCb(action="cancel").pack())
    assert not Broadcast.objects.exists()
    assert not any(isinstance(r, CopyMessage) for r in s.requests)


@pytest.mark.django_db(transaction=True)
def test_broadcast_empty_audience(admin_ready: Harness):
    h, s = admin_ready, admin_ready.session
    h.send(ADMIN_ID, texts.BTN_ADMIN_BROADCAST)
    h.click(ADMIN_ID, BroadcastCb(audience="parents").pack())
    # Ota-onalar yo'q — xabar so'ralmaydi
    assert not any(isinstance(r, EditMessageText) and "Kimga" in (r.text or "") for r in s.requests)
