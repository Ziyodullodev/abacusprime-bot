"""Botni Telegram'siz sinash uchun soxta sessiya va yordamchi."""
import asyncio
import itertools
from datetime import datetime

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.methods import (
    AnswerCallbackQuery, CopyMessage, EditMessageReplyMarkup, EditMessageText, ExportChatInviteLink, GetChat,
    GetChatMember, GetFile, SendDocument, SendMessage, TelegramMethod,
)
from aiogram.types import (
    CallbackQuery, Chat, ChatFullInfo, ChatMemberAdministrator, ChatMemberLeft, ChatMemberMember,
    Document, File, Message, MessageId, Update, User,
)
from asgiref.sync import sync_to_async
from django.db import connections

from bot.main import build_dispatcher

ADMIN_ID, TEACHER_ID, PARENT_ID = 9009, 1111, 2222
BOT_ID = 42


def _chat_member(status: str, user_id: int):
    user = User(id=user_id, is_bot=user_id == BOT_ID, first_name="U")
    if status == "administrator":
        return ChatMemberAdministrator.model_construct(status="administrator", user=user)
    if status == "member":
        return ChatMemberMember(user=user)
    return ChatMemberLeft(user=user)


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.requests: list[TelegramMethod] = []
        self.files: dict[str, bytes] = {}
        self.chats: dict[str | int, Chat] = {}  # get_chat javoblari (@username yoki id bo'yicha)
        self.members: dict[tuple[int, int], str] = {}  # (chat_id, user_id) -> status
        self.blocked: set[int] = set()  # botni bloklagan foydalanuvchilar (copy_message 403)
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
        if isinstance(method, GetChat):
            if method.chat_id not in self.chats:
                raise TelegramBadRequest(method=method, message="chat not found")
            return self._full_chat(self.chats[method.chat_id])
        if isinstance(method, GetChatMember):
            status = self.members.get((method.chat_id, method.user_id), "left")
            return _chat_member(status, method.user_id)
        if isinstance(method, ExportChatInviteLink):
            return "https://t.me/+invite"
        if isinstance(method, CopyMessage):
            if method.chat_id in self.blocked:
                raise TelegramForbiddenError(method=method, message="bot was blocked by the user")
            return MessageId(message_id=next(self._ids))
        raise AssertionError(f"Kutilmagan so'rov: {type(method).__name__}")

    @staticmethod
    def _full_chat(chat: Chat) -> ChatFullInfo:
        # model_construct: Bot API versiyasi bilan o'zgaradigan majburiy maydonlarni chetlab o'tamiz
        return ChatFullInfo.model_construct(
            id=chat.id, type=chat.type, title=chat.title, username=chat.username, invite_link=None,
        )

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
    """Bitta doimiy event loop: fon vazifalari (masalan xabar yuborish) updatelar orasida ham yashaydi."""

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.session = FakeSession()
        self.bot = Bot("42:TEST", session=self.session)
        self.dp = build_dispatcher(MemoryStorage())
        self._update_ids = itertools.count(1)
        self._msg_ids = itertools.count(1)

    def run(self, coro):
        return self.loop.run_until_complete(coro)

    def close(self):
        # sync_to_async oqimidagi DB ulanishini yopamiz, aks holda test bazasini o'chirib bo'lmaydi
        self.run(sync_to_async(connections.close_all)())
        self.loop.close()
        # Modul darajasidagi routerlar faqat bitta dispatcherga ulanadi — keyingi test uchun ajratamiz
        for root in self.dp.sub_routers:
            for child in root.sub_routers:
                child._parent_router = None

    def _user(self, uid: int) -> User:
        return User(id=uid, is_bot=False, first_name=f"User{uid}")

    def _feed(self, **kwargs):
        update = Update(update_id=next(self._update_ids), **kwargs)
        self.run(self.dp.feed_update(self.bot, update))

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


def menu_buttons(session: FakeSession, chat_id: int) -> list[list[str]]:
    msgs = [r for r in session.sent_to(chat_id) if isinstance(r, SendMessage) and r.reply_markup is not None
            and hasattr(r.reply_markup, "keyboard")]
    return [[b.text for b in row] for row in msgs[-1].reply_markup.keyboard]
