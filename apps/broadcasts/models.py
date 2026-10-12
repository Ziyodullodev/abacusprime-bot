from django.db import models

from apps.accounts.models import TelegramUser
from apps.competitions.models import AgeCategory
from apps.core.models import Organizer


class Broadcast(models.Model):
    class Audience(models.TextChoices):
        ALL = "all", "Barchaga"
        TEACHERS = "teachers", "O'qituvchilarga"
        PARENTS = "parents", "O'quvchilarga (ota-onalarga)"

    class Status(models.TextChoices):
        RUNNING = "running", "Yuborilmoqda"
        DONE = "done", "Tugadi"
        CANCELLED = "cancelled", "To'xtatildi"
        INTERRUPTED = "interrupted", "Uzildi (bot qayta ishga tushdi)"

    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="broadcasts")
    created_by = models.ForeignKey(TelegramUser, on_delete=models.SET_NULL, null=True, related_name="+")
    audience = models.CharField("kimga", max_length=16, choices=Audience.choices)
    age_category = models.ForeignKey(
        AgeCategory, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="yosh toifasi",
    )
    source_chat_id = models.BigIntegerField()
    source_message_id = models.BigIntegerField()
    preview = models.CharField("xabar boshi", max_length=200, blank=True)
    status = models.CharField("holati", max_length=16, choices=Status.choices, default=Status.RUNNING)
    total = models.PositiveIntegerField("jami", default=0)
    sent = models.PositiveIntegerField("yuborildi", default=0)
    failed = models.PositiveIntegerField("xato", default=0)
    blocked = models.PositiveIntegerField("botni bloklagan", default=0)
    created_at = models.DateTimeField("boshlangan", auto_now_add=True)
    finished_at = models.DateTimeField("tugagan", null=True, blank=True)

    class Meta:
        verbose_name = "xabar yuborish"
        verbose_name_plural = "xabar yuborishlar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.pk} {self.get_audience_display()} — {self.sent}/{self.total}"

    @property
    def audience_label(self) -> str:
        label = self.get_audience_display()
        if self.age_category_id:
            label += f" ({self.age_category.name})"
        return label
