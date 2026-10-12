"""Telegram Mini App (WebApp) initData imzosini tekshirish.

Hujjat: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from django.conf import settings

from apps.accounts import services as accounts
from apps.accounts.models import TelegramUser
from apps.core.models import Organizer

MAX_AGE_SECONDS = 24 * 3600


class AuthError(Exception):
    pass


def _secret_key(bot_token: str) -> bytes:
    return hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()


def verify_init_data(init_data: str, bot_token: str, *, max_age: int = MAX_AGE_SECONDS) -> dict:
    """initData qatorini tekshiradi va ichidagi maydonlarni qaytaradi. Yaroqsiz bo'lsa — AuthError."""
    if not init_data:
        raise AuthError("initData bo'sh")
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise AuthError("hash yo'q")

    check_string = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    calculated = hmac.new(_secret_key(bot_token), check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        raise AuthError("imzo mos kelmadi")

    auth_date = int(pairs.get("auth_date", "0"))
    if max_age and (time.time() - auth_date) > max_age:
        raise AuthError("initData eskirgan, qayta oching")

    if "user" not in pairs:
        raise AuthError("user yo'q")
    pairs["user"] = json.loads(pairs["user"])
    return pairs


def authenticate(init_data: str) -> tuple[Organizer, TelegramUser]:
    if not settings.BOT_TOKEN:
        raise AuthError("Bot sozlanmagan")
    data = verify_init_data(init_data, settings.BOT_TOKEN)
    tg = data["user"]
    organizer = accounts.get_organizer()
    full_name = " ".join(filter(None, [tg.get("first_name"), tg.get("last_name")]))
    user = accounts.sync_tg_user(organizer, tg["id"], full_name, tg.get("username"))
    if user.is_blocked:
        raise AuthError("Foydalanuvchi bloklangan")
    return organizer, user


def dev_authenticate(telegram_id: int) -> tuple[Organizer, TelegramUser]:
    """Faqat DEBUG rejimida: imzosiz, brauzerda vizual sinash uchun. Productionda ishlamaydi."""
    organizer = accounts.get_organizer()
    user = accounts.sync_tg_user(organizer, int(telegram_id), "Dev Foydalanuvchi", "dev")
    return organizer, user
