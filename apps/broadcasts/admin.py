from django.contrib import admin

from apps.broadcasts.models import Broadcast


@admin.register(Broadcast)
class BroadcastAdmin(admin.ModelAdmin):
    list_display = ("id", "audience", "age_category", "preview", "status", "total", "sent", "failed", "blocked",
                    "created_by", "created_at", "finished_at")
    list_filter = ("organizer", "audience", "status")
    readonly_fields = [f.name for f in Broadcast._meta.fields]

    def has_add_permission(self, request):
        return False
