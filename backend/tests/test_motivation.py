"""Roast Mode, Cheer Mode and Surprise Me, wherever a mentor speaks."""

from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import pytest

from levelup import calls, players, reminders
from levelup.languages import LANGUAGES
from levelup.packs import load_packs
from levelup.prompts import (
    CHEER,
    CHEER_MOODS,
    GYM_MOODS,
    ROAST_LEVELS,
    gym_prompt,
    live_prompt,
    report_prompt,
    victory_prompt,
)
from levelup.safety import Mode, Reading
from levelup.student import Student
from tests.conftest import ASHA, CALM, MONDAY
from tests.test_recovery import check_in
from tests.test_rpg import SETTINGS, excuse, say

CALL = "00000000-0000-0000-0000-000000000000"
PACK = load_packs()["naruto"]
STUDENT = Student("Asha", "english", 3, "run a 5K", cheer=True)


def choose(client, motivation, status=200):
    answer = client.put("/api/v1/players/me/motivation", json={"motivation": motivation})
    assert answer.status_code == status
    return answer.json()


def dashboard(client):
    return client.get("/api/v1/dashboard").json()


def test_roasts_are_the_start_and_the_mode_can_change_any_time(asha):
    assert dashboard(asha)["player"]["motivation"] == "roast"
    for motivation in ("cheer", "surprise", "roast", "cheer"):
        assert choose(asha, motivation)["player"]["motivation"] == motivation
    # The other settings leave it alone.
    asha.put("/api/v1/players/me", json=SETTINGS)
    assert dashboard(asha)["player"]["motivation"] == "cheer"
    choose(asha, "angry", 422)


def test_an_excuse_is_understood_in_cheer_mode(asha, sarvam):
    assert not excuse(asha, sarvam)["cheer"]
    assert ROAST_LEVELS[3] in sarvam.prompts[-1]
    choose(asha, "cheer")
    sarvam.lines = ["Two minutes are enough today, and I am here."]
    reply = excuse(asha, sarvam)
    assert reply["cheer"] and reply["text"] == "Two minutes are enough today, and I am here."
    prompt = sarvam.prompts[-1]
    assert CHEER in prompt and "Never call it an excuse" in prompt
    assert not any(level in prompt for level in ROAST_LEVELS.values())
    assert sarvam.earlier == ()  # Nothing to copy an old roast from.
    assert "teases" in sarvam.asked[-1]


def test_a_teasing_line_never_leaves_cheer_mode(asha, sarvam):
    choose(asha, "cheer")
    sarvam.reply_scores = [{"teases": 0.9}]
    reply = excuse(asha, sarvam)
    assert reply["stored"] and reply["text"] == LANGUAGES["english"].replies.cheer


@pytest.mark.parametrize("motivation", ["roast", "cheer", "surprise"])
def test_pain_gets_support_in_every_mode(asha, sarvam, motivation):
    choose(asha, motivation)
    assert say(asha, sarvam, "my knee hurts", unwell=0.95)["mode"] == Mode.SUPPORT
    assert "Believe them completely" in sarvam.prompts[-1]
    assert say(asha, sarvam, "I have chest pain", **CALM)["mode"] == Mode.EMERGENCY


def test_support_does_not_turn_into_a_cheer_when_sarvam_is_away(asha, sarvam):
    choose(asha, "cheer")
    sarvam.broken = {"judge", "talk"}
    reply = asha.post("/api/v1/companion/text", json={"text": "I will start tomorrow"})
    assert LANGUAGES["english"].replies.support in reply.text


def test_every_prompt_cheers():
    read = Reading(Mode.COACH, excuse=True, excuse_kind="later")
    prompts = [
        victory_prompt(PACK, STUDENT, "a mission"),
        live_prompt(PACK, STUDENT, read, "none"),
        report_prompt(PACK, STUDENT, "none"),
        *(gym_prompt(PACK, STUDENT, mood, "none") for mood in CHEER_MOODS),
    ]
    for prompt in prompts:
        assert CHEER in prompt
        assert "Roast" not in prompt and not any(one in prompt for one in ROAST_LEVELS.values())
    # Only this one has no cheerful version, because it is kind already.
    assert set(GYM_MOODS) - set(CHEER_MOODS) == {"recovery_rest"}
    assert calls.facts(STUDENT, PACK, CALL)["roast_style"] == CHEER
    assert calls.facts(replace(STUDENT, resting=True), PACK, CALL)["roast_style"] != CHEER


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_can_cheer_without_a_model(language):
    replies = LANGUAGES[language].replies
    assert replies.cheer and replies.cheer_win


def wants(motivation, away=0, advice=None, returning=False):
    player = SimpleNamespace(motivation=motivation)
    return players.cheers(player, away, advice, returning)


def test_surprise_me_reads_the_day(monkeypatch):
    assert wants("cheer") and not wants("roast", away=9, advice="rest", returning=True)
    for luck, cheers in ((0.1, True), (0.9, False)):
        monkeypatch.setattr(players.random, "random", lambda luck=luck: luck)
        assert wants("surprise") is cheers
        assert wants("surprise", away=players.CHEER_AFTER + 1)
        assert wants("surprise", advice="easy") and wants("surprise", returning=True)


def test_reminders_follow_the_mode(asha, clock):
    book = reminders.lines()["english"]
    player = players.Player(
        id="00000000-0000-0000-0000-000000000000",
        created_at=MONDAY,
        timezone="Asia/Kolkata",
        avatar="headband",
        buddy="kai",
        dream="",
        training_days=set(range(7)),
        **{key: value for key, value in ASHA.items()},
    )

    def lines(motivation, missed=0):
        found = set()
        for n in range(6):
            clock(MONDAY + timedelta(days=n))
            one = player.model_copy(update={"motivation": motivation})
            found.add(reminders.say(one, "missed" if missed else "nag", 10, missed))
        return found

    friendly = {line.format(name="Asha", minutes=10, n=2) for line in book.friendly.nag}
    kind = {line.format(name="Asha", minutes=10, n=2) for line in book.friendly.missed}
    assert lines("cheer") <= friendly and not lines("roast") & friendly
    assert lines("surprise") & friendly and lines("surprise") - friendly
    assert lines("surprise", missed=2) <= kind


def test_the_first_words_on_the_mentor_screen_are_warm_too(asha):
    assert "It does not say you trained" in dashboard(asha)["mentor"]["greeting"]
    assert "your mission is ready" in choose(asha, "cheer")["mentor"]["greeting"]


def test_low_recovery_makes_the_mission_shorter_by_itself(asha):
    full = dashboard(asha)["mission"]
    check_in(asha, fatigue=4)
    lighter = dashboard(asha)["mission"]
    assert lighter["twists"] == ["easy"] and len(lighter["timeline"]) < len(full["timeline"])
    check_in(asha, fatigue=1)
    assert dashboard(asha)["mission"]["timeline"] == full["timeline"]


def test_the_player_can_keep_the_full_mission(asha):
    full = dashboard(asha)["mission"]
    check_in(asha, fatigue=4)
    asha.post(f"/api/v1/missions/{full['id']}/restore")
    check_in(asha, fatigue=5)
    assert dashboard(asha)["mission"]["timeline"] == full["timeline"]
    # Asking for the short one still works.
    assert asha.post("/api/v1/recovery/mission").json()["mission"]["twists"] == ["easy"]


def test_a_mission_that_was_started_is_left_alone(asha):
    mission = dashboard(asha)["mission"]
    asha.post(f"/api/v1/missions/{mission['id']}/start")
    check_in(asha, fatigue=4)
    assert dashboard(asha)["mission"]["timeline"] == mission["timeline"]


def test_new_answers_do_not_bring_the_long_mission_back(asha):
    check_in(asha, fatigue=4)
    changed = asha.put("/api/v1/players/me", json=SETTINGS | {"session_minutes": 20}).json()
    assert changed["mission"]["twists"] == ["easy"]
