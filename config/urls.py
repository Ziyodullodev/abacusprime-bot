from django.contrib import admin
from django.urls import path

admin.site.site_header = "AbacusPrime boshqaruv paneli"
admin.site.site_title = "AbacusPrime"
admin.site.index_title = "Boshqaruv"

urlpatterns = [
    path("admin/", admin.site.urls),
]
