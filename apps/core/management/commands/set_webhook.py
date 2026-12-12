import asyncio

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Telegram webhook'ini va Mini App menyu tugmasini o'rnatadi (deploy'dan keyin)."

    def handle(self, *args, **options):
        if not settings.BOT_TOKEN:
            self.stdout.write(self.style.WARNING("BOT_TOKEN yo'q — webhook o'rnatilmadi."))
            return
        base = (settings.WEBHOOK_BASE or "").rstrip("/")
        if not base:
            self.stdout.write(self.style.WARNING("WEBHOOK_BASE/RENDER_EXTERNAL_URL yo'q — webhook o'rnatilmadi."))
            return
        url = f"{base}/{settings.WEBHOOK_PATH}"
        asyncio.run(self._run(url))

    async def _run(self, url: str):
        from aiogram.types import MenuButtonWebApp, WebAppInfo

        from bot.main import build_bot

        bot = build_bot()
        try:
            await bot.set_webhook(
                url,
                secret_token=settings.WEBHOOK_SECRET,
                allowed_updates=["message", "callback_query", "chat_member", "my_chat_member"],
                drop_pending_updates=True,
            )
            self.stdout.write(self.style.SUCCESS(f"Webhook o'rnatildi: {url}"))
            if settings.MINIAPP_URL.startswith("https://"):
                await bot.set_chat_menu_button(
                    menu_button=MenuButtonWebApp(text="🎮 O'yinlar", web_app=WebAppInfo(url=settings.MINIAPP_URL))
                )
                self.stdout.write(self.style.SUCCESS(f"Menyu tugmasi: {settings.MINIAPP_URL}"))
        finally:
            await bot.session.close()
