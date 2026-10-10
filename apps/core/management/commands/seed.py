from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.competitions.models import AgeCategory, Competition, Stage
from apps.competitions.services.categories import DEFAULT_CATEGORIES
from apps.core.models import Organizer, Region

REGIONS = [
    "Toshkent shahri",
    "Andijon viloyati",
    "Buxoro viloyati",
    "Farg'ona viloyati",
    "Jizzax viloyati",
    "Xorazm viloyati",
    "Namangan viloyati",
    "Navoiy viloyati",
    "Qashqadaryo viloyati",
    "Samarqand viloyati",
    "Sirdaryo viloyati",
    "Surxondaryo viloyati",
    "Toshkent viloyati",
    "Qoraqalpog'iston Respublikasi",
]
# TZ: Toshkent viloyati va Qoraqalpog'iston bu musobaqada qatnashmaydi.
EXCLUDED_REGIONS = {"Toshkent viloyati", "Qoraqalpog'iston Respublikasi"}

STAGES = [
    {"number": Stage.Number.FIRST, "fee": 0, "pass_percent": 20},
    {"number": Stage.Number.SECOND, "fee": 300_000, "pass_percent": 10},
    {"number": Stage.Number.FINAL, "fee": 300_000, "pass_percent": 100},
]


class Command(BaseCommand):
    help = "Boshlang'ich ma'lumotlar: tashkilotchi, hududlar, yosh toifalari, faol musobaqa va bosqichlar."

    def add_arguments(self, parser):
        parser.add_argument("--slug", default=settings.BOT_ORGANIZER_SLUG)
        parser.add_argument("--name", default="AbacusPrime")

    @transaction.atomic
    def handle(self, *args, slug, name, **options):
        organizer, created = Organizer.objects.get_or_create(slug=slug, defaults={"name": name})
        self.stdout.write(f"Tashkilotchi: {organizer} ({'yangi' if created else 'mavjud'})")

        regions = []
        for order, region_name in enumerate(REGIONS, start=1):
            region, _ = Region.objects.get_or_create(name=region_name, defaults={"order": order})
            regions.append(region)
        self.stdout.write(f"Hududlar: {len(regions)}")

        for data in DEFAULT_CATEGORIES:
            AgeCategory.objects.get_or_create(organizer=organizer, name=data["name"], defaults=data)
        self.stdout.write(f"Yosh toifalari: {organizer.age_categories.count()}")

        year = timezone.localdate().year
        competition, created = Competition.objects.get_or_create(
            organizer=organizer, year=year, defaults={"name": f"{organizer.name} chempionati"},
        )
        if created:
            competition.regions.set([r for r in regions if r.name not in EXCLUDED_REGIONS])
        for data in STAGES:
            Stage.objects.get_or_create(competition=competition, number=data["number"], defaults=data)
        self.stdout.write(
            f"Musobaqa: {competition} — {competition.regions.count()} hudud, {competition.stages.count()} bosqich"
        )
        self.stdout.write(self.style.SUCCESS("Tayyor."))
