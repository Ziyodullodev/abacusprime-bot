from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.accounts.models import TelegramUser, Teacher
from apps.core.models import Organizer, Region, TimeStampedModel


class AgeCategory(models.Model):
    """Yosh toifasi. exception_min_age — istisno tariqasida qabul qilinadigan eng kichik yosh
    (masalan 5-6 toifasiga salohiyati yetgan 4 yoshlilar)."""

    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="age_categories")
    name = models.CharField("nomi", max_length=50)
    min_age = models.PositiveSmallIntegerField("min yosh")
    max_age = models.PositiveSmallIntegerField("max yosh")
    exception_min_age = models.PositiveSmallIntegerField("istisno min yosh", null=True, blank=True)
    order = models.PositiveSmallIntegerField("tartib", default=0)

    class Meta:
        verbose_name = "yosh toifasi"
        verbose_name_plural = "yosh toifalari"
        ordering = ["order", "min_age"]

    def __str__(self):
        return self.name


class Competition(TimeStampedModel):
    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="competitions")
    name = models.CharField("nomi", max_length=200)
    year = models.PositiveSmallIntegerField("yil")
    regions = models.ManyToManyField(Region, verbose_name="qatnashuvchi hududlar", blank=True)
    is_active = models.BooleanField(
        "faol", default=True,
        help_text="Botda faqat bitta faol musobaqa ishlaydi (tashkilotchi bo'yicha).",
    )

    class Meta:
        verbose_name = "musobaqa"
        verbose_name_plural = "musobaqalar"
        ordering = ["-year", "-created_at"]

    def __str__(self):
        return f"{self.name} ({self.year})"


class Stage(TimeStampedModel):
    class Number(models.IntegerChoices):
        FIRST = 1, "1-bosqich (hudud)"
        SECOND = 2, "2-bosqich (hudud)"
        FINAL = 3, "3-bosqich (Respublika finali)"

    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name="stages")
    number = models.PositiveSmallIntegerField("bosqich", choices=Number.choices)
    date = models.DateField("o'tkaziladigan sana", null=True, blank=True)
    list_deadline = models.DateTimeField(
        "ro'yxat muddati", null=True, blank=True,
        help_text="Shu vaqtdan keyin ustozlar ro'yxatni o'zgartira olmaydi.",
    )
    is_locked = models.BooleanField("ro'yxat qulflangan", default=False)
    pass_percent = models.PositiveSmallIntegerField(
        "keyingi bosqichga o'tish %", default=20,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    fee = models.PositiveIntegerField("ishtirok badali (so'm)", default=0)
    results_published = models.BooleanField("natijalar e'lon qilingan", default=False)

    class Meta:
        verbose_name = "bosqich"
        verbose_name_plural = "bosqichlar"
        ordering = ["competition", "number"]
        constraints = [
            models.UniqueConstraint(fields=["competition", "number"], name="uniq_stage_number"),
        ]

    def __str__(self):
        return f"{self.competition.name} — {self.get_number_display()}"

    def is_list_editable(self, now=None) -> bool:
        if self.is_locked:
            return False
        if self.list_deadline is None:
            return True
        return (now or timezone.now()) < self.list_deadline


class Student(TimeStampedModel):
    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name="students")
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name="students")
    teacher = models.ForeignKey(Teacher, on_delete=models.PROTECT, related_name="students", verbose_name="ustoz")
    region = models.ForeignKey(Region, on_delete=models.PROTECT, verbose_name="hudud")
    age_category = models.ForeignKey(AgeCategory, on_delete=models.PROTECT, verbose_name="yosh toifasi")
    code = models.CharField("kod", max_length=16, unique=True)
    full_name = models.CharField("F.I.Sh.", max_length=200)
    age = models.PositiveSmallIntegerField("yosh")
    is_age_exception = models.BooleanField(
        "yosh istisnosi", default=False,
        help_text="Yoshi toifa chegarasidan kichik, istisno tariqasida qabul qilingan.",
    )

    class Meta:
        verbose_name = "o'quvchi"
        verbose_name_plural = "o'quvchilar"
        ordering = ["full_name"]
        indexes = [models.Index(fields=["competition", "region", "age_category"])]

    def __str__(self):
        return f"{self.full_name} [{self.code}]"


class StageParticipant(TimeStampedModel):
    class Status(models.TextChoices):
        REGISTERED = "registered", "Ro'yxatda"
        PASSED = "passed", "Keyingi bosqichga o'tdi"
        ELIMINATED = "eliminated", "O'tmadi"

    stage = models.ForeignKey(Stage, on_delete=models.CASCADE, related_name="participants")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="participations")
    is_paid = models.BooleanField("to'langan", default=False)
    paid_marked_by = models.ForeignKey(
        TelegramUser, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name="to'lovni belgilagan",
    )
    status = models.CharField("holati", max_length=16, choices=Status.choices, default=Status.REGISTERED)

    class Meta:
        verbose_name = "bosqich ishtirokchisi"
        verbose_name_plural = "bosqich ishtirokchilari"
        constraints = [
            models.UniqueConstraint(fields=["stage", "student"], name="uniq_stage_participant"),
        ]

    def __str__(self):
        return f"{self.student} — {self.stage.number}-bosqich"


class Result(TimeStampedModel):
    """Ball = to'g'ri yechilgan misollar soni. Reyting: ball ↓, keyin vaqt ↑."""

    participant = models.OneToOneField(StageParticipant, on_delete=models.CASCADE, related_name="result")
    score = models.PositiveIntegerField("ball")
    time_seconds = models.PositiveIntegerField("vaqt (soniya)")
    rank_in_category = models.PositiveIntegerField("toifadagi o'rin", null=True, blank=True)
    entered_by = models.ForeignKey(
        TelegramUser, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )

    class Meta:
        verbose_name = "natija"
        verbose_name_plural = "natijalar"

    def __str__(self):
        return f"{self.participant}: {self.score} ball, {self.time_seconds} s"


class ParentLink(TimeStampedModel):
    parent = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name="children_links")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="parent_links")

    class Meta:
        verbose_name = "ota-ona bog'lanishi"
        verbose_name_plural = "ota-ona bog'lanishlari"
        constraints = [
            models.UniqueConstraint(fields=["parent", "student"], name="uniq_parent_student"),
        ]
