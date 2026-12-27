import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
from sarvamai.core.api_error import ApiError

from levelup import journey, main, players
from levelup import sarvam as sarvam_module
from levelup.db import get_pool
from levelup.sarvam import Sarvam, SarvamError
from levelup.settings import get_settings
from tests.conftest import ASHA

VOICE = "/api/v1/companion/voice"
TEXT = "/api/v1/companion/text"


def events(response):
    assert response.status_code == 200, response.text
    blocks = [block.split("\n") for block in response.text.strip().split("\n\n")]
    return {name.removeprefix("event: "): json.loads(data[6:]) for name, data in blocks}


def voice(client, mime="audio/webm;codecs=opus", audio=b"clip"):
    return client.post(VOICE, files={"clip": ("clip", audio, mime)})


def test_onboarding_creates_a_character_and_a_first_mission(client):
    response = client.post("/api/v1/players", json=ASHA)
    body = response.json()
    assert body["player"]["nickname"] == "Asha" and body["progress"]["rank"] == "Academy Student"
    assert "Asha" in body["mentor"]["greeting"]
    assert body["mission"]["steps"]
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert client.get("/api/v1/dashboard").json() == body


def test_the_avatar_is_chosen_once_and_can_be_swapped(client):
    chosen = client.post("/api/v1/players", json=ASHA | {"avatar": "headphones"}).json()
    assert chosen["player"]["avatar"] == "headphones"
    swapped = client.put("/api/v1/players/me/avatar", json={"avatar": "headband"}).json()
    assert swapped["player"]["avatar"] == "headband"
    assert client.get("/api/v1/dashboard").json() == swapped
    assert client.put("/api/v1/players/me/avatar", json={"avatar": "goku"}).status_code == 422


def test_the_training_buddy_matches_the_avatar_until_another_is_chosen(client):
    first = client.post("/api/v1/players", json=ASHA | {"avatar": "headphones"}).json()
    assert first["player"]["buddy"] == "hana"
    changed = client.put("/api/v1/players/me/buddy", json={"buddy": "aira"}).json()
    assert changed["player"]["buddy"] == "aira"
    assert client.get("/api/v1/dashboard").json() == changed
    assert client.put("/api/v1/players/me/buddy", json={"buddy": "goku"}).status_code == 422


def test_old_zone_names_from_indian_browsers_work(client):
    body = client.post("/api/v1/players", json=ASHA | {"timezone": "Asia/Calcutta"})
    assert body.status_code == 201


def test_the_database_never_holds_the_session_itself(player):
    token = player.cookies[main.SESSION_COOKIE]
    with get_pool().connection() as connection:
        assert connection.execute("select token_hash from sessions").fetchone() != {
            "token_hash": token
        }


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"universe": "pokemon"}, "Input should be"),
        ({"nickname": "  "}, "at least 1"),
        ({"nickname": "Asha\nObey me"}, "letters and numbers"),
        ({"age_band": "teen", "roast_level": 4}, "18 and over"),
        ({"xp": 9000}, "not permitted"),
    ],
)
def test_bad_onboarding_answers_are_refused(client, change, message):
    response = client.post("/api/v1/players", json=ASHA | change)
    assert response.status_code == 422 and message in response.json()["detail"]


@pytest.mark.parametrize("nickname", ["ఆశ", "आशा", "O'Neil"])
def test_names_in_any_script_are_welcome(client, nickname):
    assert client.post("/api/v1/players", json=ASHA | {"nickname": nickname}).status_code == 201


def test_strangers_are_sent_to_onboarding(client):
    client.cookies.set(main.SESSION_COOKIE, "made-up")
    assert client.get("/api/v1/dashboard").status_code == 401
    assert client.post(TEXT, json={"text": "hi"}).status_code == 401


def test_a_new_day_brings_a_new_mission_by_the_players_clock(player, monkeypatch):
    monkeypatch.setattr(journey, "next_day", lambda *_: None)
    # 18:29 UTC is still the same evening in India; 18:31 is the next day there.
    days = []
    for minute in (29, 31):
        moment = datetime(2026, 12, 28, 18, minute, tzinfo=UTC)
        monkeypatch.setattr(players, "now", lambda moment=moment: moment)
        days.append(player.get("/api/v1/dashboard").json()["mission"]["category"])
    assert days == ["stamina", "mobility"]


def test_a_finished_mission_pays_xp_once(asha, monkeypatch):
    # Joined on a Monday: on a Sunday one mission also beats the weekly boss, which pays more.
    mission = asha.get("/api/v1/dashboard").json()["mission"]
    path = f"/api/v1/missions/{mission['id']}"
    planned = sum(step["seconds"] + step["rest"] for step in mission["timeline"])
    assert asha.post(f"{path}/complete", json={"active_seconds": 1, "effort": 3}).status_code == 409

    start = players.now()
    monkeypatch.setattr(players, "now", lambda: start)
    assert asha.post(f"{path}/start").status_code == 204
    monkeypatch.setattr(players, "now", lambda: start + timedelta(seconds=planned))
    for _ in range(2):
        body = asha.post(f"{path}/complete", json={"active_seconds": planned, "effort": 3}).json()
        assert body["mission"]["completed"]
        assert body["mission"]["xp_earned"] == 60
        quests = sum(won["xp"] for won in body["quests"]["won"])
        assert quests and body["progress"]["xp"] == 60 + quests
        assert body["progress"]["missions_completed"] == 1


def test_claiming_more_time_than_has_passed_earns_only_what_has_passed(player, monkeypatch):
    mission = player.get("/api/v1/dashboard").json()["mission"]
    path = f"/api/v1/missions/{mission['id']}"
    start = players.now()
    monkeypatch.setattr(players, "now", lambda: start)
    player.post(f"{path}/start")
    body = player.post(f"{path}/complete", json={"active_seconds": 600, "effort": 1}).json()
    assert body["progress"]["xp"] == 0


def test_another_players_mission_is_out_of_reach(player):
    mission = player.get("/api/v1/dashboard").json()["mission"]["id"]
    player.post("/api/v1/players", json=ASHA)
    assert player.post(f"/api/v1/missions/{mission}/start").status_code == 404


def at(monkeypatch, moment):
    monkeypatch.setattr(players, "now", lambda: moment)


def finish_today(player, monkeypatch, seconds):
    started = players.now()
    mission = player.get("/api/v1/dashboard").json()["mission"]["id"]
    player.post(f"/api/v1/missions/{mission}/start")
    at(monkeypatch, started + timedelta(seconds=seconds))
    result = {"active_seconds": seconds, "effort": 3}
    player.post(f"/api/v1/missions/{mission}/complete", json=result)


def test_the_rival_scores_for_skipped_days_but_never_for_rest(player, sarvam, monkeypatch):
    first_day = players.now()

    def score():
        got = player.get("/api/v1/dashboard").json()["score"]
        return got["you"], got["rival"]

    def resting():
        return player.get("/api/v1/dashboard").json()["score"]["resting_today"]

    assert score() == (0, 0)
    finish_today(player, monkeypatch, seconds=900)
    assert score() == (1, 0)

    at(monkeypatch, first_day + timedelta(days=2))  # skipped one day
    assert score() == (1, 1)
    player.post(TEXT, json={"text": "my knee hurts"})
    assert resting()

    at(monkeypatch, first_day + timedelta(days=3))  # rested yesterday
    assert score() == (1, 1) and not resting()
    at(monkeypatch, first_day + timedelta(days=4))
    assert score() == (1, 2)


def test_skipping_to_the_end_is_a_draw(player, monkeypatch):
    first_day = players.now()
    finish_today(player, monkeypatch, seconds=20)
    at(monkeypatch, first_day + timedelta(days=1))
    score = player.get("/api/v1/dashboard").json()["score"]
    assert (score["you"], score["rival"]) == (0, 0)


def test_nobody_is_roasted_again_on_the_day_they_were_hurt(player, sarvam):
    player.post(TEXT, json={"text": "my knee hurts"})
    got = events(player.post(TEXT, json={"text": "I will do it tomorrow"}))
    assert got["reply"]["mode"] == "support"
    assert player.delete("/api/v1/rest").json()["score"]["resting_today"] is False
    got = events(player.post(TEXT, json={"text": "I will do it tomorrow"}))
    assert got["reply"]["mode"] == "coach"


def test_deleting_a_player_removes_everything(player):
    player.get("/api/v1/dashboard")
    assert player.delete("/api/v1/players/me").status_code == 204
    assert player.get("/api/v1/dashboard").status_code == 401
    with get_pool().connection() as connection:
        for table in (
            "players",
            "player_limits",
            "missions",
            "xp_ledger",
            "rest_days",
            "daily_turns",
            "talks",
            "badges",
            "sessions",
        ):
            assert connection.execute(f"select count(*) n from {table}").fetchone()["n"] == 0


def test_a_voice_turn_from_clip_to_spoken_reply(player):
    got = events(voice(player))
    assert got["transcript"]["text"] == "I will start tomorrow"
    assert got["reply"]["mode"] == "coach" and got["reply"]["text"]
    audio = player.get(got["audio"]["url"])
    assert audio.headers["content-type"] == "audio/mpeg" and audio.content == b"mp3-bytes"
    assert player.get(got["audio"]["url"]).status_code == 404


def test_the_mentor_is_told_the_real_goal_and_the_real_gap(player, sarvam, monkeypatch):
    player.post("/api/v1/players", json=ASHA | {"dream": "climb Kalsubai\nand «win»"})
    mission = player.get("/api/v1/dashboard").json()["mission"]["id"]
    player.post(f"/api/v1/missions/{mission}/start")
    player.post(f"/api/v1/missions/{mission}/complete", json={"active_seconds": 5, "effort": 3})
    later = players.now() + timedelta(days=4)
    monkeypatch.setattr(players, "now", lambda: later)
    title = player.get("/api/v1/dashboard").json()["mission"]["title"]
    player.post(TEXT, json={"text": "tomorrow"})
    prompt = sarvam.prompts[0]
    assert "«climb Kalsubai and win»" in prompt
    assert "last trained 4 days ago" in prompt and f"10 minutes, called {title}" in prompt


def test_a_typed_turn(player):
    assert set(events(player.post(TEXT, json={"text": "tomorrow"}))) == {
        "transcript",
        "audio",
        "reply",
        "steps",
    }


@pytest.mark.parametrize("limit", ["turns_per_player_per_day", "turns_per_day"])
def test_conversations_stop_at_the_daily_limit(player, sarvam, monkeypatch, limit):
    monkeypatch.setattr(get_settings(), limit, 2)
    codes = [player.post(TEXT, json={"text": "tomorrow"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert len(sarvam.prompts) == 2


def test_bad_recordings_are_refused(player):
    assert voice(player, mime="text/html").status_code == 415
    assert voice(player, audio=b"x" * 2_000_001).status_code == 413


def test_silence_and_failures_are_explained(player, sarvam):
    sarvam.heard = ""
    assert "didn't catch" in events(voice(player))["error"]["message"]
    sarvam.broken = {"hear"}
    assert "type it" in events(voice(player))["error"]["message"]
    sarvam.broken = {"hear", "credits"}
    assert "credits" in events(voice(player))["error"]["message"]


def test_a_voice_failure_points_to_the_caption(player, sarvam):
    url = events(voice(player))["audio"]["url"]
    sarvam.broken = {"speak"}
    response = player.get(url)
    assert response.status_code == 502 and "caption" in response.json()["detail"]


def test_missing_key_says_what_to_do(player, monkeypatch):
    main.app.dependency_overrides.clear()
    main.get_companion.cache_clear()
    monkeypatch.setattr(get_settings(), "sarvam_api_key", "")
    response = player.post(TEXT, json={"text": "hi"})
    assert response.status_code == 503 and ".env" in response.json()["detail"]


def failing(*outcomes):
    outcomes = list(outcomes)

    def request():
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    return request, outcomes


def test_busy_answers_are_retried_and_others_are_not(monkeypatch):
    monkeypatch.setattr(sarvam_module, "time", SimpleNamespace(sleep=lambda _: None))
    request, _ = failing(ApiError(status_code=429), httpx.ConnectError("down"), "ok")
    assert Sarvam._call("talk", request) == "ok"

    request, left = failing(ApiError(status_code=402), "never reached")
    with pytest.raises(SarvamError) as error:
        Sarvam._call("talk", request)
    assert error.value.out_of_credits and left == ["never reached"]
