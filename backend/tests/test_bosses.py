"""The weekly boss, levels, the new badges and the leaderboard."""

from datetime import timedelta

import pytest

from levelup import bosses, progression
from levelup.db import get_pool
from tests.conftest import ASHA, MONDAY
from tests.test_gym import interview, lift
from tests.test_journey import train
from tests.test_visits import go

DAY = timedelta(days=1)


def see(client):
    return client.get("/api/v1/dashboard").json()


def boss(client):
    return see(client)["boss"]


def plan_days(client, *days):
    """Changes only the training days."""
    now = see(client)["player"]
    keys = ("language", "roast_level", "goal", "dream", "fitness_level", "session_minutes")
    changed = {key: now[key] for key in keys} | {"limits": now["limits"], "training_days": days}
    assert client.put("/api/v1/players/me", json=changed).status_code == 200


def earned(client):
    return {badge["key"] for badge in see(client)["badges"] if badge["earned_on"]}


def test_health_follows_the_planned_days_of_the_week(asha):
    plan_days(asha, 0, 2, 4)
    now = boss(asha)
    assert now["health"] == now["left"] == 300 and not now["beaten"] and now["hits"] == []
    assert now["last_week"] is None and now["wins"] == 0 and now["days_left"] == 7
    plan_days(asha, 0, 1, 2, 3, 4, 5, 6)
    assert boss(asha)["health"] == 100 * bosses.MOST_DAYS


def test_keeping_the_plan_beats_the_boss_once(asha, clock):
    plan_days(asha, 0, 2)
    train(asha, clock)
    assert boss(asha)["left"] == 100 and "boss" not in earned(asha)
    clock(MONDAY + 2 * DAY)
    before = see(asha)["progress"]["xp"]
    train(asha, clock)
    now = boss(asha)
    assert now["beaten"] and now["left"] == 0 and now["wins"] == 1 and "boss" in earned(asha)
    after = see(asha)["progress"]["xp"]
    assert after >= before + bosses.XP
    clock(MONDAY + 3 * DAY)
    settled = see(asha)["progress"]["xp"]
    train(asha, clock)
    with get_pool().connection() as connection:
        paid = connection.execute(
            "select amount from bonus_xp where reason like 'boss-%'"
        ).fetchall()
    assert [row["amount"] for row in paid] == [bosses.XP] and settled == after


def test_a_new_week_brings_it_back_and_nothing_is_lost(asha, clock):
    plan_days(asha, 0, 2)
    train(asha, clock)
    before = see(asha)["progress"]["xp"]
    clock(MONDAY + 7 * DAY)
    now = boss(asha)
    assert now["last_week"] == "escaped" and now["left"] == now["health"] == 200
    assert see(asha)["progress"]["xp"] == before


def test_rest_weakens_the_boss_and_can_finish_it(asha, clock):
    plan_days(asha, 0, 1)
    train(asha, clock)
    assert boss(asha)["left"] == 100
    clock(MONDAY + DAY)
    rested = asha.post("/api/v1/rest").json()["boss"]
    assert rested["health"] == 100 and rested["beaten"] and rested["wins"] == 1
    asha.delete("/api/v1/rest")
    assert boss(asha)["beaten"]  # a win stays a win


def test_opening_the_app_never_hurts_it(asha, clock):
    for day in range(5):
        clock(MONDAY + day * DAY)
        see(asha)
    assert boss(asha)["hits"] == []


def test_half_a_mission_hits_less(asha, clock):
    train(asha, clock, share=0.3)
    assert [(hit["kind"], hit["damage"]) for hit in boss(asha)["hits"]] == [("part", 40)]


def test_every_kind_of_effort_lands_but_one_day_has_a_limit(asha, clock):
    interview(asha, training_days=[0, 1, 2, 3, 4])
    lift(asha, clock, MONDAY)
    go(asha, clock, MONDAY + timedelta(hours=1))
    clock(MONDAY + timedelta(hours=3))
    train(asha, clock)
    hits = boss(asha)["hits"]
    assert {hit["kind"] for hit in hits} == {"mission", "workout", "visit"}
    assert sum(hit["damage"] for hit in hits) == bosses.MOST_PER_DAY


def test_a_record_is_a_hit_and_a_badge(asha, clock):
    interview(asha)
    lift(asha, clock, MONDAY, weight=20.0)
    assert "record" not in earned(asha)
    lift(asha, clock, MONDAY + 3 * DAY, weight=25.0)
    assert "record" in {hit["kind"] for hit in boss(asha)["hits"]} and "record" in earned(asha)


def test_the_first_visit_and_five_days_earn_badges(asha, clock):
    plan_days(asha, 0, 1, 2, 3, 4)
    go(asha, clock, MONDAY)
    assert "gym_first" in earned(asha)
    for day in range(5):
        clock(MONDAY + day * DAY)
        train(asha, clock)
        assert ("five_days" in earned(asha)) == (day == 4)
    assert "workouts_10" not in earned(asha)


@pytest.mark.parametrize(
    ("xp", "level", "start", "end"),
    [(0, 1, 0, 50), (49, 1, 0, 50), (50, 2, 50, 150), (150, 3, 150, 300), (2250, 10, 2250, 2750)],
)
def test_levels(xp, level, start, end):
    assert progression.level(xp) == {"level": level, "level_from": start, "level_to": end}


# The mentor on the fight


def comment(client, sarvam):
    assert client.post("/api/v1/companion/boss").status_code == 200
    return sarvam.prompts[-1]


def test_the_mentor_comments_on_the_fight(asha, clock, sarvam):
    plan_days(asha, 0, 2)
    assert "favourite person" in comment(asha, sarvam)
    train(asha, clock)
    said = comment(asha, sarvam)
    assert "The Sofa Oni" in said and "50 percent" in said and "catch its breath" in said
    clock(MONDAY + 2 * DAY)
    train(asha, clock)
    assert "You had bet on the enemy" in comment(asha, sarvam)


def test_no_jokes_about_the_fight_on_a_rest_day(asha, sarvam):
    asha.post("/api/v1/rest")
    assert asha.post("/api/v1/companion/boss").status_code == 409
    assert sarvam.prompts == []


# The leaderboard


def test_the_board_is_only_for_those_who_ask_and_hides_nicknames(asha, clock):
    train(asha, clock)
    seen = asha.get("/api/v1/board").json()
    assert seen == {"callsign": None, "top": [], "you": None}
    joined = asha.put("/api/v1/board").json()
    assert joined["top"] == [
        {
            "callsign": joined["callsign"], "damage": 100, "avatar": see(asha)["player"]["avatar"],
            "place": 1, "you": True,
        }
    ]  # fmt: skip
    assert "Asha" not in str(joined)
    assert asha.put("/api/v1/board").json()["callsign"] == joined["callsign"]
    clock(MONDAY + DAY)
    train(asha, clock)
    assert asha.get("/api/v1/board").json()["top"][0]["damage"] == 200
    assert asha.delete("/api/v1/board").json() == seen


def test_the_board_ranks_one_universe_and_shows_your_own_place(asha, clock, monkeypatch):
    monkeypatch.setattr(bosses, "BOARD_SIZE", 1)
    train(asha, clock)
    clock(MONDAY + DAY)
    train(asha, clock)
    asha.put("/api/v1/board")
    for universe in ("avengers", "naruto"):
        asha.cookies.clear()
        asha.post("/api/v1/players", json=ASHA | {"universe": universe})
        train(asha, clock)
        asha.put("/api/v1/board")
    seen = asha.get("/api/v1/board").json()
    assert [row["damage"] for row in seen["top"]] == [200] and not seen["top"][0]["you"]
    assert seen["you"]["place"] == 2 and seen["you"]["damage"] == 100
