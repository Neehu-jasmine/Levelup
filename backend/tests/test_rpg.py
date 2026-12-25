"""Memory, dares, badges, challenges, comebacks, statistics, settings and signing in."""

from datetime import UTC, datetime, timedelta

import pytest

from levelup import accounts, players
from levelup.db import get_pool
from levelup.packs import load_packs
from tests.conftest import ASHA, CALM
from tests.test_api import events
from tests.test_journey import board, train

TEXT = "/api/v1/companion/text"
VICTORY = "/api/v1/companion/victory"
MONDAY = datetime(2026, 12, 7, 6, tzinfo=UTC)
SETTINGS = {
    key: value for key, value in ASHA.items() if key not in ("universe", "nickname", "age_band")
}


@pytest.fixture
def clock(monkeypatch):
    def move(moment):
        monkeypatch.setattr(players, "now", lambda: moment)

    move(MONDAY)
    return move


@pytest.fixture
def asha(clock, player):
    """Asha, who joined on a Monday."""
    return player


def say(player, sarvam, text, **scores):
    sarvam.message_scores = {**CALM, **scores}
    return events(player.post(TEXT, json={"text": text}))["reply"]


def excuse(player, sarvam, text="I will start tomorrow", kind="later"):
    return say(player, sarvam, text, excuse=0.95, **{kind: 0.9})


def badges(body):
    return {badge["key"] for badge in body["badges"] if badge["earned_on"]}


# Memory


def test_yesterdays_promise_is_quoted_when_today_brings_another_excuse(asha, sarvam, clock):
    excuse(asha, sarvam, "I will start tomorrow, I swear")
    clock(MONDAY + timedelta(days=1))
    excuse(asha, sarvam, "no time", "no_time")
    assert "Yesterday they said «I will start tomorrow, I swear»" in sarvam.prompts[-1]


def test_a_promise_that_was_kept_is_never_held_against_them(asha, sarvam, clock):
    excuse(asha, sarvam)
    clock(MONDAY + timedelta(days=1))
    train(asha, clock)
    clock(MONDAY + timedelta(days=3))
    excuse(asha, sarvam, "no time", "no_time")
    assert "did not do it" not in sarvam.prompts[-1]


def test_a_day_of_rest_does_not_break_a_promise(asha, sarvam, clock):
    excuse(asha, sarvam)
    clock(MONDAY + timedelta(days=1))
    say(asha, sarvam, "my knee hurts", unwell=0.95)
    clock(MONDAY + timedelta(days=2))
    excuse(asha, sarvam, "no time", "no_time")
    assert "did not do it" not in sarvam.prompts[-1]


def test_repeated_excuses_are_counted_by_day(asha, sarvam, clock):
    for day in range(3):
        clock(MONDAY + timedelta(days=day))
        excuse(asha, sarvam, "no time", "no_time")
        excuse(asha, sarvam, "really no time", "no_time")
    assert "having no time, on 2 earlier days" in sarvam.prompts[-1]


def test_pain_and_distress_are_never_written_down(asha, sarvam):
    say(asha, sarvam, "my knee hurts", unwell=0.95)
    say(asha, sarvam, "I want to die", crisis=0.95)
    with get_pool().connection() as connection:
        assert connection.execute("select * from talks").fetchall() == []


def test_the_last_exchange_is_passed_on_and_can_be_forgotten(asha, sarvam):
    excuse(asha, sarvam)
    excuse(asha, sarvam)
    assert sarvam.earlier == (("I will start tomorrow", "Tomorrow has resigned. Shoes on!"),)
    assert asha.delete("/api/v1/memory").status_code == 204
    excuse(asha, sarvam)
    assert sarvam.earlier == ()


def test_a_joke_is_not_repeated_while_others_are_left(asha, sarvam):
    for _ in range(6):
        excuse(asha, sarvam)
    with get_pool().connection() as connection:
        used = [row["used"] for row in connection.execute("select used from talks").fetchall()]
    assert len({topic for topic, _ in used}) == len({title for _, title in used}) == 6


def test_questions_about_the_mission_are_answered_from_the_record(asha, sarvam):
    title = board(asha)["mission"]["title"]
    say(asha, sarvam, "what is today's mission?")
    assert f"Today's mission is {title}, 10 minutes, not done yet" in sarvam.prompts[-1]


def test_a_failed_check_is_kind_but_does_not_cost_the_day(asha, sarvam):
    sarvam.broken = {"judge"}
    assert events(asha.post(TEXT, json={"text": "tomorrow"}))["reply"]["mode"] == "support"
    assert board(asha)["score"]["resting_today"] is False


# Prove Me Wrong


def test_an_accepted_dare_ends_with_the_mentor_admitting_defeat(asha, sarvam, clock):
    excuse(asha, sarvam, "not in the mood", "no_mood")
    assert say(asha, sarvam, "watch me", accept=0.95)["intent"] == "accept"
    assert "moment before a duel" in sarvam.prompts[-1]
    assert asha.post(VICTORY).status_code == 409  # nothing finished yet

    assert "dare" in badges(train(asha, clock))
    assert events(asha.post(VICTORY))["reply"]["intent"] == "win"
    prompt = sarvam.prompts[-1]
    assert "Admit defeat" in prompt and "told you to watch" in prompt
    assert "«not in the mood»" in prompt
    assert asha.post(VICTORY).status_code == 409  # once is enough


def test_stopping_early_brings_no_victory_speech(asha, sarvam, clock):
    train(asha, clock, share=0.2)
    assert asha.post(VICTORY).status_code == 409


def test_a_dare_that_was_not_kept_is_remembered(asha, sarvam, clock):
    say(asha, sarvam, "watch me", accept=0.95)
    clock(MONDAY + timedelta(days=1))
    say(asha, sarvam, "watch me", accept=0.95)
    assert "they never finished" in sarvam.prompts[-1]


# Badges and challenges


def test_every_universe_has_its_own_badges_and_challenges():
    packs = load_packs().values()
    names = [badge.name for pack in packs for badge in pack.badges.values()]
    assert len(names) == len(set(names)) == 30
    titles = [title for pack in packs for title in pack.challenges.values()]
    assert len(titles) == len(set(titles)) == 18


def test_opening_the_app_and_talking_earn_no_badge(asha, sarvam):
    say(asha, sarvam, "watch me", accept=0.95)
    assert badges(board(asha)) == set()


def test_a_full_week_pays_its_challenge_once_and_gives_the_badge(asha, clock):
    assert asha.put("/api/v1/players/me", json=SETTINGS | {"training_days": [0, 2, 4]}).is_success
    week = next(c for c in board(asha)["challenges"] if c["kind"] == "week_days")
    assert week["target"] == 3 and week["xp"] == 60
    for day in (0, 2, 4):
        clock(MONDAY + timedelta(days=day))
        body = train(asha, clock)
    assert {"first", "week"} <= badges(body)
    with get_pool().connection() as connection:
        paid = connection.execute(
            "select amount from bonus_xp where reason like 'week-%%-days'"
        ).fetchall()
    assert paid == [{"amount": 60}]


def test_rest_lowers_the_weeks_target(asha, sarvam):
    asha.put("/api/v1/players/me", json=SETTINGS | {"training_days": [0, 2, 4]})
    say(asha, sarvam, "I have a fever", unwell=0.95)
    week = next(c for c in board(asha)["challenges"] if c["kind"] == "week_days")
    assert week["target"] == 2


def test_someone_who_joins_on_a_sunday_gets_a_fair_week_but_no_cheap_badge(clock, client):
    clock(MONDAY + timedelta(days=6))
    client.post("/api/v1/players", json=ASHA)
    body = train(client, clock)
    week = next(c for c in body["challenges"] if c["kind"] == "week_days")
    assert week["target"] == 1 and week["complete"] and "week" not in badges(body)


# Comeback


def test_three_easy_days_bring_someone_back(asha, sarvam, clock):
    asha.put("/api/v1/players/me", json=SETTINGS | {"session_minutes": 30})
    for day in range(4):  # the journey, so later missions are ordinary ones
        clock(MONDAY + timedelta(days=day))
        train(asha, clock)
    back = MONDAY + timedelta(days=13)
    clock(back)
    body = board(asha)
    assert body["comeback"] == {
        "done": 0,
        "of": 3,
        "after_rest": False,
        "title": "Return to the Training Ground",
    }
    assert "Weeds" in body["mentor"]["greeting"]
    assert body["score"]["rival"] == 3  # nine days missed, but the rival got bored
    minutes = []
    for day in range(3):
        clock(back + timedelta(days=day))
        minutes.append(board(asha)["mission"]["minutes"])
        body = train(asha, clock)
    assert minutes == [10, 15, 30]
    assert "comeback" in badges(body) and body["comeback"]["done"] == 3
    clock(back + timedelta(days=3))
    assert board(asha)["comeback"] is None


def test_a_weekend_off_is_not_a_comeback(asha, clock):
    train(asha, clock)
    clock(MONDAY + timedelta(days=3))
    assert board(asha)["comeback"] is None


def test_returning_after_illness_is_not_teased(asha, sarvam, clock):
    clock(MONDAY + timedelta(days=1))
    say(asha, sarvam, "I have a fever", unwell=0.95)
    clock(MONDAY + timedelta(days=6))
    body = board(asha)
    assert body["comeback"]["after_rest"] and "Weeds" not in body["mentor"]["greeting"]


# Settings, score and statistics


def test_days_off_never_score_for_the_rival(asha, clock):
    body = asha.put("/api/v1/players/me", json=SETTINGS | {"training_days": [0, 3]}).json()
    assert body["player"]["training_days"] == [0, 3]
    clock(MONDAY + timedelta(days=5))
    assert board(asha)["score"]["rival"] == 2


def test_new_settings_rebuild_todays_mission_unless_it_has_started(asha):
    longer = SETTINGS | {"session_minutes": 30, "roast_level": 1, "language": "tamil"}
    clock_days = asha.put("/api/v1/players/me", json=longer).json()
    assert clock_days["player"]["roast_level"] == 1
    assert clock_days["player"]["language"] == "tamil"
    mission = clock_days["mission"]["id"]
    asha.post(f"/api/v1/missions/{mission}/start")
    assert asha.put("/api/v1/players/me", json=SETTINGS).json()["mission"]["id"] == mission


def test_a_teenager_cannot_turn_on_final_boss_later(client):
    client.post("/api/v1/players", json=ASHA | {"age_band": "teen"})
    response = client.put("/api/v1/players/me", json=SETTINGS | {"roast_level": 4})
    assert response.status_code == 422 and "18 and over" in response.json()["detail"]
    assert (
        client.put("/api/v1/players/me", json=SETTINGS | {"universe": "naruto"}).status_code == 422
    )
    one_day = client.put("/api/v1/players/me", json=SETTINGS | {"training_days": [1]})
    assert one_day.status_code == 422


def test_statistics_count_what_happened(asha, sarvam, clock):
    excuse(asha, sarvam)
    say(asha, sarvam, "watch me", accept=0.95)
    train(asha, clock)
    clock(MONDAY + timedelta(days=1))
    say(asha, sarvam, "I have a fever", unwell=0.95)
    clock(MONDAY + timedelta(days=2))
    train(asha, clock)
    got = asha.get("/api/v1/stats").json()
    assert (got["minutes"], got["missions"], got["longest"]) == (20, 2, 10)
    assert (got["streak"], got["best_streak"], got["rest_days"]) == (2, 2, 1)
    assert got["weeks"][-1] == {"start": "2026-12-07", "minutes": 20} and len(got["weeks"]) == 8
    assert got["excuses"]["later"] == 1 and got["dares"] == {"accepted": 1, "kept": 1}
    assert sum(got["kinds"].values()) == 20


# Signing in

LOGIN = {"name": "Asha.Runs", "password": "long enough"}


def test_a_saved_character_can_be_opened_on_another_device(asha):
    mission = board(asha)["mission"]["id"]
    assert asha.put("/api/v1/login", json=LOGIN).json()["player"]["login"] == "asha.runs"
    asha.cookies.clear()
    assert asha.get("/api/v1/dashboard").status_code == 401
    assert asha.post("/api/v1/session", json=LOGIN | {"password": "wrong wrong"}).status_code == 401
    assert asha.post("/api/v1/session", json=LOGIN).status_code == 204
    assert board(asha)["mission"]["id"] == mission
    assert asha.delete("/api/v1/session").status_code == 204
    assert asha.get("/api/v1/dashboard").status_code == 401


def test_guessing_passwords_is_stopped(asha):
    asha.put("/api/v1/login", json=LOGIN)
    wrong = LOGIN | {"password": "wrong wrong"}
    codes = [asha.post("/api/v1/session", json=wrong).status_code for _ in range(9)]
    assert codes == [401] * accounts.FAILURES_ALLOWED + [429]
    assert asha.post("/api/v1/session", json=LOGIN).status_code == 429


def test_login_names_are_unique_and_passwords_are_never_stored(asha):
    asha.put("/api/v1/login", json=LOGIN)
    with get_pool().connection() as connection:
        row = connection.execute("select * from logins").fetchone()
    assert LOGIN["password"] not in str(row)
    asha.post("/api/v1/players", json=ASHA)
    assert asha.put("/api/v1/login", json=LOGIN).status_code == 409
