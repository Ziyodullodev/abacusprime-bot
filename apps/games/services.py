from apps.accounts.models import TelegramUser
from apps.competitions.models import ParentLink, Result, StageParticipant, Student
from apps.competitions.services.errors import ServiceError
from apps.competitions.services.students import get_active_competition
from apps.core.models import Organizer
from apps.games.models import GameResult
from apps.games.registry import GAMES, GameSpec, sort_key

LEADERBOARD_LIMIT = 50


def _get_spec(game: str) -> GameSpec:
    spec = GAMES.get(game)
    if spec is None:
        raise ServiceError("Noma'lum o'yin.")
    return spec


def resolve_player(user: TelegramUser, student_id: int | None) -> Student | None:
    """O'yinchi: tanlangan farzand (ota-onaga bog'langan bo'lishi shart) yoki None (akkauntning o'zi)."""
    if student_id is None:
        return None
    student = Student.objects.filter(
        id=student_id, organizer=user.organizer, parent_links__parent=user,
    ).select_related("age_category").first()
    if student is None:
        raise ServiceError("Farzand topilmadi.")
    return student


def submit_result(
    user: TelegramUser, *, game: str, variant: str, score: int, time_ms: int, mistakes: int,
    student_id: int | None = None, extra: dict | None = None,
) -> dict:
    spec = _get_spec(game)
    if variant not in spec.variants:
        variant = spec.variants[0]
    score = max(0, min(int(score), spec.max_score))
    time_ms = max(0, min(int(time_ms), spec.max_time_ms))
    mistakes = max(0, min(int(mistakes), 100_000))
    student = resolve_player(user, student_id)

    result = GameResult.objects.create(
        organizer=user.organizer, user=user, student=student, game=game, variant=variant,
        score=score, time_ms=time_ms, mistakes=mistakes, extra=extra or {},
    )
    best = personal_best(user, game, variant, student)
    is_record = best is not None and result.id == best.id
    payload = {"id": result.id, "is_record": is_record}
    if spec.ranking:
        payload["rank"] = rank_of(result, spec)
    return payload


def _owner_filter(user: TelegramUser, student: Student | None) -> dict:
    return {"student": student} if student else {"user": user, "student__isnull": True}


def personal_results(user: TelegramUser, game: str, variant: str, student: Student | None):
    _get_spec(game)
    return GameResult.objects.filter(
        organizer=user.organizer, game=game, variant=variant, **_owner_filter(user, student),
    )


def personal_best(user: TelegramUser, game: str, variant: str, student: Student | None) -> GameResult | None:
    spec = _get_spec(game)
    results = list(personal_results(user, game, variant, student))
    if not results:
        return None
    return min(results, key=lambda r: sort_key(spec, r.score, r.time_ms, r.mistakes))


def _best_per_player(organizer: Organizer, spec: GameSpec, variant: str):
    """Har bir o'yinchining shu variantdagi eng yaxshi natijasi (natija obyektlari)."""
    qs = GameResult.objects.filter(organizer=organizer, game=spec.slug, variant=variant)
    best: dict[tuple, GameResult] = {}
    for r in qs.select_related("student", "user"):
        key = ("s", r.student_id) if r.student_id else ("u", r.user_id)
        current = best.get(key)
        if current is None or sort_key(spec, r.score, r.time_ms, r.mistakes) < sort_key(
            spec, current.score, current.time_ms, current.mistakes
        ):
            best[key] = r
    return sorted(best.values(), key=lambda r: sort_key(spec, r.score, r.time_ms, r.mistakes))


def leaderboard(organizer: Organizer, game: str, variant: str, *, limit: int = LEADERBOARD_LIMIT) -> list[dict]:
    spec = _get_spec(game)
    rows = _best_per_player(organizer, spec, variant)[:limit]
    out = []
    for i, r in enumerate(rows, start=1):
        name = r.student.full_name if r.student else (r.user.full_name or "Foydalanuvchi")
        out.append({
            "rank": i, "name": name, "score": r.score, "time_ms": r.time_ms, "mistakes": r.mistakes,
            "is_student": bool(r.student_id),
        })
    return out


def rank_of(result: GameResult, spec: GameSpec) -> int | None:
    rows = _best_per_player(result.organizer, spec, result.variant)
    key = ("s", result.student_id) if result.student_id else ("u", result.user_id)
    for i, r in enumerate(rows, start=1):
        if (("s", r.student_id) if r.student_id else ("u", r.user_id)) == key:
            return i
    return None


# ---------- Profil va musobaqa natijalari ----------

def profile(user: TelegramUser) -> dict:
    children = Student.objects.filter(
        organizer=user.organizer, parent_links__parent=user,
    ).select_related("age_category", "region").order_by("full_name")
    return {
        "name": user.full_name or "Foydalanuvchi",
        "username": user.username,
        "is_admin": user.is_admin,
        "children": [
            {
                "id": s.id, "code": s.code, "name": s.full_name, "age": s.age,
                "category": s.age_category.name, "region": s.region.name,
            }
            for s in children
        ],
    }


def competition_results(user: TelegramUser, student_id: int) -> dict:
    student = resolve_player(user, student_id)
    if student is None:
        raise ServiceError("Farzand tanlanmagan.")
    stages = []
    participations = (
        StageParticipant.objects.filter(student=student)
        .select_related("stage", "result").order_by("stage__number")
    )
    for p in participations:
        result = getattr(p, "result", None)
        published = p.stage.results_published
        stages.append({
            "stage": p.stage.number,
            "status": p.status,
            "published": published,
            "score": result.score if (result and published) else None,
            "time_seconds": result.time_seconds if (result and published) else None,
            "rank": result.rank_in_category if (result and published) else None,
        })
    return {
        "student": {"id": student.id, "name": student.full_name, "code": student.code,
                    "category": student.age_category.name},
        "stages": stages,
    }
