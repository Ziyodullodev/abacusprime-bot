from django.db import models

from apps.core.models import Organizer, Region, TimeStampedModel


class TelegramUser(TimeStampedModel):
    """Botdan foydalanuvchi. Admin bo'lmasa, /start da rolini tanlaydi: ustoz yoki ota-ona."""

    class Role(models.TextChoices):
        NONE = "", "Tanlanmagan"
        PARENT = "parent", "Ota-ona"
        TEACHER = "teacher", "Ustoz"

    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="tg_users")
    telegram_id = models.BigIntegerField("Telegram ID")
    full_name = models.CharField("ism", max_length=200, blank=True)
    username = models.CharField("username", max_length=64, blank=True)
    phone = models.CharField("telefon", max_length=32, blank=True)
    role = models.CharField("rol", max_length=16, choices=Role.choices, blank=True, default=Role.NONE)
    is_admin = models.BooleanField("bot admini", default=False)
    is_blocked = models.BooleanField("bloklangan", default=False, help_text="Admin tomonidan bloklangan.")
    bot_blocked = models.BooleanField(
        "botni bloklagan", default=False, help_text="Foydalanuvchi botni to'xtatgan (xabar yetkazib bo'lmaydi).",
    )

    class Meta:
        verbose_name = "Telegram foydalanuvchi"
        verbose_name_plural = "Telegram foydalanuvchilar"
        constraints = [
            models.UniqueConstraint(fields=["organizer", "telegram_id"], name="uniq_tguser_per_organizer"),
        ]

    def __str__(self):
        return self.full_name or f"#{self.telegram_id}"


class Teacher(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Kutilmoqda"
        APPROVED = "approved", "Tasdiqlangan"
        REJECTED = "rejected", "Rad etilgan"

    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="teachers")
    user = models.OneToOneField(TelegramUser, on_delete=models.CASCADE, related_name="teacher")
    full_name = models.CharField("F.I.Sh.", max_length=200)
    phone = models.CharField("telefon", max_length=32)
    region = models.ForeignKey(Region, on_delete=models.PROTECT, verbose_name="hudud")
    center_name = models.CharField("o'quv markazi", max_length=200)
    status = models.CharField("holati", max_length=16, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        TelegramUser, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reviewed_teachers", verbose_name="ko'rib chiqqan",
    )
    reviewed_at = models.DateTimeField("ko'rib chiqilgan vaqt", null=True, blank=True)

    class Meta:
        verbose_name = "ustoz"
        verbose_name_plural = "ustozlar"
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.center_name})"

    @property
    def is_approved(self) -> bool:
        return self.status == self.Status.APPROVED
