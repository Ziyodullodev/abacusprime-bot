"""Mini App o'yinlari ro'yxati va natijalarni tartiblash qoidalari."""
from dataclasses import dataclass


@dataclass(frozen=True)
class GameSpec:
    slug: str
    title: str
    category: str
    # "time" — kam vaqt yaxshi (xatolar teng bo'lsa); "score" — ko'p ball yaxshi (teng bo'lsa kam vaqt);
    # None — reyting yo'q (mashq).
    ranking: str | None
    variants: tuple[str, ...] = ("default",)
    max_score: int = 1000
    max_time_ms: int = 30 * 60 * 1000


GAMES: dict[str, GameSpec] = {
    g.slug: g
    for g in [
        GameSpec("neurobic", "Neyrobika", "attention", ranking=None),
        GameSpec("reaction", "Reaksiya", "attention", ranking="score", variants=("15s", "30s", "60s"), max_score=600),
        GameSpec("schulte", "Shulte jadvali", "attention", ranking="time", variants=("3x3", "4x4", "5x5")),
        GameSpec("schulte_double", "Shultening ikkitalik jadvali", "attention", ranking="time", variants=("5x5", "7x7")),
        GameSpec("proofreading", "To'g'irlash sinovlari", "attention", ranking="score", variants=("8x8", "10x10"),
                 max_score=100),
    ]
}


def sort_key(spec: GameSpec, score: int, time_ms: int, mistakes: int) -> tuple:
    """Kichik qiymat — yaxshiroq natija."""
    if spec.ranking == "time":
        return (time_ms + mistakes * 1000, mistakes)  # har bir xato +1 soniya jarima
    return (-score, time_ms)
