import io
import re
from datetime import timedelta

import pytest
from django.utils import timezone
from openpyxl import Workbook

from apps.accounts import services as accounts
from apps.accounts.models import TelegramUser, Teacher
from apps.competitions.models import AgeCategory, ParentLink, Stage, StageParticipant, Student
from apps.competitions.services import excel
from apps.competitions.services import students as svc
from apps.competitions.services.categories import parse_age, resolve_category
from apps.competitions.services.codes import generate_code, normalize_code
from apps.competitions.services.errors import ServiceError
from tests.conftest import make_teacher


# ---------- Yosh toifalari ----------

@pytest.mark.parametrize(
    "age, expected, exception",
    [
        (4, "5-6 yosh", True),
        (5, "5-6 yosh", False),
        (6, "5-6 yosh", False),
        (7, "7-8 yosh", False),
        (8, "7-8 yosh", False),
        (9, "9-10 yosh", False),
        (10, "9-10 yosh", False),
        (11, "11+ yosh", False),
        (14, "11+ yosh", False),
        (15, "11+ yosh", False),
    ],
)
def test_resolve_category(organizer, age, expected, exception):
    category, is_exception = resolve_category(AgeCategory.objects.filter(organizer=organizer), age)
    assert category.name == expected
    assert is_exception is exception


@pytest.mark.parametrize("age", [0, 3, 16, 40])
def test_resolve_category_out_of_range(organizer, age):
    with pytest.raises(ServiceError, match="4 dan 15 gacha"):
        resolve_category(AgeCategory.objects.filter(organizer=organizer), age)


@pytest.mark.parametrize("raw, expected", [("7", 7), (" 10 ", 10), ("7 yosh", 7), (8, 8), (9.0, 9)])
def test_parse_age(raw, expected):
    assert parse_age(raw) == expected


@pytest.mark.parametrize("raw", ["", "yetti", "7.5", 7.5, None, "-3"])
def test_parse_age_invalid(raw):
    with pytest.raises(ServiceError):
        parse_age(raw)


# ---------- Kodlar ----------

def test_generate_code_format():
    codes = {generate_code("AP") for _ in range(500)}
    assert len(codes) == 500
    assert all(re.fullmatch(r"AP-[2-9A-HJKMNP-Z]{5}", c) for c in codes)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("AP-7K3M9", "AP-7K3M9"),
        ("ap-7k3m9", "AP-7K3M9"),
        (" AP 7K3M9 ", "AP-7K3M9"),
        ("AP7K3M9", "AP-7K3M9"),
        ("7k3m9", "AP-7K3M9"),
        ("XY-7K3M9", None),
        ("AP-7K3M", None),
        ("AP-7K3M90", None),
        ("hello", None),
        ("", None),
    ],
)
def test_normalize_code(raw, expected):
    assert normalize_code(raw, "AP") == expected


# ---------- O'quvchi qo'shish ----------

def test_create_student(teacher):
    student = svc.create_student(teacher, "  Aliyev   Ali  ", "7")
    assert student.full_name == "Aliyev Ali"
    assert student.age == 7
    assert student.age_category.name == "7-8 yosh"
    assert student.region == teacher.region
    assert re.fullmatch(r"AP-[A-Z0-9]{5}", student.code)
    participation = StageParticipant.objects.get(student=student)
    assert participation.stage.number == Stage.Number.FIRST


def test_create_student_age_exception(teacher):
    student = svc.create_student(teacher, "Kichkina Bola", 4)
    assert student.age_category.name == "5-6 yosh"
    assert student.is_age_exception


def test_create_student_duplicate(teacher):
    svc.create_student(teacher, "Aliyev Ali", 7)
    with pytest.raises(ServiceError, match="allaqachon bor"):
        svc.create_student(teacher, "ALIYEV  ali", 7)
    # Yoshi boshqa — boshqa bola
    svc.create_student(teacher, "Aliyev Ali", 9)


def test_same_student_name_for_other_teacher_is_allowed(organizer, region, teacher):
    other = make_teacher(organizer, region, telegram_id=2002)
    svc.create_student(teacher, "Aliyev Ali", 7)
    svc.create_student(other, "Aliyev Ali", 7)
    assert Student.objects.count() == 2


def test_pending_teacher_cannot_add(organizer, region):
    pending = make_teacher(organizer, region, telegram_id=3003, status=Teacher.Status.PENDING)
    with pytest.raises(ServiceError, match="tasdiqlanmagan"):
        svc.create_student(pending, "Aliyev Ali", 7)


def _stage1(teacher):
    return svc.get_registration_stage(svc.get_active_competition(teacher.organizer))


def test_deadline_blocks_changes(teacher):
    student = svc.create_student(teacher, "Aliyev Ali", 7)
    stage = _stage1(teacher)
    stage.list_deadline = timezone.now() - timedelta(minutes=1)
    stage.save()

    with pytest.raises(ServiceError, match="muddati tugagan"):
        svc.create_student(teacher, "Valiyev Vali", 8)
    with pytest.raises(ServiceError, match="muddati tugagan"):
        svc.update_student(teacher, student.id, age=8)
    with pytest.raises(ServiceError, match="muddati tugagan"):
        svc.delete_student(teacher, student.id)


def test_locked_stage_blocks_changes(teacher):
    stage = _stage1(teacher)
    stage.is_locked = True
    stage.save()
    with pytest.raises(ServiceError, match="muddati tugagan"):
        svc.create_student(teacher, "Aliyev Ali", 7)


def test_update_student_recategorizes(teacher):
    student = svc.create_student(teacher, "Aliyev Ali", 6)
    updated = svc.update_student(teacher, student.id, age=9)
    assert updated.age_category.name == "9-10 yosh"
    assert updated.code == student.code  # kod o'zgarmaydi


def test_teacher_cannot_touch_other_teachers_student(organizer, region, teacher):
    other = make_teacher(organizer, region, telegram_id=2002)
    student = svc.create_student(other, "Aliyev Ali", 7)
    with pytest.raises(ServiceError, match="topilmadi"):
        svc.update_student(teacher, student.id, age=8)
    with pytest.raises(ServiceError, match="topilmadi"):
        svc.delete_student(teacher, student.id)


def test_delete_student(teacher):
    student = svc.create_student(teacher, "Aliyev Ali", 7)
    svc.delete_student(teacher, student.id)
    assert not Student.objects.exists()
    assert not StageParticipant.objects.exists()


def test_teacher_stats(teacher):
    for name, age in [("A Bir", 4), ("B Ikki", 5), ("C Uch", 7), ("D To'rt", 12)]:
        svc.create_student(teacher, name, age)
    stats = svc.teacher_stats(teacher)
    assert stats.total == 4
    assert dict(stats.by_category) == {"5-6 yosh": 2, "7-8 yosh": 1, "9-10 yosh": 0, "11+ yosh": 1}
    assert stats.exceptions == 1


# ---------- Excel ----------

def _xlsx(rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_import_template_roundtrip(teacher):
    report = excel.import_students(teacher, excel.build_import_template())
    assert len(report.created) == 2
    assert report.errors == []


def test_import_reports_row_errors(teacher):
    data = _xlsx([
        ["F.I.Sh.", "Yosh"],
        ["Aliyev Ali", 7],
        ["Valiyev Vali", "yetti"],
        [None, None],  # bo'sh qator o'tkazib yuboriladi
        ["Kichik Bola", 3],
        ["Aliyev Ali", 7],  # fayl ichidagi dublikat
        ["", 8],
        ["Katta Bola", "12"],
    ])
    report = excel.import_students(teacher, data)
    assert [s.full_name for s in report.created] == ["Aliyev Ali", "Katta Bola"]
    assert [row for row, _ in report.errors] == [3, 5, 6, 7]


def test_import_without_header(teacher):
    report = excel.import_students(teacher, _xlsx([["Aliyev Ali", 7], ["Valiyev Vali", 8]]))
    assert len(report.created) == 2


def test_import_bad_file(teacher):
    with pytest.raises(ServiceError, match="o'qib bo'lmadi"):
        excel.import_students(teacher, b"not an excel file")


def test_export_students(teacher):
    svc.create_student(teacher, "Aliyev Ali", 7)
    data = excel.export_students(svc.teacher_students(teacher))
    assert data[:2] == b"PK"  # xlsx = zip


# ---------- Ota-ona ----------

def test_parent_lookup_links_child(teacher, parent):
    student = svc.create_student(teacher, "Aliyev Ali", 7)
    found = svc.find_student_by_code(parent, student.code.lower())
    assert found == student
    assert ParentLink.objects.filter(parent=parent, student=student).exists()
    assert list(svc.parent_children(parent)) == [student]
    # Qayta qidirish dublikat bog'lanish yaratmaydi
    svc.find_student_by_code(parent, student.code)
    assert ParentLink.objects.count() == 1


def test_parent_lookup_throttled(teacher, parent, settings):
    settings.CODE_LOOKUP_MAX_FAILS = 3
    student = svc.create_student(teacher, "Aliyev Ali", 7)
    for _ in range(3):
        with pytest.raises(ServiceError, match="topilmadi"):
            svc.find_student_by_code(parent, "AP-22222")
    with pytest.raises(ServiceError, match="ko'p noto'g'ri"):
        svc.find_student_by_code(parent, student.code)  # to'g'ri kod ham bloklanadi


def test_parent_cannot_see_unlinked_child(teacher, parent):
    student = svc.create_student(teacher, "Aliyev Ali", 7)
    with pytest.raises(ServiceError):
        svc.get_parent_child(parent, student.id)


# ---------- Ustoz arizasi ----------

def test_teacher_application_and_review(organizer, region):
    user = TelegramUser.objects.create(organizer=organizer, telegram_id=7007)
    admin = TelegramUser.objects.create(organizer=organizer, telegram_id=9009, is_admin=True)

    teacher = accounts.submit_teacher_application(
        user, full_name="Karimov Anvar", phone="90 123 45 67", region_id=region.id, center_name="Abacus",
    )
    assert teacher.status == Teacher.Status.PENDING
    assert teacher.phone == "+998901234567"

    with pytest.raises(ServiceError, match="ko'rib chiqilmoqda"):
        accounts.submit_teacher_application(
            user, full_name="Karimov Anvar", phone="901234567", region_id=region.id, center_name="Abacus",
        )

    with pytest.raises(ServiceError, match="adminlar"):
        accounts.review_teacher(user, teacher.id, True)

    teacher, changed = accounts.review_teacher(admin, teacher.id, True)
    assert changed and teacher.status == Teacher.Status.APPROVED and teacher.reviewed_by == admin

    _, changed_again = accounts.review_teacher(admin, teacher.id, False)
    assert not changed_again  # ikkinchi admin bosganda holat o'zgarmaydi


def test_rejected_teacher_can_reapply(organizer, region):
    user = TelegramUser.objects.create(organizer=organizer, telegram_id=7007)
    admin = TelegramUser.objects.create(organizer=organizer, telegram_id=9009, is_admin=True)
    teacher = accounts.submit_teacher_application(
        user, full_name="Karimov Anvar", phone="901234567", region_id=region.id, center_name="Abacus",
    )
    accounts.review_teacher(admin, teacher.id, False)
    again = accounts.submit_teacher_application(
        user, full_name="Karimov Anvar", phone="901234567", region_id=region.id, center_name="Abacus 2",
    )
    assert again.id == teacher.id and again.status == Teacher.Status.PENDING


def test_bootstrap_admin(organizer, settings):
    settings.BOT_ADMIN_IDS = [4242]
    user = accounts.sync_tg_user(organizer, 4242, "Boss", "boss")
    assert user.is_admin
