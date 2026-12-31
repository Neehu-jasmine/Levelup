from datetime import UTC, datetime, timedelta
from itertools import product
from typing import get_args

import pytest

from levelup import journey, missions, players
from tests.test_missions import EVERY_LIMIT

TEXT = "/api/v1/companion/text"
START = datetime(2026, 12, 28, 6, tzinfo=UTC)


@pytest.mark.parametrize("day", range(4))
@pytest.mark.parametrize("level", get_args(missions.Level))
def test_every_player_gets_a_safe_plan_that_covers_the_days_missions(day, level):
    strain = {e.name: set(e.loads) for e in missions.EXERCISES}
    outside = {"mentor", "review"}
    rung = missions.LADDER[missions.USUAL[journey.level_on(day, level)]]
    for minutes, limits in product(missions.SESSION_MINUTES, EVERY_LIMIT):
        _, steps = journey.build_plan(day, rung, minutes, limits)
        total = sum(step.seconds + step.rest for step in steps)
        assert total == 60 * (min(10, minutes) if day == 0 else minutes)
        assert not any(strain.get(step.name, set()) & limits for step in steps)
        wanted = {m.key for m in journey.DAYS[day].missions} - outside
        assert wanted <= {step.block for step in steps}


def test_the_whole_journey_is_worth_450_xp():
    assert journey.TOTAL_XP == 450
    assert [len(day.missions) for day in journey.DAYS] == [2, 5, 6, 4]


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """Runs before the player joins, so that nothing depends on the day the tests run."""
    def move(moment):
        monkeypatch.setattr(players, "now", lambda: moment)

    move(START)
    return move


def board(player):
    return player.get("/api/v1/dashboard").json()


def train(player, clock, share=1.0, steps=None):
    """Does today's workout, or the first part of it."""
    began = players.now()
    mission = board(player)["mission"]
    timeline = mission["timeline"]
    path = f"/api/v1/missions/{mission['id']}"
    seconds = int(sum(step["seconds"] + step["rest"] for step in timeline) * share)
    player.post(f"{path}/start")
    clock(began + timedelta(seconds=seconds))
    done = list(range(int(len(timeline) * share))) if steps is None else steps
    result = {"active_seconds": seconds, "effort": 3, "finished_steps": done}
    body = player.post(f"{path}/complete", json=result).json()
    clock(began)
    return body


def test_four_days_of_training_earn_every_reward_once(player, clock):
    assert board(player)["journey"]["days"][3]["state"] == "ahead"
    assert player.post("/api/v1/journey/review").status_code == 409
    for day in range(4):
        clock(START + timedelta(days=day))
        assert board(player)["journey"]["days"][day]["state"] == "today"
        train(player, clock)
        for _ in range(2):
            player.post(TEXT, json={"text": "I came back"})
    for _ in range(2):
        body = player.post("/api/v1/journey/review").json()
    trip = body["journey"]
    assert trip["earned"] == trip["total"] == 450
    assert all(mission["done"] for day in trip["days"] for mission in day["missions"])
    assert trip["review"]["workouts"] == 4 and trip["review"]["minutes"] == 40
    challenges = sum(c["xp"] for c in body["challenges"] if c["complete"])
    quests = sum(day["xp"] for day in body["quests"]["won"]) - challenges
    assert quests == 7 * 15
    assert body["progress"]["xp"] == 450 + 4 * 60 + challenges + quests

    clock(START + timedelta(days=4))
    assert board(player)["mission"]["steps"]
    assert board(player)["journey"]["earned"] == 450


def test_dates_follow_the_player_and_a_missed_day_moves_them_along(player, clock):
    def dates():
        return [day["date"][-2:] for day in board(player)["journey"]["days"]]

    assert dates() == ["28", "29", "30", "31"]
    train(player, clock)
    clock(START + timedelta(days=2))
    assert dates() == ["28", "30", "31", "01"]


def test_a_day_stopped_early_can_be_tried_again(player, clock):
    body = train(player, clock, share=0.3)
    assert [day["state"] for day in body["journey"]["days"]] == ["ahead"] * 4
    clock(START + timedelta(days=1))
    assert board(player)["journey"]["days"][0]["state"] == "today"


def test_skipped_rounds_and_invented_time_earn_nothing_extra(player, clock):
    train(player, clock)
    clock(START + timedelta(days=1))
    timeline = board(player)["mission"]["timeline"]
    # Trained long enough for the day to count, but skipped the warm-up and the cool-down.
    main = [n for n, step in enumerate(timeline) if step["part"] == "main"]
    done = {
        m["key"]
        for m in train(player, clock, steps=main)["journey"]["days"][1]["missions"]
        if m["done"]
    }
    assert done == {"strength", "stamina"}
    plan = [{"part": "main", "block": "strength", "seconds": 30}] * 4
    assert journey.finished_blocks(plan, {0, 1, 2, 3}, 10) == set()


def test_reporting_late_still_counts_for_finished_days(player, clock):
    train(player, clock)
    clock(START + timedelta(days=1))
    player.post(TEXT, json={"text": "Sorry I am late"})
    days = board(player)["journey"]["days"]
    talks = [next(m["done"] for m in day["missions"] if m["key"] == "mentor") for day in days[:3]]
    assert talks == [True, True, False]
