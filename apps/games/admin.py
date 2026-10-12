from django.contrib import admin

from apps.games.models import GameResult


@admin.register(GameResult)
class GameResultAdmin(admin.ModelAdmin):
    list_display = ("game", "variant", "student", "user", "score", "time_ms", "mistakes", "created_at")
    list_filter = ("organizer", "game", "variant")
    search_fields = ("student__full_name", "student__code", "user__full_name")
    list_select_related = ("student", "user")
