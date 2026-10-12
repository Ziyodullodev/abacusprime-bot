from django.contrib import admin
from django.urls import include, path

from apps.games.views import miniapp

admin.site.site_header = "AbacusPrime boshqaruv paneli"
admin.site.site_title = "AbacusPrime"
admin.site.index_title = "Boshqaruv"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.games.urls")),
    path("app/", miniapp, name="miniapp"),
]
