"""Mini App: initData imzosi, natija topshirish, reyting, profil, musobaqa natijalari."""
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest

from apps.accounts.models import TelegramUser
from apps.competitions.models import ParentLink, Result, StageParticipant
from apps.competitions.services import students as cstudents
from apps.games import services
from apps.games.auth import AuthError, verify_init_data
from apps.games.models import GameResult
from apps.games.registry import GAMES
from tests.conftest import make_teacher

BOT_TOKEN = "123:TESTTOKEN"


def build_init_data(user_id: int, token: str = BOT_TOKEN, *, name="Ota Ona", username="ota", auth_date=None) -> str:
    user = json.dumps({"id": user_id, "first_name": name, "username": username}, separators=(",", ":"))
    pairs = {"user": user, "auth_date": str(auth_date or int(time.time())), "query_id": "AAA"}
    check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    pairs["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(pairs)


# ---------- initData imzosi ----------

def test_verify_init_data_ok():
    data = verify_init_data(build_init_data(555), BOT_TOKEN)
    assert data["user"]["id"] == 555


def test_verify_init_data_bad_hash():
    tampered = build_init_data(555).replace("hash=", "hash=0")
    with pytest.raises(AuthError):
        verify_init_data(tampered, BOT_TOKEN)


def test_verify_init_data_wrong_token():
    with pytest.raises(AuthError, match="imzo"):
        verify_init_data(build_init_data(555, token="other"), BOT_TOKEN)


def test_verify_init_data_expired():
    old = build_init_data(555, auth_date=int(time.time()) - 100000)
    with pytest.raises(AuthError, match="eskirgan"):
        verify_init_data(old, BOT_TOKEN)


# ---------- Natija topshirish va reyting ----------

@pytest.fixture
def parent_user(organizer):
    return TelegramUser.objects.create(organizer=organizer, telegram_id=555, full_name="Ota Ona", role="parent")


@pytest.fixture
def child(organizer, region, parent_user):
    teacher = make_teacher(organizer, region, telegram_id=1001)
    student = cstudents.create_student(teacher, "Bola Aliyev", 8)
    ParentLink.objects.create(parent=parent_user, student=student)
    return student


def test_submit_clamps_and_records(organizer, parent_user, child):
    r = services.submit_result(parent_user, game="reaction", variant="15s", score=999999, time_ms=5000,
                               mistakes=0, student_id=child.id)
    assert r["is_record"] and r["rank"] == 1
    saved = GameResult.objects.get(id=r["id"])
    assert saved.score == GAMES["reaction"].max_score  # clamp
    assert saved.student == child


def test_submit_for_account_when_no_child(organizer, parent_user):
    r = services.submit_result(parent_user, game="schulte", variant="3x3", score=0, time_ms=12000, mistakes=0)
    saved = GameResult.objects.get(id=r["id"])
    assert saved.student is None and saved.user == parent_user


def test_submit_rejects_foreign_child(organizer, region):
    outsider = TelegramUser.objects.create(organizer=organizer, telegram_id=777, role="parent")
    teacher = make_teacher(organizer, region, telegram_id=1001)
    other = cstudents.create_student(teacher, "Begona Bola", 8)
    from apps.competitions.services.errors import ServiceError
    with pytest.raises(ServiceError, match="topilmadi"):
        services.submit_result(outsider, game="schulte", variant="3x3", score=0, time_ms=1000,
                               mistakes=0, student_id=other.id)


def test_schulte_ranking_by_time_then_mistakes(organizer, parent_user, child, region):
    # child: 10s, 0 xato. Boshqa bola: 8s lekin 3 xato (jarima +3s = 11s) → child yuqorida
    other_parent = TelegramUser.objects.create(organizer=organizer, telegram_id=888, role="parent")
    teacher = make_teacher(organizer, region, telegram_id=1002)
    other = cstudents.create_student(teacher, "Tez Bola", 8)
    ParentLink.objects.create(parent=other_parent, student=other)

    services.submit_result(parent_user, game="schulte", variant="3x3", score=0, time_ms=10000, mistakes=0,
                           student_id=child.id)
    services.submit_result(other_parent, game="schulte", variant="3x3", score=0, time_ms=8000, mistakes=3,
                           student_id=other.id)
    rows = services.leaderboard(organizer, "schulte", "3x3")
    assert [r["name"] for r in rows] == ["Bola Aliyev", "Tez Bola"]


def test_leaderboard_keeps_only_personal_best(organizer, parent_user, child):
    services.submit_result(parent_user, game="schulte", variant="3x3", score=0, time_ms=20000, mistakes=0,
                           student_id=child.id)
    services.submit_result(parent_user, game="schulte", variant="3x3", score=0, time_ms=9000, mistakes=0,
                           student_id=child.id)
    rows = services.leaderboard(organizer, "schulte", "3x3")
    assert len(rows) == 1 and rows[0]["time_ms"] == 9000


def test_reaction_ranking_by_score(organizer, parent_user, child, region):
    other_parent = TelegramUser.objects.create(organizer=organizer, telegram_id=888, role="parent")
    teacher = make_teacher(organizer, region, telegram_id=1002)
    other = cstudents.create_student(teacher, "Boshqa", 8)
    ParentLink.objects.create(parent=other_parent, student=other)
    services.submit_result(parent_user, game="reaction", variant="15s", score=20, time_ms=15000, mistakes=0,
                           student_id=child.id)
    services.submit_result(other_parent, game="reaction", variant="15s", score=25, time_ms=15000, mistakes=0,
                           student_id=other.id)
    rows = services.leaderboard(organizer, "reaction", "15s")
    assert [r["name"] for r in rows] == ["Boshqa", "Bola Aliyev"]


# ---------- Profil va musobaqa natijalari ----------

def test_profile(organizer, parent_user, child):
    data = services.profile(parent_user)
    assert data["name"] == "Ota Ona"
    assert len(data["children"]) == 1 and data["children"][0]["code"] == child.code


def test_competition_results_hidden_until_published(organizer, parent_user, child):
    stage = child.participations.first().stage
    participant = child.participations.first()
    Result.objects.create(participant=participant, score=95, time_seconds=120, rank_in_category=3)

    data = services.competition_results(parent_user, child.id)
    s1 = data["stages"][0]
    assert s1["score"] is None  # e'lon qilinmagan

    stage.results_published = True
    stage.save()
    data = services.competition_results(parent_user, child.id)
    assert data["stages"][0]["score"] == 95 and data["stages"][0]["rank"] == 3


# ---------- HTTP endpointlar ----------

@pytest.fixture
def api_client(client, settings):
    settings.BOT_TOKEN = BOT_TOKEN
    return client


def test_api_requires_valid_init_data(api_client, organizer):
    resp = api_client.get("/api/me/", HTTP_X_TELEGRAM_INIT_DATA="garbage")
    assert resp.status_code == 401


def test_api_me_and_submit(api_client, organizer, parent_user, child):
    init = build_init_data(555)
    resp = api_client.get("/api/me/", HTTP_X_TELEGRAM_INIT_DATA=init)
    assert resp.status_code == 200 and len(resp.json()["children"]) == 1

    resp = api_client.post(
        "/api/submit/", data=json.dumps({"game": "schulte", "variant": "3x3", "time_ms": 9000, "student_id": child.id}),
        content_type="application/json", HTTP_X_TELEGRAM_INIT_DATA=init,
    )
    assert resp.status_code == 200 and resp.json()["is_record"]
    assert GameResult.objects.count() == 1


def test_api_catalog_no_auth(client):
    resp = client.get("/api/games/")
    assert resp.status_code == 200 and len(resp.json()["games"]) == len(GAMES)
