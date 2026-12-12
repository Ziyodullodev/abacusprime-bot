import json
import logging

from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

logger = logging.getLogger(__name__)


@require_GET
def healthz(request):
    return JsonResponse({"status": "ok"})


@csrf_exempt
@require_POST
def telegram_webhook(request):
    # Telegram har so'rovda maxfiy tokenni sarlavhada yuboradi — tekshiramiz.
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if secret != settings.WEBHOOK_SECRET:
        return HttpResponseForbidden("forbidden")
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return HttpResponse("bad request", status=400)
    try:
        from bot.webhook import process_update
        process_update(data)
    except Exception:  # noqa: BLE001 - bitta update xatosi webhookni yiqitmasin
        logger.exception("Webhook update ishlovida xato")
    return HttpResponse("ok")
