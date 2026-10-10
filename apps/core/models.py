from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField("yaratilgan", auto_now_add=True)
    updated_at = models.DateTimeField("yangilangan", auto_now=True)

    class Meta:
        abstract = True


class Organizer(TimeStampedModel):
    """Musobaqa tashkilotchisi. Barcha ma'lumotlar shunga bog'lanadi (multi-tenant)."""

    name = models.CharField("nomi", max_length=200)
    slug = models.SlugField("slug", unique=True)
    code_prefix = models.CharField(
        "kod prefiksi", max_length=5, default="AP",
        help_text="O'quvchi kodlari boshidagi harflar, masalan AP → AP-7K3M9",
    )
    channel_id = models.BigIntegerField("Telegram kanal ID", null=True, blank=True)
    channel_url = models.URLField("Telegram kanal havolasi", blank=True)
    group_id = models.BigIntegerField("Telegram guruh ID", null=True, blank=True)
    instagram_url = models.URLField("Instagram havolasi", blank=True)
    is_active = models.BooleanField("faol", default=True)

    class Meta:
        verbose_name = "tashkilotchi"
        verbose_name_plural = "tashkilotchilar"

    def __str__(self):
        return self.name


class Region(models.Model):
    name = models.CharField("nomi", max_length=100, unique=True)
    order = models.PositiveSmallIntegerField("tartib", default=0)

    class Meta:
        verbose_name = "hudud"
        verbose_name_plural = "hududlar"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name
