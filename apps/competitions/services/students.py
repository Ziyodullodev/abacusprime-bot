import re
from dataclasses import dataclass, field

from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Count

from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.models import AgeCategory, Competition, ParentLink, Stage, StageParticipant, Student
from apps.competitions.services.categories import parse_age, resolve_category
from apps.competitions.services.codes import generate_code, normalize_code
from apps.competitions.services.errors import ServiceError
from apps.core.models import Organizer

NAME_MIN_LEN = 3
NAME_MAX_LEN = 200
_SPACES_RE = re.compile(r"\s+")


# ---------- Musobaqa va bosqich ----------

def get_active_competition(organizer: Organizer) -> Competition:
    competition = (
        Competition.objects.filter(organizer=organizer, is_active=True).order_by("-year", "-created_at").first()
    )
    if competition is None:
        raise ServiceError("Hozircha faol musobaqa yo'q. Tez orada e'lon qilinadi.")
    return competition


def get_registration_stage(competition: Competition) -> Stage:
    stage = competition.stages.filter(number=Stage.Number.FIRST).first()
    if stage is None:
        raise ServiceError("1-bosqich hali sozlanmagan. Administratorga murojaat qiling.")
    return stage


def ensure_list_editable(stage: Stage) -> None:
    if not stage.is_list_editable():
        raise ServiceError("Ro'yxatga olish muddati tugagan. Ro'yxatni o'zgartirib bo'lmaydi.")


# ---------- Validatsiya ----------

def clean_full_name(raw: str) -> str:
    name = _SPACES_RE.sub(" ", str(raw or "")).strip()
    if len(name) < NAME_MIN_LEN:
        raise ServiceError("F.I.Sh. juda qisqa.")
    if len(name) > NAME_MAX_LEN:
        raise ServiceError("F.I.Sh. juda uzun.")
    if not any(ch.isalpha() for ch in name):
        raise ServiceError("F.I.Sh. harflardan iborat bo'lishi kerak.")
    return name


def _name_key(name: str) -> str:
    return _SPACES_RE.sub(" ", name).strip().casefold().replace("‘", "'").replace("ʻ", "'").replace("`", "'")


def _is_duplicate(teacher: Teacher, competition: Competition, full_name: str, age: int, exclude_id=None) -> bool:
    key = _name_key(full_name)
    qs = Student.objects.filter(teacher=teacher, competition=competition, age=age)
    if exclude_id:
        qs = qs.exclude(id=exclude_id)
    return any(_name_key(n) == key for n in qs.values_list("full_name", flat=True))


def validate_age(organizer: Organizer, raw) -> int:
    age = parse_age(raw)
    resolve_category(AgeCategory.objects.filter(organizer=organizer), age)
    return age


def _require_approved(teacher: Teacher) -> None:
    if not teacher.is_approved:
        raise ServiceError("Sizning ustoz arizangiz hali tasdiqlanmagan.")


# ---------- O'quvchi CRUD ----------

def _create_with_unique_code(**fields) -> Student:
    prefix = fields["organizer"].code_prefix
    for _ in range(10):
        try:
            with transaction.atomic():
                return Student.objects.create(code=generate_code(prefix), **fields)
        except IntegrityError:
            continue  # kod to'qnashuvi — juda kam ehtimol, qayta urinamiz
    raise ServiceError("Kod yaratib bo'lmadi, qayta urinib ko'ring.")


@transaction.atomic
def create_student(teacher: Teacher, full_name: str, age, *, allow_duplicate: bool = False) -> Student:
    _require_approved(teacher)
    competition = get_active_competition(teacher.organizer)
    stage = get_registration_stage(competition)
    ensure_list_editable(stage)

    name = clean_full_name(full_name)
    age = parse_age(age)
    category, is_exception = resolve_category(AgeCategory.objects.filter(organizer=teacher.organizer), age)

    if not allow_duplicate and _is_duplicate(teacher, competition, name, age):
        raise ServiceError(f"«{name}» ({age} yosh) ro'yxatingizda allaqachon bor.")

    student = _create_with_unique_code(
        organizer=teacher.organizer,
        competition=competition,
        teacher=teacher,
        region=teacher.region,
        age_category=category,
        full_name=name,
        age=age,
        is_age_exception=is_exception,
    )
    StageParticipant.objects.create(stage=stage, student=student)
    return student


def get_teacher_student(teacher: Teacher, student_id: int) -> Student:
    student = Student.objects.select_related("age_category", "region").filter(id=student_id, teacher=teacher).first()
    if student is None:
        raise ServiceError("O'quvchi topilmadi.")
    return student


@transaction.atomic
def update_student(teacher: Teacher, student_id: int, *, full_name: str | None = None, age=None) -> Student:
    _require_approved(teacher)
    student = get_teacher_student(teacher, student_id)
    ensure_list_editable(get_registration_stage(student.competition))

    if full_name is not None:
        student.full_name = clean_full_name(full_name)
    if age is not None:
        student.age = parse_age(age)
        student.age_category, student.is_age_exception = resolve_category(
            AgeCategory.objects.filter(organizer=teacher.organizer), student.age
        )
    if _is_duplicate(teacher, student.competition, student.full_name, student.age, exclude_id=student.id):
        raise ServiceError(f"«{student.full_name}» ({student.age} yosh) ro'yxatingizda allaqachon bor.")
    student.save()
    return student


@transaction.atomic
def delete_student(teacher: Teacher, student_id: int) -> None:
    _require_approved(teacher)
    student = get_teacher_student(teacher, student_id)
    ensure_list_editable(get_registration_stage(student.competition))
    if student.participations.filter(result__isnull=False).exists():
        raise ServiceError("Natijasi kiritilgan o'quvchini o'chirib bo'lmaydi.")
    student.delete()


def teacher_students(teacher: Teacher):
    try:
        competition = get_active_competition(teacher.organizer)
    except ServiceError:
        return Student.objects.none()
    return (
        Student.objects.filter(teacher=teacher, competition=competition)
        .select_related("age_category", "region", "teacher")
        .order_by("age_category__order", "full_name")
    )


def admin_students(organizer: Organizer, age_category_id: int | None = None):
    """Faol musobaqaning barcha o'quvchilari (admin eksporti uchun)."""
    competition = get_active_competition(organizer)
    qs = Student.objects.filter(organizer=organizer, competition=competition)
    if age_category_id:
        qs = qs.filter(age_category_id=age_category_id)
    return qs.select_related("age_category", "region", "teacher").order_by(
        "region__order", "age_category__order", "full_name"
    )


def admin_teachers(organizer: Organizer):
    return (
        Teacher.objects.filter(organizer=organizer)
        .select_related("region", "user")
        .annotate(student_count=Count("students"))
        .order_by("status", "region__order", "full_name")
    )


def age_categories(organizer: Organizer) -> list[AgeCategory]:
    return list(AgeCategory.objects.filter(organizer=organizer))


@dataclass
class TeacherStats:
    total: int = 0
    by_category: list[tuple[str, int]] = field(default_factory=list)
    exceptions: int = 0


def teacher_stats(teacher: Teacher) -> TeacherStats:
    stats = TeacherStats()
    counts: dict[str, int] = {}
    for student in teacher_students(teacher):
        stats.total += 1
        counts[student.age_category.name] = counts.get(student.age_category.name, 0) + 1
        stats.exceptions += student.is_age_exception
    categories = AgeCategory.objects.filter(organizer=teacher.organizer).values_list("name", flat=True)
    stats.by_category = [(name, counts.get(name, 0)) for name in categories]
    return stats


# ---------- Ota-ona: kod orqali qidirish ----------

def _fail_key(user: TelegramUser) -> str:
    return f"code-lookup-fails:{user.organizer_id}:{user.telegram_id}"


def find_student_by_code(user: TelegramUser, raw_code: str) -> Student:
    """Kod bo'yicha o'quvchini topadi va ota-onaga bog'laydi. Brute-force'dan himoyalangan."""
    key = _fail_key(user)
    fails = cache.get(key, 0)
    if fails >= settings.CODE_LOOKUP_MAX_FAILS:
        raise ServiceError("Juda ko'p noto'g'ri urinish. Birozdan keyin qayta urinib ko'ring.")

    code = normalize_code(raw_code, user.organizer.code_prefix)
    student = None
    if code:
        student = (
            Student.objects.select_related("age_category", "region", "teacher", "competition")
            .filter(organizer=user.organizer, code=code)
            .first()
        )
    if student is None:
        cache.set(key, fails + 1, settings.CODE_LOOKUP_WINDOW_SECONDS)
        example = f"{user.organizer.code_prefix}-7K3M9"
        raise ServiceError(f"Bunday kod topilmadi. Kodni tekshirib qayta kiriting (masalan: {example}).")

    ParentLink.objects.get_or_create(parent=user, student=student)
    return student


def parent_children(user: TelegramUser):
    return (
        Student.objects.filter(parent_links__parent=user)
        .select_related("age_category", "region", "teacher", "competition")
        .order_by("full_name")
    )


def get_parent_child(user: TelegramUser, student_id: int) -> Student:
    student = parent_children(user).filter(id=student_id).first()
    if student is None:
        raise ServiceError("Farzand topilmadi.")
    return student


def unlink_child(user: TelegramUser, student_id: int) -> None:
    ParentLink.objects.filter(parent=user, student_id=student_id).delete()


def student_participations(student: Student):
    return (
        student.participations.select_related("stage", "result")
        .order_by("stage__number")
    )
