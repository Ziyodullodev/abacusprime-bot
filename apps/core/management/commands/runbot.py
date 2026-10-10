import asyncio

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Telegram botni polling rejimida ishga tushiradi."

    def handle(self, *args, **options):
        from bot.main import run_polling

        asyncio.run(run_polling())
