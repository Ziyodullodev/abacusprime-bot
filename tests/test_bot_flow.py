"""Botni Telegram'siz uchidan-uchigacha sinash: soxta sessiya so'rovlarni yozib oladi."""
import asyncio
import io
import itertools
from datetime import datetime

import pytest
from aiogram import Bot
from asgiref.sync import sync_to_async
from django.db import connections
from aiogram.client.session.base import BaseSession
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.methods import (
    AnswerCallbackQuery, EditMessageReplyMarkup, EditMessageText, GetFile, SendDocument, SendMessage,
    TelegramMethod,
)
from aiogram.types import CallbackQuery, Chat, Contact, Document, File, Message, Update, User
from openpyxl import Workbook

from apps.accounts.models import Teacher
from apps.competitions.models import ParentLink, Student
from apps.accounts.models import TelegramUser
from apps.core.models import AdminContact, Region
from bot import texts
from bot.callbacks import ConfirmCb, RegionCb, RoleCb, TeacherReviewCb
from bot.main import build_dispatcher

ADMIN_ID, TEACHER_ID, PARENT_ID = 9009, 1111, 2222


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.requests: list[TelegramMethod] = []
        self.files: dict[str, bytes] = {}
        self._ids = itertools.count(1000)

    def _message(self, chat_id: int, text: str | None = None, document=None) -> Message:
        return Message(
            message_id=next(self._ids), date=datetime.now(), chat=Chat(id=chat_id, type="private"),
            text=text, document=document,
        )

    async def make_request(self, bot, method, timeout=None):
        self.requests.append(method)
        if isinstance(method, SendMessage):
            return self._message(method.chat_id, method.text)
        if isinstance(method, SendDocument):
            doc = Document(file_id="out", file_unique_id="out", file_name=method.document.filename)
            return self._message(method.chat_id, document=doc)
        if isinstance(method, (EditMessageText, EditMessageReplyMarkup)):
            return self._message(method.chat_id or 0, getattr(method, "text", None))
        if isinstance(method, GetFile):
            return File(file_id=method.file_id, file_unique_id=method.file_id, file_path=method.file_id)
        if isinstance(method, AnswerCallbackQuery):
            return True
        raise AssertionError(f"Kutilmagan so'rov: {type(method).__name__}")

    async def stream_content(self, url, headers=None, timeout=30, chunk_size=65536, raise_for_status=True):
        yield self.files[url.rsplit("/", 1)[-1]]

    async def close(self):
        pass

    def sent_to(self, chat_id: int) -> list[TelegramMethod]:
        return [r for r in self.requests if getattr(r, "chat_id", None) == chat_id]

    def last_text(self, chat_id: int) -> str:
        return [r.text for r in self.sent_to(chat_id) if isinstance(r, (SendMessage, EditMessageText))][-1]

    def clear(self):
        self.requests.clear()


class Harness:
    def __init__(self):
        self.session = FakeSession()
        self.bot = Bot("42:TEST", session=self.session)
        self.dp = build_dispatcher(MemoryStorage())
        self._update_ids = itertools.count(1)
        self._msg_ids = itertools.count(1)

    def _user(self, uid: int) -> User:
        return User(id=uid, is_bot=False, first_name=f"User{uid}")

    def _feed(self, **kwargs):
        update = Update(update_id=next(self._update_ids), **kwargs)
        asyncio.run(self.dp.feed_update(self.bot, update))

    def send(self, uid: int, text: str | None = None, **extra):
        message = Message(
            message_id=next(self._msg_ids), date=datetime.now(), chat=Chat(id=uid, type="private"),
            from_user=self._user(uid), text=text, **extra,
        )
        self._feed(message=message)

    def click(self, uid: int, data: str, message_text: str = "…"):
        message = Message(
            message_id=next(self._msg_ids), date=datetime.now(), chat=Chat(id=uid, type="private"),
            from_user=self._user(9999), text=message_text,
        )
        query = CallbackQuery(id=str(next(self._update_ids)), from_user=self._user(uid), chat_instance="x",
                              message=message, data=data)
        self._feed(callback_query=query)

    def upload(self, uid: int, filename: str, content: bytes):
        file_id = f"f{next(self._msg_ids)}"
        self.session.files[file_id] = content
        doc = Document(file_id=file_id, file_unique_id=file_id, file_name=filename, file_size=len(content))
        self.send(uid, document=doc)


def _menu_buttons(session: FakeSession, chat_id: int) -> list[list[str]]:
    msgs = [r for r in session.sent_to(chat_id) if isinstance(r, SendMessage) and r.reply_markup is not None
            and hasattr(r.reply_markup, "keyboard")]
    return [[b.text for b in row] for row in msgs[-1].reply_markup.keyboard]


@pytest.fixture
def harness(organizer, settings):
    settings.BOT_ADMIN_IDS = [ADMIN_ID]
    h = Harness()
    yield h
    # Modul darajasidagi routerlar faqat bitta dispatcherga ulanadi — keyingi test uchun ajratamiz
    for root in h.dp.sub_routers:
        for child in root.sub_routers:
            child._parent_router = None
    # sync_to_async oqimidagi DB ulanishini yopamiz, aks holda test bazasini o'chirib bo'lmaydi
    asyncio.run(sync_to_async(connections.close_all)())


def _xlsx(rows) -> bytes:
    wb = Workbook()
    for row in rows:
        wb.active.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.mark.django_db(transaction=True)
def test_full_mvp1_flow(harness: Harness):
    s = harness.session
    harness.send(ADMIN_ID, "/start")  # admin botga kiradi (bootstrap)

    # --- Ustoz ro'yxatdan o'tadi ---
    harness.send(TEACHER_ID, "/start")
    assert s.last_text(TEACHER_ID) == texts.ASK_ROLE  # admin bo'lmagani uchun rol so'raladi
    harness.click(TEACHER_ID, RoleCb(role="teacher").pack())
    assert s.last_text(TEACHER_ID) == texts.REG_ASK_NAME
    harness.send(TEACHER_ID, "Karimov Anvar")
    # Boshqa odamning kontakti qabul qilinmaydi
    harness.send(TEACHER_ID, contact=Contact(phone_number="998900000000", first_name="X", user_id=12345))
    assert s.last_text(TEACHER_ID) == texts.REG_WRONG_CONTACT
    harness.send(TEACHER_ID, contact=Contact(phone_number="+998901234567", first_name="K", user_id=TEACHER_ID))
    region = Region.objects.get(name="Samarqand viloyati")
    harness.click(TEACHER_ID, RegionCb(region_id=region.id).pack())
    harness.send(TEACHER_ID, "Abacus Center")
    assert "Ma'lumotlarni tekshiring" in s.last_text(TEACHER_ID)
    s.clear()
    harness.click(TEACHER_ID, ConfirmCb(action="yes").pack())

    teacher = Teacher.objects.get(user__telegram_id=TEACHER_ID)
    assert teacher.status == Teacher.Status.PENDING
    assert teacher.phone == "+998901234567" and teacher.region == region
    assert s.last_text(TEACHER_ID) == texts.REG_SUBMITTED
    assert "Yangi ustoz arizasi" in s.last_text(ADMIN_ID)

    # Tasdiqlanmagan ustoz o'quvchi qo'sha olmaydi
    s.clear()
    harness.send(TEACHER_ID, texts.BTN_ADD_STUDENT)
    assert s.last_text(TEACHER_ID) == texts.UNKNOWN

    # --- Admin tasdiqlaydi ---
    s.clear()
    harness.click(ADMIN_ID, TeacherReviewCb(teacher_id=teacher.id, approve=True).pack(), "ariza")
    teacher.refresh_from_db()
    assert teacher.status == Teacher.Status.APPROVED
    assert s.last_text(TEACHER_ID) == texts.REG_APPROVED

    teacher_menu = _menu_buttons(s, TEACHER_ID)
    flat = [b for row in teacher_menu for b in row]
    assert texts.BTN_ADD_STUDENT in flat and texts.BTN_CONTACT_ADMIN in flat
    assert texts.BTN_FIND_CHILD not in flat and texts.BTN_MY_CHILDREN not in flat
    # Ustoz farzand bo'limiga kira olmaydi
    harness.send(TEACHER_ID, texts.BTN_FIND_CHILD)
    assert s.last_text(TEACHER_ID) == texts.UNKNOWN

    # --- Bittalab o'quvchi qo'shish ---
    harness.send(TEACHER_ID, texts.BTN_ADD_STUDENT)
    harness.send(TEACHER_ID, "Aliyev Ali")
    harness.send(TEACHER_ID, "20")  # noto'g'ri yosh — yosh qayta so'raladi
    assert "4 dan 15 gacha" in s.last_text(TEACHER_ID)
    harness.send(TEACHER_ID, "7")
    student = Student.objects.get(full_name="Aliyev Ali")
    assert student.age_category.name == "7-8 yosh"
    assert s.last_text(TEACHER_ID) == texts.ADD_NEXT

    # Holat ichida menyu tugmasi bosilsa — o'quvchi sifatida saqlanmaydi, ro'yxat ochiladi
    harness.send(TEACHER_ID, texts.BTN_MY_STUDENTS)
    assert Student.objects.count() == 1
    assert "O'quvchilaringiz: 1 ta" in s.last_text(TEACHER_ID)

    # --- Excel import ---
    harness.send(TEACHER_ID, texts.BTN_IMPORT_EXCEL)
    assert any(isinstance(r, SendDocument) for r in s.sent_to(TEACHER_ID))
    harness.upload(TEACHER_ID, "list.xlsx", _xlsx([["F.I.Sh.", "Yosh"], ["Valiyev Vali", 4], ["Xato", 30]]))
    report = [r.text for r in s.sent_to(TEACHER_ID) if isinstance(r, SendMessage) and "Qo'shildi:" in r.text][-1]
    assert "Qo'shildi: <b>1</b>" in report and "3-qator" in report
    vali = Student.objects.get(full_name="Valiyev Vali")
    assert vali.is_age_exception and vali.age_category.name == "5-6 yosh"

    # --- Ota-ona kod orqali qidiradi ---
    harness.send(PARENT_ID, "/start")
    harness.send(PARENT_ID, texts.BTN_FIND_CHILD)  # rol tanlanmaguncha farzand bo'limi yopiq
    assert s.last_text(PARENT_ID) == texts.ASK_ROLE
    harness.click(PARENT_ID, RoleCb(role="parent").pack())
    assert TelegramUser.objects.get(telegram_id=PARENT_ID).role == "parent"
    parent_menu = _menu_buttons(s, PARENT_ID)
    assert parent_menu == [[texts.BTN_FIND_CHILD, texts.BTN_MY_CHILDREN], [texts.BTN_CONTACT_ADMIN]]
    harness.send(PARENT_ID, texts.BTN_FIND_CHILD)
    harness.send(PARENT_ID, "AP-22222")
    assert "topilmadi" in s.last_text(PARENT_ID)
    s.clear()
    harness.send(PARENT_ID, student.code.lower())
    card = [r.text for r in s.sent_to(PARENT_ID) if isinstance(r, SendMessage)][0]
    assert "Aliyev Ali" in card and student.code in card and "Karimov Anvar" in card
    assert "natija hali e'lon qilinmagan" in card
    assert ParentLink.objects.filter(student=student, parent__telegram_id=PARENT_ID).exists()

    harness.send(PARENT_ID, texts.BTN_MY_CHILDREN)
    assert "Farzandlarim" in s.last_text(PARENT_ID)


@pytest.mark.django_db(transaction=True)
def test_cancel_teacher_registration_returns_to_role_choice(harness: Harness):
    s = harness.session
    harness.send(TEACHER_ID, "/start")
    harness.click(TEACHER_ID, RoleCb(role="teacher").pack())
    harness.send(TEACHER_ID, texts.BTN_CANCEL)
    assert s.last_text(TEACHER_ID) == texts.ASK_ROLE
    assert not Teacher.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_admin_skips_role_choice(harness: Harness):
    s = harness.session
    harness.send(ADMIN_ID, "/start")
    menu = [b for row in _menu_buttons(s, ADMIN_ID) for b in row]
    assert texts.BTN_ADMIN_PENDING in menu
    assert all(r.text != texts.ASK_ROLE for r in s.sent_to(ADMIN_ID) if isinstance(r, SendMessage))


@pytest.mark.django_db(transaction=True)
def test_contact_admin(harness: Harness, organizer):
    s = harness.session
    harness.send(PARENT_ID, "/start")
    harness.click(PARENT_ID, RoleCb(role="parent").pack())
    harness.send(PARENT_ID, texts.BTN_CONTACT_ADMIN)
    assert s.last_text(PARENT_ID) == texts.NO_CONTACTS

    AdminContact.objects.create(
        organizer=organizer, phone="+998901112233", telegram_username="@abacus_admin",
        description="Ish vaqti 9:00-18:00",
    )
    AdminContact.objects.create(organizer=organizer, phone="+998900000000", is_active=False)
    harness.send(PARENT_ID, texts.BTN_CONTACT_ADMIN)
    msg = [r for r in s.sent_to(PARENT_ID) if isinstance(r, SendMessage)][-1]
    assert "+998901112233" in msg.text and "@abacus_admin" in msg.text and "9:00-18:00" in msg.text
    assert "+998900000000" not in msg.text
    assert msg.reply_markup.inline_keyboard[0][0].url == "https://t.me/abacus_admin"


@pytest.mark.django_db(transaction=True)
def test_parent_can_reset_role(harness: Harness):
    s = harness.session
    harness.send(PARENT_ID, "/start")
    harness.click(PARENT_ID, RoleCb(role="parent").pack())
    harness.send(PARENT_ID, "/role")
    assert s.last_text(PARENT_ID) == texts.ASK_ROLE
    assert TelegramUser.objects.get(telegram_id=PARENT_ID).role == ""
