from django.db import models

from apps.accounts.models import TelegramUser
from apps.competitions.models import Student
from apps.core.models import Organizer
from apps.games.registry import GAMES


class GameResult(models.Model):
    """Mini App'dagi o'yin natijasi. O'yinchi — tanlangan farzand (student) yoki akkauntning o'zi."""

    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="game_results")
    user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name="game_results")
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, null=True, blank=True, related_name="game_results",
    )
    game = models.CharField("o'yin", max_length=32, choices=[(g.slug, g.title) for g in GAMES.values()])
    variant = models.CharField("variant", max_length=16, default="default")
    score = models.PositiveIntegerField("ball", default=0)
    time_ms = models.PositiveIntegerField("vaqt (ms)", default=0)
    mistakes = models.PositiveIntegerField("xatolar", default=0)
    extra = models.JSONField("qo'shimcha", default=dict, blank=True)
    created_at = models.DateTimeField("vaqti", auto_now_add=True)

    class Meta:
        verbose_name = "o'yin natijasi"
        verbose_name_plural = "o'yin natijalari"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organizer", "game", "variant"]),
            models.Index(fields=["student", "game"]),
            models.Index(fields=["user", "game"]),
        ]

    def __str__(self):
        return f"{self.get_game_display()} — {self.score}/{self.time_ms}ms"
