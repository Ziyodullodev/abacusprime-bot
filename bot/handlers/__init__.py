from aiogram import Router

from bot.handlers import (
    admin, admin_broadcast, admin_channels, admin_export, common, fallback, parent, teacher, teacher_register,
)


def build_router() -> Router:
    root = Router(name="root")
    # Faqat shaxsiy chat. Guruh/kanal boshqaruvi — MVP-3.
    root.message.filter(lambda m: m.chat.type == "private")
    root.include_routers(
        common.router,  # /start, bekor qilish — birinchi
        admin.router,
        admin_channels.router,
        admin_export.router,
        admin_broadcast.router,
        teacher_register.router,
        teacher.router,
        parent.router,
        fallback.router,  # eng oxirida
    )
    return root
