import json
import logging

from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from apps.competitions.services.errors import ServiceError
from apps.games import services
from apps.games.auth import AuthError, authenticate
from apps.games.registry import GAMES

logger = logging.getLogger(__name__)


def _init_data(request) -> str:
    # Telegram Mini App initData'ni har so'rovda yuboradi (header orqali — URL'ga tushmaydi).
    return request.headers.get("X-Telegram-Init-Data", "")


def _auth(request):
    init = _init_data(request)
    if settings.DEBUG and not init and settings.MINIAPP_DEV_USER_ID:
        from apps.games.auth import dev_authenticate
        return dev_authenticate(settings.MINIAPP_DEV_USER_ID)
    return authenticate(init)


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}


def api(view):
    """initData tekshiruvi, xatolarni JSON qilib qaytarish va organizer/user'ni uzatish."""
    def wrapper(request, *args, **kwargs):
        try:
            organizer, user = _auth(request)
        except AuthError as exc:
            return JsonResponse({"error": str(exc)}, status=401)
        try:
            data = view(request, organizer, user, *args, **kwargs)
        except ServiceError as exc:
            return JsonResponse({"error": exc.message}, status=400)
        except Exception:  # noqa: BLE001
            logger.exception("Mini App API xatosi: %s", view.__name__)
            return JsonResponse({"error": "Server xatosi"}, status=500)
        return JsonResponse(data, status=200)
    wrapper.__name__ = view.__name__
    return wrapper


@require_GET
def games_catalog(request):
    """Autentifikatsiyasiz: o'yinlar ro'yxati (statik)."""
    return JsonResponse({
        "games": [
            {"slug": g.slug, "title": g.title, "category": g.category,
             "variants": list(g.variants), "ranking": g.ranking}
            for g in GAMES.values()
        ]
    })


@require_GET
@api
def me(request, organizer, user):
    return services.profile(user)


@require_POST
@csrf_exempt
@api
def submit(request, organizer, user):
    data = _body(request)
    return services.submit_result(
        user,
        game=data.get("game", ""),
        variant=str(data.get("variant", "default")),
        score=data.get("score", 0),
        time_ms=data.get("time_ms", 0),
        mistakes=data.get("mistakes", 0),
        student_id=data.get("student_id"),
        extra=data.get("extra") if isinstance(data.get("extra"), dict) else None,
    )


@require_GET
@api
def records(request, organizer, user):
    game = request.GET.get("game", "")
    variant = request.GET.get("variant", "default")
    student = services.resolve_player(user, _int(request.GET.get("student_id")))
    best = services.personal_best(user, game, variant, student)
    recent = services.personal_results(user, game, variant, student).order_by("-created_at")[:10]
    return {
        "best": _result_dict(best) if best else None,
        "recent": [_result_dict(r) for r in recent],
    }


@require_GET
@api
def leaderboard(request, organizer, user):
    game = request.GET.get("game", "")
    variant = request.GET.get("variant", "default")
    return {"rows": services.leaderboard(organizer, game, variant)}


@require_GET
@api
def competition(request, organizer, user):
    return services.competition_results(user, _int(request.GET.get("student_id")))


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _result_dict(r) -> dict:
    return {"score": r.score, "time_ms": r.time_ms, "mistakes": r.mistakes,
            "created_at": r.created_at.isoformat()}


def miniapp(request):
    """Mini App SPA'ning index.html'ini beradi (barcha yo'llar shu yerga tushadi — HashRouter)."""
    index = Path(settings.BASE_DIR) / "miniapp" / "dist" / "index.html"
    if not index.exists():
        raise Http404("Mini App hali build qilinmagan (miniapp/ ichida `npm run build`).")
    return FileResponse(open(index, "rb"), content_type="text/html")
