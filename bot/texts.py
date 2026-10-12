from html import escape

from apps.accounts.models import Teacher
from apps.competitions.models import StageParticipant, Student

# ---------- Tugmalar ----------
BTN_CANCEL = "❌ Bekor qilish"
BTN_FIND_CHILD = "🔎 Farzand natijasi"
BTN_MY_CHILDREN = "👶 Farzandlarim"
BTN_BECOME_TEACHER = "📝 Qayta ariza yuborish"
BTN_CONTACT_ADMIN = "📞 Admin bilan bog'lanish"
BTN_APPLICATION_STATUS = "⏳ Arizam holati"
BTN_ADD_STUDENT = "➕ O'quvchi qo'shish"
BTN_IMPORT_EXCEL = "📥 Excel orqali yuklash"
BTN_MY_STUDENTS = "📋 O'quvchilarim"
BTN_EXPORT = "📤 Ro'yxatni yuklab olish"
BTN_STATS = "📊 Statistika"
BTN_ADMIN_PENDING = "🛡 Kutilayotgan ustozlar"
BTN_ADMIN_CHANNELS = "📢 Majburiy kanallar"
BTN_ADMIN_EXPORT = "📑 Ro'yxat olish"
BTN_ADMIN_BROADCAST = "✉️ Xabar yuborish"
BTN_SEND_CONTACT = "📱 Raqamni yuborish"

# ---------- Xabarlar ----------
WELCOME = (
    "Assalomu alaykum, <b>{name}</b>!\n\n"
    "Bu — <b>{organizer}</b> mental arifmetika chempionati boti."
)
MAIN_MENU = "Asosiy menyu:"
ASK_ROLE = "Siz kim sifatida kirmoqchisiz? 👇"
ROLE_PARENT_CHOSEN = "👪 Ota-ona sifatida kirdingiz."
NO_CONTACTS = "Aloqa ma'lumotlari hali kiritilmagan. Iltimos, keyinroq urinib ko'ring."
CANCELLED = "Bekor qilindi."
UNKNOWN = "Tushunmadim. Quyidagi menyudan foydalaning 👇"
ERROR = "Kutilmagan xatolik yuz berdi. Iltimos, qayta urinib ko'ring."

ASK_CODE = (
    "Farzandingizning <b>shaxsiy kodini</b> kiriting.\n"
    "Kodni ustozingizdan olasiz. Masalan: <code>{example}</code>"
)
NO_CHILDREN = "Hali farzand qo'shilmagan. «{btn}» tugmasini bosib, kodni kiriting.".format(btn=BTN_FIND_CHILD)

REG_ASK_NAME = "Ustoz sifatida ro'yxatdan o'tish.\n\n1/4. <b>F.I.Sh.</b> ni kiriting:"
REG_ASK_PHONE = "2/4. <b>Telefon raqamingizni</b> yuboring (tugma orqali yoki yozib):"
REG_ASK_REGION = "3/4. <b>Hududingizni</b> tanlang:"
REG_ASK_CENTER = "4/4. <b>O'quv markazingiz</b> (yoki maktab) nomini kiriting:"
REG_WRONG_CONTACT = "Iltimos, o'zingizning raqamingizni yuboring."
REG_SUBMITTED = "✅ Arizangiz yuborildi. Admin tasdiqlagach, sizga xabar keladi."
REG_PENDING = "⏳ Arizangiz ko'rib chiqilmoqda. Tasdiqlangach, xabar beramiz."
REG_APPROVED = "🎉 Arizangiz <b>tasdiqlandi</b>! Endi shogirdlaringizni ro'yxatga olishingiz mumkin."
REG_REJECTED = "❌ Afsuski, arizangiz rad etildi. Savollar bo'lsa, tashkilotchiga murojaat qiling."

ADD_ASK_NAME = "O'quvchining <b>F.I.Sh.</b> ni kiriting:"
ADD_ASK_AGE = "<b>{name}</b> — yoshini kiriting (masalan: 7):"
ADD_NEXT = "Keyingi o'quvchining F.I.Sh. ni kiriting yoki «{btn}» ni bosing.".format(btn=BTN_CANCEL)

IMPORT_INSTRUCTIONS = (
    "📥 <b>Excel orqali yuklash</b>\n\n"
    "1. Shablonni yuklab oling.\n"
    "2. Har qatorga: <b>F.I.Sh.</b> va <b>Yosh</b>.\n"
    "3. To'ldirilgan faylni shu yerga yuboring (.xlsx).\n\n"
    "Bot har bir o'quvchiga kod beradi va yosh toifasini avtomatik aniqlaydi."
)
IMPORT_WRONG_FILE = "Iltimos, <b>.xlsx</b> formatdagi Excel fayl yuboring."
IMPORT_TOO_BIG = "Fayl juda katta (maksimal 5 MB)."
IMPORT_PROCESSING = "⏳ Fayl tekshirilmoqda..."

ASK_NEW_NAME = "Yangi <b>F.I.Sh.</b> ni kiriting:"
ASK_NEW_AGE = "Yangi <b>yosh</b>ni kiriting:"
CONFIRM_DELETE = "<b>{name}</b> ro'yxatdan o'chirilsinmi?"
DELETED = "🗑 O'chirildi."

SUBSCRIBE_REQUIRED = (
    "📢 Botdan foydalanish uchun quyidagi kanallarimizga <b>obuna bo'ling</b>, "
    "so'ng «✅ Tekshirish» tugmasini bosing."
)
SUBSCRIBE_INSTAGRAM_NOTE = "\n\n📸 Instagram sahifamizga ham obuna bo'lishingiz kerak."
SUBSCRIBE_NOT_YET = "Siz hali barcha kanallarga obuna bo'lmagansiz."
SUBSCRIBE_OK = "✅ Rahmat! Obuna tasdiqlandi."

CHANNELS_EMPTY = "📢 <b>Majburiy kanallar</b>\n\nHozircha ro'yxat bo'sh."
CHANNEL_ADD_TG = (
    "➕ <b>Telegram kanal qo'shish</b>\n\n"
    "1. Botni kanalga <b>admin</b> qiling (a'zolikni tekshirish uchun shart).\n"
    "2. Kanaldan istalgan postni shu yerga <b>forward</b> qiling yoki kanal @username'ini yuboring."
)
CHANNEL_ADD_IG = "➕ <b>Instagram qo'shish</b>\n\nSahifa havolasini yoki @username'ini yuboring:"

EXPORT_CHOOSE = "📑 <b>Ro'yxat olish</b>\n\nQaysi ro'yxat kerak?"
EXPORT_CATEGORY = "👨‍🎓 <b>O'quvchilar</b>\n\nYosh toifasini tanlang:"

BROADCAST_CHOOSE = "✉️ <b>Xabar yuborish</b>\n\nKimga yuboramiz?"
BROADCAST_CATEGORY = "👨‍🎓 <b>O'quvchilarga</b> (kodini botga kiritgan ota-onalarga)\n\nYosh toifasini tanlang:"
BROADCAST_ASK_MESSAGE = (
    "Qabul qiluvchilar: <b>{audience}</b> — <b>{count}</b> kishi.\n\n"
    "Endi xabarni yuboring: matn, rasm, video, fayl yoki ovozli xabar."
)
BROADCAST_EMPTY = "Bu auditoriyada hozircha hech kim yo'q."
BROADCAST_CONFIRM = "Yuqoridagi xabar <b>{count}</b> kishiga ({audience}) yuborilsinmi?"
EMPTY_LIST = "Ro'yxatingiz hozircha bo'sh. «{btn}» tugmasi orqali qo'shing.".format(btn=BTN_ADD_STUDENT)


def h(value) -> str:
    return escape(str(value), quote=False)


def format_seconds(total: int) -> str:
    return f"{total // 60}:{total % 60:02d}"


def student_line(s: Student) -> str:
    flag = " ⚠️" if s.is_age_exception else ""
    return f"{s.full_name} · {s.age} yosh{flag}"


def student_card(s: Student, *, for_teacher: bool) -> str:
    lines = [
        f"👤 <b>{h(s.full_name)}</b>",
        f"🆔 Kod: <code>{h(s.code)}</code>",
        f"🎂 Yosh: {s.age} — <b>{h(s.age_category.name)}</b> toifasi",
    ]
    if s.is_age_exception:
        lines.append("⚠️ Istisno: yoshi toifa chegarasidan kichik")
    lines.append(f"📍 Hudud: {h(s.region.name)}")
    if not for_teacher:
        lines.append(f"👨‍🏫 Ustoz: {h(s.teacher.full_name)} ({h(s.teacher.center_name)})")
    return "\n".join(lines)


def participation_lines(participations: list[StageParticipant]) -> str:
    if not participations:
        return ""
    lines = ["", "<b>Bosqichlar:</b>"]
    for p in participations:
        stage = p.stage
        title = f"{stage.number}-bosqich"
        result = getattr(p, "result", None)
        if not stage.results_published or result is None:
            lines.append(f"• {title}: ro'yxatda ✅ — natija hali e'lon qilinmagan")
            continue
        text = f"• {title}: <b>{result.score}</b> ball, {format_seconds(result.time_seconds)}"
        if result.rank_in_category:
            text += f", toifada <b>{result.rank_in_category}</b>-o'rin"
        if p.status == StageParticipant.Status.PASSED:
            text += " — 🎉 keyingi bosqichga o'tdi"
        elif p.status == StageParticipant.Status.ELIMINATED:
            text += " — ishtirok uchun rahmat 🌟"
        lines.append(text)
    return "\n".join(lines)


def admin_contacts(contacts) -> str:
    blocks = []
    for c in contacts:
        lines = []
        if c.phone:
            lines.append(f"📱 {h(c.phone)}")
        if c.telegram_username:
            lines.append(f"💬 @{h(c.telegram_username)}")
        if c.description:
            lines.append(f"ℹ️ {h(c.description)}")
        if lines:
            blocks.append("\n".join(lines))
    return "📞 <b>Admin bilan bog'lanish</b>\n\n" + "\n\n".join(blocks)


def teacher_application(t: Teacher) -> str:
    username = f" (@{h(t.user.username)})" if t.user.username else ""
    return (
        "🆕 <b>Yangi ustoz arizasi</b>\n\n"
        f"👤 {h(t.full_name)}{username}\n"
        f"📱 {h(t.phone)}\n"
        f"📍 {h(t.region.name)}\n"
        f"🏫 {h(t.center_name)}"
    )


def teacher_application_preview(data: dict, region_name: str) -> str:
    return (
        "Ma'lumotlarni tekshiring:\n\n"
        f"👤 {h(data['full_name'])}\n"
        f"📱 {h(data['phone'])}\n"
        f"📍 {h(region_name)}\n"
        f"🏫 {h(data['center_name'])}"
    )


MENU_BUTTONS = frozenset({
    BTN_CANCEL, BTN_CONTACT_ADMIN, BTN_FIND_CHILD, BTN_MY_CHILDREN, BTN_BECOME_TEACHER, BTN_APPLICATION_STATUS,
    BTN_ADD_STUDENT, BTN_IMPORT_EXCEL, BTN_MY_STUDENTS, BTN_EXPORT, BTN_STATS, BTN_ADMIN_PENDING,
    BTN_ADMIN_CHANNELS, BTN_ADMIN_EXPORT, BTN_ADMIN_BROADCAST,
})
