import io
from dataclasses import dataclass, field

from django.conf import settings
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from apps.accounts.models import Teacher
from apps.competitions.models import Student
from apps.competitions.services.errors import ServiceError
from apps.competitions.services.students import (
    create_student,
    ensure_list_editable,
    get_active_competition,
    get_registration_stage,
)

TEMPLATE_HEADERS = ["F.I.Sh.", "Yosh"]
_NAME_HEADERS = {"f.i.sh.", "f.i.sh", "fish", "fio", "ism", "ism familiya", "familiya ism", "o'quvchi"}
_AGE_HEADERS = {"yosh", "yoshi", "age"}
_HEADER_FONT = Font(bold=True, color="FFFFFF")
_HEADER_FILL = PatternFill("solid", fgColor="1F4E78")


def _style_header(ws, widths: list[int]) -> None:
    for idx, width in enumerate(widths, start=1):
        cell = ws.cell(row=1, column=idx)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        ws.column_dimensions[cell.column_letter].width = width
    ws.freeze_panes = "A2"


def _to_bytes(wb: Workbook) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_import_template() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "O'quvchilar"
    ws.append(TEMPLATE_HEADERS)
    ws.append(["Aliyev Ali Valiyevich", 7])
    ws.append(["Karimova Madina", 10])
    _style_header(ws, [40, 10])
    return _to_bytes(wb)


@dataclass
class ImportReport:
    created: list[Student] = field(default_factory=list)
    errors: list[tuple[int, str]] = field(default_factory=list)  # (qator raqami, xabar)


def _detect_columns(header_row) -> tuple[int, int, bool]:
    """(name_col, age_col, has_header). Sarlavha topilmasa A=ism, B=yosh deb olinadi."""
    normalized = [str(v).strip().casefold() if v is not None else "" for v in header_row]
    name_col = next((i for i, v in enumerate(normalized) if v in _NAME_HEADERS), None)
    age_col = next((i for i, v in enumerate(normalized) if v in _AGE_HEADERS), None)
    if name_col is not None and age_col is not None:
        return name_col, age_col, True
    return 0, 1, False


def _read_rows(file_bytes: bytes):
    try:
        wb = load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001 - buzuq yoki .xlsx bo'lmagan fayl
        raise ServiceError("Faylni o'qib bo'lmadi. Iltimos, .xlsx formatdagi shablondan foydalaning.") from exc
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    return rows


def import_students(teacher: Teacher, file_bytes: bytes) -> ImportReport:
    competition = get_active_competition(teacher.organizer)
    ensure_list_editable(get_registration_stage(competition))

    rows = _read_rows(file_bytes)
    if not rows:
        raise ServiceError("Fayl bo'sh.")
    name_col, age_col, has_header = _detect_columns(rows[0])
    start = 1 if has_header else 0
    data_rows = [(i + 1, row) for i, row in enumerate(rows) if i >= start]
    data_rows = [(n, r) for n, r in data_rows if any(v not in (None, "") for v in r)]

    if not data_rows:
        raise ServiceError("Faylda o'quvchilar topilmadi.")
    if len(data_rows) > settings.EXCEL_IMPORT_MAX_ROWS:
        raise ServiceError(f"Bir martada ko'pi bilan {settings.EXCEL_IMPORT_MAX_ROWS} ta qator yuklash mumkin.")

    report = ImportReport()
    for row_no, row in data_rows:
        name = row[name_col] if len(row) > name_col else None
        age = row[age_col] if len(row) > age_col else None
        try:
            report.created.append(create_student(teacher, name, age))
        except ServiceError as exc:
            report.errors.append((row_no, exc.message))
    return report


def export_students(students) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "O'quvchilar"
    ws.append(["№", "Kod", "F.I.Sh.", "Yosh", "Toifa", "Istisno", "Hudud", "Ustoz", "O'quv markazi"])
    for idx, s in enumerate(students, start=1):
        ws.append([
            idx,
            s.code,
            s.full_name,
            s.age,
            s.age_category.name,
            "ha" if s.is_age_exception else "",
            s.region.name,
            s.teacher.full_name,
            s.teacher.center_name,
        ])
    _style_header(ws, [6, 12, 36, 7, 12, 9, 22, 28, 28])
    return _to_bytes(wb)


def export_teachers(teachers) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "O'qituvchilar"
    ws.append(["№", "F.I.Sh.", "Telefon", "Telegram", "Hudud", "O'quv markazi", "Holati", "O'quvchilar", "Ro'yxatdan o'tgan"])
    for idx, t in enumerate(teachers, start=1):
        ws.append([
            idx,
            t.full_name,
            t.phone,
            f"@{t.user.username}" if t.user.username else "",
            t.region.name,
            t.center_name,
            t.get_status_display(),
            t.student_count,
            t.created_at.astimezone().strftime("%d.%m.%Y %H:%M"),
        ])
    _style_header(ws, [6, 32, 16, 20, 22, 28, 14, 12, 18])
    return _to_bytes(wb)
