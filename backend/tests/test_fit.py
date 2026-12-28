"""The next mission follows from how hard the last one felt."""

from datetime import timedelta

import pytest

from levelup import fit, missions
from levelup.fit import Last
from tests.conftest import ASHA, MONDAY

TOP = len(missions.LADDER) - 1


def last(rung=2, effort=3, *, eased=False, full=True, hurt=False):
    return Last(rung, effort, eased, full, hurt)


@pytest.mark.parametrize(
    ("before", "start", "own", "returning", "wanted"),
    [
        (None, 4, 4, False, 4),
        (last(effort=1), 2, 2, False, 4),
        (last(effort=2), 2, 2, False, 3),
        (last(effort=3), 2, 2, False, 2),
        (last(effort=4), 2, 2, False, 2),
        (last(effort=5), 2, 2, False, 1),
        (last(rung=0, effort=5), 2, 2, False, 0),
        (last(rung=TOP, effort=1), 5, 5, False, TOP),
        # Pain, half a mission or a short one is never a reason for more.
        (last(effort=1, hurt=True), 2, 2, False, 2),
        (last(effort=1, full=False), 2, 2, False, 2),
        (last(effort=5, hurt=True, full=False), 2, 2, False, 1),
        # The gentle first days of somebody fit: easy leads back to their own level, no further.
        (last(effort=1, eased=True), 2, 5, False, 4),
        (last(effort=2, eased=True), 5, 5, False, 5),
        (last(effort=5, eased=True), 5, 5, False, 1),
        # The way back after a break is never harder than planned, but can be easier.
        (last(rung=5, effort=1), 2, 5, True, 2),
        (last(rung=1, effort=5), 2, 5, True, 0),
    ],
)
def test_the_rung_that_follows(before, start, own, returning, wanted):
    assert fit.next_rung(before, start, own, TOP, returning) == wanted


def test_every_rung_is_harder_than_the_one_below_and_lasts_a_minute():
    for ladder in (missions.LADDER, missions.STRETCH_LADDER):
        assert all(rung.work + rung.rest == missions.ROUND_SECONDS for rung in ladder)
        for low, high in zip(ladder, ladder[1:], strict=False):
            assert low.work < high.work
            assert missions.LEVEL_ORDER.index(low.level) <= missions.LEVEL_ORDER.index(high.level)


def board(client):
    return client.get("/api/v1/dashboard").json()


def train(client, clock, day, effort, *, share=1.0, hurt=False):
    """Does the whole mission of one day, and says how hard it was."""
    clock(MONDAY + timedelta(days=day))
    mission = board(client)["mission"]
    path = f"/api/v1/missions/{mission['id']}"
    seconds = int(mission["minutes"] * 60 * share)
    client.post(f"{path}/start")
    clock(MONDAY + timedelta(days=day, seconds=seconds))
    steps = list(range(int(len(mission["timeline"]) * share)))
    done = {"active_seconds": seconds, "effort": effort, "finished_steps": steps, "hurt": hurt}
    return client.post(f"{path}/complete", json=done).json()


def rounds(mission):
    """How long the work and the rest are in the rounds that are not stretches."""
    stretches = {e.name for e in missions.EXERCISES if e.category == "mobility"}
    return {
        (s["seconds"], s["rest"])
        for s in mission["timeline"]
        if s["part"] == "main" and s["name"] not in stretches
    }


def test_easy_makes_the_next_mission_harder_in_the_same_time(asha, clock):
    done = train(asha, clock, 0, 2)["mission"]
    assert rounds(done) == {(30, 30)} and done["fit"]["next"] == "harder"
    clock(MONDAY + timedelta(days=1))
    after = board(asha)["mission"]
    assert rounds(after) == {(35, 25)} and after["minutes"] == done["minutes"]
    assert after["fit"] == {"why": "easy", "next": None, "stretch": False, "work": 35, "rest": 25}


def test_too_hard_makes_the_next_mission_easier(asha, clock):
    done = train(asha, clock, 0, 5)["mission"]
    assert done["fit"]["next"] == "easier"
    clock(MONDAY + timedelta(days=1))
    after = board(asha)["mission"]
    assert rounds(after) == {(25, 35)} and after["fit"]["why"] == "hard"


@pytest.mark.parametrize("effort", [3, 4])
def test_a_good_rating_changes_nothing(asha, clock, effort):
    assert train(asha, clock, 0, effort)["mission"]["fit"]["next"] is None
    clock(MONDAY + timedelta(days=1))
    after = board(asha)["mission"]
    assert rounds(after) == {(30, 30)} and after["fit"]["why"] is None


def test_easy_after_pain_changes_nothing(asha, clock):
    assert train(asha, clock, 0, 1, hurt=True)["mission"]["fit"]["next"] is None
    clock(MONDAY + timedelta(days=1))
    assert rounds(board(asha)["mission"]) == {(30, 30)}


def test_harder_moves_never_break_a_limit(asha, clock):
    knee = {e.name for e in missions.EXERCISES if "knee" in e.loads}
    for day in range(8):
        done = train(asha, clock, day, 1)["mission"]
        assert not knee & {step["name"] for step in done["timeline"]}
    assert max(work for work, _ in rounds(train(asha, clock, 9, 1)["mission"])) == 50


def test_a_stretch_that_felt_easy_only_changes_stretches(asha, clock):
    for day in range(4):
        train(asha, clock, day, 3)
    # Friday is stamina, Saturday and Sunday are stretching, Monday is stamina again.
    train(asha, clock, 4, 3)
    done = train(asha, clock, 5, 2)["mission"]
    assert done["category"] == "mobility" and done["fit"]["stretch"]
    clock(MONDAY + timedelta(days=6))
    sunday = board(asha)["mission"]
    assert {(s["seconds"], s["rest"]) for s in sunday["timeline"] if s["part"] == "main"} == {
        (50, 10)
    }
    clock(MONDAY + timedelta(days=7))
    monday = board(asha)["mission"]
    assert monday["category"] == "stamina" and rounds(monday) == {(30, 30)}


def test_low_recovery_still_halves_a_harder_mission_and_its_rating_asks_for_no_more(asha, clock):
    train(asha, clock, 0, 2)
    clock(MONDAY + timedelta(days=1))
    full = board(asha)["mission"]
    asha.put("/api/v1/recovery", json={"sleep_minutes": None, "fatigue": 4, "sore": {}})
    halved = board(asha)["mission"]
    assert halved["twists"] == ["easy"] and len(halved["timeline"]) < len(full["timeline"])
    assert train(asha, clock, 1, 1)["mission"]["fit"]["next"] is None
    clock(MONDAY + timedelta(days=2))
    after = board(asha)["mission"]
    assert rounds(after) == {(35, 25)} and after["fit"]["why"] is None


def test_a_new_level_starts_afresh(asha, clock):
    train(asha, clock, 0, 5)
    clock(MONDAY + timedelta(days=1))
    keys = ("language", "roast_level", "goal", "session_minutes", "limits")
    new = {key: ASHA[key] for key in keys} | {"fitness_level": "regular", "dream": ""}
    answer = asha.put("/api/v1/players/me", json=new | {"training_days": [0, 1, 2]})
    assert answer.status_code == 200
    mission = answer.json()["mission"]
    assert mission["fit"]["why"] is None and rounds(mission) == {(30, 30)}  # Day 1 of the journey


def test_a_break_comes_back_gently_whatever_the_rating_was(asha, clock):
    train(asha, clock, 0, 1)
    clock(MONDAY + timedelta(days=9))
    mission = board(asha)["mission"]
    assert rounds(mission) == {(30, 30)} and mission["fit"]["why"] is None
