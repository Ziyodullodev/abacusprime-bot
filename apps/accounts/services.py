from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.services.errors import ServiceError
from apps.competitions.services.students import clean_full_name
from apps.core.models import AdminContact, Organizer, Region


def get_organizer(slug: str | None = None) -> Organizer:
    slug = slug or settings.BOT_ORGANIZER_SLUG
    organizer = Organizer.objects.filter(slug=slug, is_active=True).first()
    if organizer is None:
        raise RuntimeError(f"Tashkilotchi '{slug}' topilmadi. Avval `python manage.py seed` ni ishga tushiring.")
    return organizer


def sync_tg_user(organizer: Organizer, telegram_id: int, full_name: str, username: str | None) -> TelegramUser:
    user, created = TelegramUser.objects.get_or_create(
        organizer=organizer,
        telegram_id=telegram_id,
        defaults={"full_name": full_name[:200], "username": (username or "")[:64]},
    )
    changed = []
    if not created:
        if full_name and user.full_name != full_name[:200]:
            user.full_name = full_name[:200]
            changed.append("full_name")
        if (username or "") != user.username:
            user.username = (username or "")[:64]
            changed.append("username")
    if user.bot_blocked:  # yana yozdi — demak botni qayta ishga tushirgan
        user.bot_blocked = False
        changed.append("bot_blocked")
    if telegram_id in settings.BOT_ADMIN_IDS and not user.is_admin:
        user.is_admin = True
        changed.append("is_admin")
    if changed:
        user.save(update_fields=[*changed, "updated_at"])
    return user


def needs_role_choice(user: TelegramUser, teacher: Teacher | None) -> bool:
    """Admin bo'lmagan, ota-ona rolini tanlamagan va ustoz arizasi yo'q foydalanuvchi rol tanlashi kerak."""
    if user.is_admin or teacher is not None:
        return False
    return user.role != TelegramUser.Role.PARENT


def set_role(user: TelegramUser, role: str) -> TelegramUser:
    if role not in TelegramUser.Role.values:
        raise ServiceError("Noma'lum rol.")
    if user.role != role:
        user.role = role
        user.save(update_fields=["role", "updated_at"])
    return user


def reset_role(user: TelegramUser, teacher: Teacher | None) -> None:
    """Rolni qayta tanlash. Ustoz arizasi bor bo'lsa — mumkin emas (ma'lumotlar ustozga bog'langan)."""
    if teacher is not None:
        raise ServiceError("Siz ustoz sifatida ro'yxatdan o'tgansiz, rolni almashtirib bo'lmaydi. Admin bilan bog'laning.")
    set_role(user, TelegramUser.Role.NONE)


def admin_contacts(organizer: Organizer) -> list[AdminContact]:
    return list(AdminContact.objects.filter(organizer=organizer, is_active=True))


def get_teacher(user: TelegramUser) -> Teacher | None:
    return Teacher.objects.select_related("region", "organizer").filter(user=user).first()


def clean_phone(raw: str) -> str:
    digits = "".join(ch for ch in str(raw or "") if ch.isdigit())
    if len(digits) == 9:
        digits = "998" + digits
    if len(digits) < 9 or len(digits) > 15:
        raise ServiceError("Telefon raqam noto'g'ri. Masalan: +998901234567")
    return "+" + digits


@transaction.atomic
def submit_teacher_application(
    user: TelegramUser, *, full_name: str, phone: str, region_id: int, center_name: str
) -> Teacher:
    region = Region.objects.filter(id=region_id).first()
    if region is None:
        raise ServiceError("Hudud topilmadi.")
    center = " ".join(str(center_name or "").split())
    if len(center) < 2:
        raise ServiceError("O'quv markazi nomi juda qisqa.")

    existing = Teacher.objects.select_for_update().filter(user=user).first()
    if existing and existing.status == Teacher.Status.APPROVED:
        raise ServiceError("Siz allaqachon tasdiqlangan ustozsiz.")
    if existing and existing.status == Teacher.Status.PENDING:
        raise ServiceError("Arizangiz ko'rib chiqilmoqda. Iltimos, kuting.")

    values = {
        "organizer": user.organizer,
        "full_name": clean_full_name(full_name),
        "phone": clean_phone(phone),
        "region": region,
        "center_name": center[:200],
        "status": Teacher.Status.PENDING,
        "reviewed_by": None,
        "reviewed_at": None,
    }
    set_role(user, TelegramUser.Role.TEACHER)
    if existing:  # avval rad etilgan — qayta ariza
        for key, value in values.items():
            setattr(existing, key, value)
        existing.save()
        return existing
    return Teacher.objects.create(user=user, **values)


@transaction.atomic
def review_teacher(admin: TelegramUser, teacher_id: int, approve: bool) -> tuple[Teacher, bool]:
    """Ustoz arizasini ko'rib chiqadi. Qaytaradi: (ustoz, holat_o'zgardimi)."""
    if not admin.is_admin:
        raise ServiceError("Bu amal faqat adminlar uchun.")
    teacher = (
        Teacher.objects.select_for_update()
        .select_related("user", "region")
        .filter(id=teacher_id, organizer=admin.organizer)
        .first()
    )
    if teacher is None:
        raise ServiceError("Ariza topilmadi.")
    if teacher.status != Teacher.Status.PENDING:
        return teacher, False  # boshqa admin allaqachon ko'rib chiqqan
    teacher.status = Teacher.Status.APPROVED if approve else Teacher.Status.REJECTED
    teacher.reviewed_by = admin
    teacher.reviewed_at = timezone.now()
    teacher.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
    return teacher, True


def pending_teachers(organizer: Organizer):
    return Teacher.objects.filter(organizer=organizer, status=Teacher.Status.PENDING).select_related("region", "user")


def admin_users(organizer: Organizer):
    return TelegramUser.objects.filter(organizer=organizer, is_admin=True, is_blocked=False)


def registration_regions(organizer: Organizer) -> list[Region]:
    """Faol musobaqa hududlari; sozlanmagan bo'lsa — barcha hududlar."""
    from apps.competitions.models import Competition

    competition = Competition.objects.filter(organizer=organizer, is_active=True).order_by("-year").first()
    if competition is not None:
        regions = list(competition.regions.all())
        if regions:
            return regions
    return list(Region.objects.all())
