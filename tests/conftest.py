import pytest
from django.core.cache import cache
from django.core.management import call_command

from apps.accounts.models import TelegramUser, Teacher
from apps.core.models import Organizer, Region


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def organizer(db) -> Organizer:
    call_command("seed", stdout=open("/dev/null", "w"))
    return Organizer.objects.get(slug="abacusprime")


@pytest.fixture
def region(organizer) -> Region:
    return Region.objects.get(name="Samarqand viloyati")


def make_teacher(organizer, region, telegram_id=1001, status=Teacher.Status.APPROVED) -> Teacher:
    user = TelegramUser.objects.create(organizer=organizer, telegram_id=telegram_id, full_name="Ustoz")
    return Teacher.objects.create(
        organizer=organizer, user=user, full_name="Karimov Anvar", phone="+998901234567",
        region=region, center_name="Abacus Center", status=status,
    )


@pytest.fixture
def teacher(organizer, region) -> Teacher:
    return make_teacher(organizer, region)


@pytest.fixture
def parent(organizer) -> TelegramUser:
    return TelegramUser.objects.create(organizer=organizer, telegram_id=5005, full_name="Ota-ona")


@pytest.fixture
def harness(organizer, settings):
    from tests.botkit import ADMIN_ID, Harness

    settings.BOT_ADMIN_IDS = [ADMIN_ID]
    h = Harness()
    yield h
    h.close()
