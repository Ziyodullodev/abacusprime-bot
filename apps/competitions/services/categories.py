from collections.abc import Iterable

from apps.competitions.models import AgeCategory
from apps.competitions.services.errors import ServiceError

# Standart toifalar (TZ 1-band): 4 yoshlilar istisno sifatida 5-6 ga, 11+ toifasi 15 yoshgacha.
DEFAULT_CATEGORIES = [
    {"name": "5-6 yosh", "min_age": 5, "max_age": 6, "exception_min_age": 4, "order": 1},
    {"name": "7-8 yosh", "min_age": 7, "max_age": 8, "exception_min_age": None, "order": 2},
    {"name": "9-10 yosh", "min_age": 9, "max_age": 10, "exception_min_age": None, "order": 3},
    {"name": "11+ yosh", "min_age": 11, "max_age": 15, "exception_min_age": None, "order": 4},
]


def resolve_category(categories: Iterable[AgeCategory], age: int) -> tuple[AgeCategory, bool]:
    """Yoshga mos toifani qaytaradi: (toifa, istisno_mi)."""
    categories = list(categories)
    for category in categories:
        if category.min_age <= age <= category.max_age:
            return category, False
    for category in categories:
        if category.exception_min_age is not None and category.exception_min_age <= age < category.min_age:
            return category, True

    if not categories:
        raise ServiceError("Yosh toifalari sozlanmagan. Administratorga murojaat qiling.")
    lowest = min(c.exception_min_age if c.exception_min_age is not None else c.min_age for c in categories)
    highest = max(c.max_age for c in categories)
    raise ServiceError(f"Yosh {lowest} dan {highest} gacha bo'lishi kerak (kiritildi: {age}).")


def parse_age(raw) -> int:
    """'7', '7 yosh', 7.0 kabi qiymatlardan butun yoshni ajratadi."""
    if isinstance(raw, bool):
        raise ServiceError("Yosh noto'g'ri.")
    if isinstance(raw, (int, float)):
        if float(raw) != int(raw):
            raise ServiceError("Yosh butun son bo'lishi kerak.")
        return int(raw)
    text = str(raw or "").strip().lower().replace("yosh", "").strip()
    if not text.isdigit():
        raise ServiceError("Yoshni raqam bilan kiriting, masalan: 7")
    return int(text)
