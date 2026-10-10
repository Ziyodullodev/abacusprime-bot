from django.contrib import admin

from apps.core.models import Organizer, Region


@admin.register(Organizer)
class OrganizerAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "code_prefix", "is_active", "created_at")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ("name", "order")
    list_editable = ("order",)
