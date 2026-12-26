"""What a gym has, what is busy there, and what stands in for it."""

from datetime import timedelta

import pytest

from levelup import gym
from levelup.gym import BY_NAME, LIFTS, STATIONS
from tests.conftest import MONDAY
from tests.test_gym import begin, interview, needs


def tick(client, *stations):
    answer = client.put("/api/v1/gym/stations", json={"stations": stations})
    assert answer.status_code == 200, answer.text
    return answer.json()


def busy(client, station, is_busy=True):
    answer = client.put(f"/api/v1/gym/stations/{station}/busy", json={"busy": is_busy})
    assert answer.status_code == 200, answer.text
    return answer.json()["stations"]["busy"]


def instead(client, name, free=True):
    params = {"instead_of": name, "free": free}
    return client.get("/api/v1/gym/exercises", params=params).json()


def planned(overview):
    return [BY_NAME[e["name"]] for day in overview["days"] for e in day["exercises"]]


def test_every_exercise_names_real_equipment():
    for lift in LIFTS:
        assert set(lift.stations) <= set(STATIONS), lift.name
        assert bool(lift.stations) == bool(lift.kit), lift.name
        assert lift.stations != ("machines",)


def test_a_swap_always_trains_the_same_muscle():
    for lift in LIFTS:
        for other in gym.options(lift, needs(), fair=True):
            assert other.muscle == lift.muscle, (lift.name, other.name)
            assert gym.match(lift, other) in ("move", "close")


def test_a_busy_bench_brings_the_chest_press_not_leg_day(asha):
    interview(asha)
    busy(asha, "bench")
    names = [one["name"] for one in instead(asha, "Dumbbell bench press")]
    assert names[0] == "Machine chest press"
    assert "Dumbbell floor press" in names
    assert "Barbell bench press" not in names  # It needs the same bench.
    one = instead(asha, "Dumbbell bench press")[0]
    assert one["match"] == "move" and one["how"] and one["sets"] and one["rest"]
    busy(asha, "chest_press")
    assert "Machine chest press" not in {o["name"] for o in instead(asha, "Dumbbell bench press")}


def test_a_harder_exercise_is_never_the_first_idea(asha):
    interview(asha, lifted="some")
    busy(asha, "dumbbells")
    names = [one["name"] for one in instead(asha, "Romanian deadlifts")]
    assert names.index("Glute bridges") < names.index("Barbell deadlifts")
    interview(asha, lifted="years")
    assert instead(asha, "Romanian deadlifts")[0]["name"] == "Barbell deadlifts"


def test_beginners_and_sore_shoulders_get_nothing_unsuitable(asha):
    interview(asha, lifted="never", limits=["shoulder"])
    busy(asha, "chest_press")
    for one in instead(asha, "Machine chest press"):
        lift = BY_NAME[one["name"]]
        assert not lift.hard and "shoulder" not in lift.loads


def test_the_plan_uses_only_what_the_gym_has(asha):
    interview(asha)
    fresh = tick(asha, "dumbbells", "cables")
    assert fresh["stations"] == {"there": ["dumbbells", "cables"], "busy": {}, "ticked": True}
    assert all(set(lift.stations) <= {"dumbbells", "cables"} for lift in planned(fresh))
    # And so does a plan that was changed by hand before the gym changed.
    plan = fresh["plan"]
    asha.put("/api/v1/gym/plan", json={"days": plan})
    changed = tick(asha, "bands")
    assert changed["edited"]
    assert all(set(lift.stations) <= {"bands"} for lift in planned(changed))


def test_a_gym_without_anything_still_gives_a_workout(asha):
    interview(asha)
    assert all(not lift.stations for lift in planned(tick(asha)))
    assert begin(asha)["exercises"]


def test_busy_is_forgotten_and_never_changes_the_plan(asha, clock):
    before = planned(interview(asha))
    assert list(busy(asha, "bench")) == ["bench"]
    assert planned(asha.get("/api/v1/gym").json()) == before
    assert busy(asha, "bench", False) == {}
    busy(asha, "bench")
    clock(MONDAY + timedelta(minutes=21))
    assert asha.get("/api/v1/gym").json()["stations"]["busy"] == {}
    assert "Barbell bench press" in {o["name"] for o in instead(asha, "Dumbbell bench press")}


def test_until_it_is_ticked_a_gym_has_everything_and_a_home_what_was_said(asha):
    assert interview(asha)["stations"]["there"] == list(STATIONS)
    tick(asha, "bands")
    # Training somewhere else now, so the old ticks say nothing.
    home = interview(asha, place="home", equipment=["dumbbells"])
    assert home["stations"] == {"there": ["dumbbells"], "busy": {}, "ticked": False}


@pytest.mark.parametrize("path", ["sauna", "machines"])
def test_unknown_equipment_is_refused(asha, path):
    interview(asha)
    assert asha.put(f"/api/v1/gym/stations/{path}/busy", json={"busy": True}).status_code == 422
    assert asha.put("/api/v1/gym/stations", json={"stations": [path]}).status_code == 422
