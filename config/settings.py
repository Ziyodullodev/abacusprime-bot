from pathlib import Path
import os

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-insecure-change-me")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS") or ["localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

# Render avtomatik beradigan domen (DJANGO_ALLOWED_HOSTS qo'lda sozlanmasa ham ishlaydi)
_render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME", "")
if _render_host:
    if _render_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_render_host)
    _render_origin = f"https://{_render_host}"
    if _render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_render_origin)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.core",
    "apps.accounts",
    "apps.competitions",
    "apps.broadcasts",
    "apps.games",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=60,
    )
}

REDIS_URL = os.getenv("REDIS_URL", "")
if REDIS_URL:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": REDIS_URL}}
else:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [("miniapp", BASE_DIR / "miniapp" / "dist")] if (BASE_DIR / "miniapp" / "dist" / "assets").exists() else []
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

if not DEBUG:
    SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", True)
    CSRF_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", True)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    if SECRET_KEY.startswith("dev-insecure"):
        raise RuntimeError("Production'da DJANGO_SECRET_KEY o'rnatilishi shart.")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Bot ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
# Bot shu tashkilotchi nomidan ishlaydi (multi-tenant: har bir bot bitta tashkilotchiga bog'langan).
BOT_ORGANIZER_SLUG = os.getenv("BOT_ORGANIZER_SLUG", "abacusprime")
# Bootstrap adminlar: bu Telegram ID'lar /start bosganda avtomatik admin bo'ladi.
BOT_ADMIN_IDS = [int(x) for x in env_list("BOT_ADMIN_IDS")]

# Ota-ona kod qidiruvida noto'g'ri urinishlar limiti (brute-force himoyasi).
CODE_LOOKUP_MAX_FAILS = int(os.getenv("CODE_LOOKUP_MAX_FAILS", "10"))
CODE_LOOKUP_WINDOW_SECONDS = int(os.getenv("CODE_LOOKUP_WINDOW_SECONDS", "3600"))
# Excel importda bir martada maksimal qatorlar.
EXCEL_IMPORT_MAX_ROWS = int(os.getenv("EXCEL_IMPORT_MAX_ROWS", "1000"))
# Faqat DEBUG: Mini App'ni brauzerda imzosiz sinash uchun foydalanuvchi ID (0 = o'chiq)
import hashlib
# --- Webhook (bot polling o'rniga) ---
# URL asosi: Render tashqi URL yoki qo'lda WEBHOOK_BASE
WEBHOOK_BASE = os.getenv("WEBHOOK_BASE", "") or os.getenv("RENDER_EXTERNAL_URL", "")
# Maxfiy token (Telegram X-Telegram-Bot-Api-Secret-Token sarlavhasida yuboradi)
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "") or (
    hashlib.sha256(BOT_TOKEN.encode()).hexdigest()[:40] if BOT_TOKEN else "disabled"
)
WEBHOOK_PATH = "bot/webhook/"
MINIAPP_DEV_USER_ID = int(os.getenv("MINIAPP_DEV_USER_ID", "0"))
_render_url = os.getenv("RENDER_EXTERNAL_URL", "")
MINIAPP_URL = os.getenv("MINIAPP_URL", "") or (f"{_render_url}/app/" if _render_url else "")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.getenv("LOG_LEVEL", "INFO")},
}
