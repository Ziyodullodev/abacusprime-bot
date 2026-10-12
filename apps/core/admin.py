from django.contrib import admin

from apps.core.models import AdminContact, Organizer, Region, RequiredChannel


@admin.register(Organizer)
class OrganizerAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "code_prefix", "is_active", "created_at")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ("name", "order")
    list_editable = ("order",)


@admin.register(AdminContact)
class AdminContactAdmin(admin.ModelAdmin):
    list_display = ("telegram_username", "phone", "description", "is_active", "order", "organizer")
    list_editable = ("is_active", "order")
    list_filter = ("organizer", "is_active")


@admin.register(RequiredChannel)
class RequiredChannelAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "chat_id", "url", "is_active", "order", "organizer")
    list_editable = ("is_active", "order")
    list_filter = ("organizer", "kind", "is_active")
