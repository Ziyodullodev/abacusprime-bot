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


class AdminContact(models.Model):
    """«Admin bilan bog'lanish» tugmasida ko'rsatiladigan aloqa ma'lumotlari (admin paneldan kiritiladi)."""

    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="contacts")
    phone = models.CharField("telefon raqam", max_length=32, blank=True)
    telegram_username = models.CharField(
        "Telegram username", max_length=64, blank=True, help_text="Masalan: @abacus_admin",
    )
    description = models.TextField("qo'shimcha ma'lumot", blank=True, help_text="Masalan: ish vaqti 9:00–18:00")
    is_active = models.BooleanField("ko'rsatilsin", default=True)
    order = models.PositiveSmallIntegerField("tartib", default=0)

    class Meta:
        verbose_name = "admin aloqa ma'lumoti"
        verbose_name_plural = "admin aloqa ma'lumotlari"
        ordering = ["order", "id"]

    def __str__(self):
        return self.telegram_username or self.phone or f"Aloqa #{self.pk}"

    def save(self, *args, **kwargs):
        username = self.telegram_username.strip()
        for prefix in ("https://t.me/", "http://t.me/", "t.me/", "@"):
            if username.lower().startswith(prefix):
                username = username[len(prefix):]
        self.telegram_username = username
        super().save(*args, **kwargs)
