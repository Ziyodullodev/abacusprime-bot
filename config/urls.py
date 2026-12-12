from django.contrib import admin
from django.urls import include, path

from apps.games.views import miniapp
from apps.core.views import healthz, telegram_webhook
from django.conf import settings as _s

admin.site.site_header = "AbacusPrime boshqaruv paneli"
admin.site.site_title = "AbacusPrime"
admin.site.index_title = "Boshqaruv"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.games.urls")),
    path("app/", miniapp, name="miniapp"),
    path("healthz/", healthz, name="healthz"),
    path(_s.WEBHOOK_PATH, telegram_webhook, name="telegram_webhook"),
]
