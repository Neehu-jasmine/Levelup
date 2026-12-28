"""Excuses that change today's mission until they stop being true."""

from itertools import product

import pytest

from levelup import journey, missions
from tests.conftest import MONDAY
from tests.test_journey import board, train
from tests.test_rpg import excuse, say

PLACES = {
    "no_equipment": ("chair", "wall", "floor"),
    "no_space": ("floor", "chair"),
}
KNOWN = {exercise.name: exercise for exercise in missions.EXERCISES}


def seconds(plan):
    return sum(step["seconds"] + step["rest"] for step in plan)


def mains(plan):
    return [step["name"] for step in plan if step["part"] == "main"]


def every_plan(level, limits):
    rung = missions.LADDER[missions.USUAL[level]]
    for goal, minutes in product(missions.WEEK, missions.SESSION_MINUTES):
        yield missions.as_json(missions.build_plan(goal, rung, minutes, limits, MONDAY)[1])
    for day in range(journey.LAST_DAY + 1):
        rung = missions.LADDER[missions.USUAL[journey.level_on(day, level)]]
        yield missions.as_json(journey.build_plan(day, rung, 10, limits)[1])


@pytest.mark.parametrize("level", missions.LEVEL_ORDER)
def test_no_time_always_leaves_four_minutes(level):
    for plan in every_plan(level, set()):
        short = missions.reshape(plan, "no_time", level, set())
        assert seconds(short) == missions.SHORT_MINUTES * 60
        assert [step["part"] for step in short] == ["warm-up", "main", "main", "main", "cool-down"]


@pytest.mark.parametrize("twist", PLACES)
@pytest.mark.parametrize("level", missions.LEVEL_ORDER)
def test_a_swap_keeps_the_length_and_respects_sore_places(twist, level):
    for limits in (set(), {"knee"}, {"back", "jump"}, {"shoulder", "wrist"}):
        for plan in every_plan(level, limits):
            changed = missions.reshape(plan, twist, level, limits)
            assert seconds(changed) == seconds(plan)
            for name in mains(changed):
                assert not limits.intersection(KNOWN[name].loads)
                assert KNOWN[name].place in PLACES[twist] or name in mains(plan)


def test_no_time_shrinks_todays_mission_and_the_mentor_says_so(asha, sarvam):
    before = board(asha)["mission"]
    assert before["twists"] == [] and before["minutes"] == 10
    assert excuse(asha, sarvam, "I have no time today", "no_time")["twist"] == "no_time"
    assert "down to 4 minutes" in sarvam.prompts[-1]
    mission = board(asha)["mission"]
    assert (mission["id"], mission["minutes"], mission["twists"]) == (before["id"], 4, ["no_time"])
    excuse(asha, sarvam, "Still no time", "no_time")
    assert board(asha)["mission"] == mission


def test_excuses_add_up_and_the_full_mission_can_come_back(asha, sarvam):
    before = board(asha)["mission"]
    excuse(asha, sarvam, "No gym near me", "no_equipment")
    excuse(asha, sarvam, "I have no time today", "no_time")
    mission = board(asha)["mission"]
    assert mission["minutes"] == 4 and mission["twists"] == ["no_equipment", "no_time"]
    restored = asha.post(f"/api/v1/missions/{mission['id']}/restore").json()["mission"]
    assert restored == before


@pytest.mark.parametrize("feeling", ["unwell", "emergency", "crisis"])
def test_pain_is_never_an_excuse_to_outsmart(asha, sarvam, feeling):
    before = board(asha)["mission"]
    scores = {"excuse": 0.95, "no_time": 0.9, feeling: 0.95}
    reply = say(asha, sarvam, "No time, and my knee hurts", **scores)
    assert reply["mode"] != "coach" and reply["twist"] is None
    # The rest day it earns stops later excuses from changing anything too.
    excuse(asha, sarvam, "I have no time today", "no_time")
    assert board(asha)["mission"] == before


def test_a_finished_mission_is_left_alone(asha, sarvam, clock):
    train(asha, clock)
    before = board(asha)["mission"]
    assert excuse(asha, sarvam, "No time", "no_time")["twist"] is None
    assert board(asha)["mission"] == before


def test_the_four_minute_mission_still_scores(asha, sarvam, clock):
    excuse(asha, sarvam, "No time", "no_time")
    train(asha, clock)
    body = board(asha)
    assert body["mission"]["completed"] and body["score"]["won_today"]
