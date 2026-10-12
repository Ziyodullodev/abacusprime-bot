from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo
from django.conf import settings
from aiogram.utils.keyboard import InlineKeyboardBuilder

from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.models import Student
from apps.core.models import Region
from bot import texts

GAMES_BTN = "🎮 O'yinlar"
from bot.callbacks import (
    BroadcastActionCb, BroadcastCb, ChannelCb, ChildCb, ConfirmCb, ExportCb, RegionCb, RoleCb, StudentCb,
    StudentsPageCb, SubCheckCb, TeacherReviewCb,
)

STUDENTS_PER_PAGE = 10


def _reply(rows) -> ReplyKeyboardMarkup:
    keyboard = [[b if isinstance(b, KeyboardButton) else KeyboardButton(text=b) for b in row] for row in rows]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


def _games_button() -> KeyboardButton | None:
    url = settings.MINIAPP_URL
    if url.startswith("https://"):
        return KeyboardButton(text=GAMES_BTN, web_app=WebAppInfo(url=url))
    return None


def main_menu(user: TelegramUser, teacher: Teacher | None) -> ReplyKeyboardMarkup:
    games = _games_button()
    rows: list[list[KeyboardButton]] = [[games]] if games else []
    if teacher is not None:  # ustoz: farzand tugmalari kerak emas
        if teacher.is_approved:
            rows += [
                [texts.BTN_ADD_STUDENT, texts.BTN_IMPORT_EXCEL],
                [texts.BTN_MY_STUDENTS, texts.BTN_EXPORT],
                [texts.BTN_STATS],
            ]
        elif teacher.status == Teacher.Status.PENDING:
            rows.append([texts.BTN_APPLICATION_STATUS])
        else:
            rows.append([texts.BTN_BECOME_TEACHER])
    elif user.role == TelegramUser.Role.PARENT and not user.is_admin:
        rows.append([texts.BTN_FIND_CHILD, texts.BTN_MY_CHILDREN])
    if user.is_admin:
        rows += [
            [texts.BTN_ADMIN_PENDING],
            [texts.BTN_ADMIN_CHANNELS],
            [texts.BTN_ADMIN_EXPORT, texts.BTN_ADMIN_BROADCAST],
        ]
    else:
        rows.append([texts.BTN_CONTACT_ADMIN])
    return _reply(rows)


def role_choice() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="👨‍🏫 Ustoz", callback_data=RoleCb(role=TelegramUser.Role.TEACHER))
    kb.button(text="👪 Ota-ona", callback_data=RoleCb(role=TelegramUser.Role.PARENT))
    return kb.as_markup()


def contact_links(contacts) -> InlineKeyboardMarkup | None:
    kb = InlineKeyboardBuilder()
    for c in contacts:
        if c.telegram_username:
            kb.button(text=f"✍️ @{c.telegram_username} ga yozish", url=f"https://t.me/{c.telegram_username}")
    kb.adjust(1)
    return kb.as_markup() if kb.buttons else None


def cancel_menu() -> ReplyKeyboardMarkup:
    return _reply([[texts.BTN_CANCEL]])


def contact_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=texts.BTN_SEND_CONTACT, request_contact=True)],
            [KeyboardButton(text=texts.BTN_CANCEL)],
        ],
        resize_keyboard=True,
    )


def regions(regions: list[Region]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for region in regions:
        kb.button(text=region.name, callback_data=RegionCb(region_id=region.id))
    kb.adjust(2)
    return kb.as_markup()


def confirm(yes: str = "✅ Tasdiqlash", no: str = "❌ Bekor qilish") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=yes, callback_data=ConfirmCb(action="yes"))
    kb.button(text=no, callback_data=ConfirmCb(action="no"))
    return kb.as_markup()


def teacher_review(teacher_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Tasdiqlash", callback_data=TeacherReviewCb(teacher_id=teacher_id, approve=True))
    kb.button(text="❌ Rad etish", callback_data=TeacherReviewCb(teacher_id=teacher_id, approve=False))
    return kb.as_markup()


def students_page(students: list[Student], page: int, total: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in students:
        kb.button(text=texts.student_line(s), callback_data=StudentCb(action="view", student_id=s.id, page=page))
    kb.adjust(1)
    pages = max(1, -(-total // STUDENTS_PER_PAGE))
    if pages > 1:
        nav = InlineKeyboardBuilder()
        if page > 0:
            nav.button(text="◀️", callback_data=StudentsPageCb(page=page - 1))
        nav.button(text=f"{page + 1}/{pages}", callback_data=StudentsPageCb(page=page))
        if page < pages - 1:
            nav.button(text="▶️", callback_data=StudentsPageCb(page=page + 1))
        kb.row(*nav.buttons)
    return kb.as_markup()


def student_actions(student_id: int, page: int, editable: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if editable:
        kb.button(text="✏️ F.I.Sh.", callback_data=StudentCb(action="edit_name", student_id=student_id, page=page))
        kb.button(text="✏️ Yosh", callback_data=StudentCb(action="edit_age", student_id=student_id, page=page))
        kb.button(text="🗑 O'chirish", callback_data=StudentCb(action="delete", student_id=student_id, page=page))
    kb.button(text="⬅️ Ro'yxatga", callback_data=StudentsPageCb(page=page))
    if editable:
        kb.adjust(2, 1, 1)
    else:
        kb.adjust(1)
    return kb.as_markup()


def delete_confirm(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑 Ha, o'chirish", callback_data=StudentCb(action="delete_yes", student_id=student_id, page=page))
    kb.button(text="⬅️ Yo'q", callback_data=StudentCb(action="view", student_id=student_id, page=page))
    return kb.as_markup()


def children(students: list[Student]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in students:
        kb.button(text=f"{s.full_name} · {s.code}", callback_data=ChildCb(action="view", student_id=s.id))
    kb.adjust(1)
    return kb.as_markup()


def child_actions(student_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🔄 Yangilash", callback_data=ChildCb(action="view", student_id=student_id))
    kb.button(text="➖ Ro'yxatimdan olib tashlash", callback_data=ChildCb(action="unlink", student_id=student_id))
    kb.adjust(1)
    return kb.as_markup()


# ---------- Majburiy obuna ----------

def subscribe(channels) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for c in channels:
        icon = "📸" if c.kind == "instagram" else "📢"
        kb.button(text=f"{icon} {c.title}", url=c.url)
    kb.button(text="✅ Tekshirish", callback_data=SubCheckCb())
    kb.adjust(1)
    return kb.as_markup()


# ---------- Admin ----------

def channels_admin(channels) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for c in channels:
        icon = "📸" if c.kind == "instagram" else "📢"
        kb.button(text=f"{icon} {c.title}", url=c.url)
        kb.button(text="🗑", callback_data=ChannelCb(action="delete", channel_id=c.id))
    kb.adjust(*([2] * len(channels)))
    kb.row(
        InlineKeyboardButton(text="➕ Telegram kanal", callback_data=ChannelCb(action="add_tg").pack()),
        InlineKeyboardButton(text="➕ Instagram", callback_data=ChannelCb(action="add_ig").pack()),
    )
    return kb.as_markup()


def export_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="👨‍🎓 O'quvchilar", callback_data=ExportCb(kind="categories"))
    kb.button(text="👨‍🏫 O'qituvchilar", callback_data=ExportCb(kind="teachers"))
    kb.adjust(2)
    return kb.as_markup()


def export_categories(categories) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for c in categories:
        kb.button(text=c.name, callback_data=ExportCb(kind="students", category_id=c.id))
    kb.adjust(2)
    kb.row(InlineKeyboardButton(text="📦 Barchasini olish", callback_data=ExportCb(kind="students").pack()))
    kb.row(InlineKeyboardButton(text="⬅️ Orqaga", callback_data=ExportCb(kind="menu").pack()))
    return kb.as_markup()


def broadcast_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="👥 Barchaga", callback_data=BroadcastCb(audience="all"))
    kb.button(text="👨‍🏫 O'qituvchilarga", callback_data=BroadcastCb(audience="teachers"))
    kb.button(text="👨‍🎓 O'quvchilarga", callback_data=BroadcastCb(audience="parents_menu"))
    kb.adjust(1)
    return kb.as_markup()


def broadcast_categories(categories) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for c in categories:
        kb.button(text=c.name, callback_data=BroadcastCb(audience="parents", category_id=c.id))
    kb.adjust(2)
    kb.row(InlineKeyboardButton(
        text="📦 Barcha o'quvchilarga", callback_data=BroadcastCb(audience="parents").pack(),
    ))
    kb.row(InlineKeyboardButton(text="⬅️ Orqaga", callback_data=BroadcastCb(audience="menu").pack()))
    return kb.as_markup()


def broadcast_confirm() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Yuborish", callback_data=BroadcastActionCb(action="send"))
    kb.button(text="❌ Bekor qilish", callback_data=BroadcastActionCb(action="cancel"))
    return kb.as_markup()


def broadcast_stop(broadcast_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⏹ To'xtatish", callback_data=BroadcastActionCb(action="stop", broadcast_id=broadcast_id))
    return kb.as_markup()
