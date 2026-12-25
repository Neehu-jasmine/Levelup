"""Fitness profiles, gym plans, logged workouts, records and what adapts to them."""

from datetime import timedelta
from itertools import combinations, product
from typing import get_args

import pytest

from levelup import gym, players
from levelup.gym import BY_NAME, Needs
from levelup.missions import Area
from tests.conftest import CALM, MONDAY
from tests.test_api import events

PROFILE = {
    "age": 24,
    "weight_kg": 62.5,
    "focus": "muscle",
    "lifted": "some",
    "place": "gym",
    "equipment": [],
    "targets": ["chest"],
    "split": "push_pull_legs",
    "minutes": 45,
    "training_days": [0, 1, 2, 3, 4],
    "limits": [],
}


def needs(**changes):
    base = {
        "age": 24, "focus": "muscle", "lifted": "some", "place": "gym",
        "equipment": frozenset(), "targets": frozenset(), "split": "auto", "minutes": 45,
        "days_a_week": 4, "limits": frozenset(),
    }  # fmt: skip
    return Needs(**base | changes)


def interview(client, **changes):
    answer = client.put("/api/v1/gym/profile", json=PROFILE | changes)
    assert answer.status_code == 200, answer.text
    return answer.json()


def begin(client, day="push"):
    answer = client.post("/api/v1/workouts", json={"day": day})
    assert answer.status_code == 200, answer.text
    return answer.json()["open"]


def log(client, workout, name, number=1, reps=8, weight=20.0):
    path = f"/api/v1/workouts/{workout['id']}/sets/{name}/{number}"
    return client.put(path, json={"reps": reps, "weight": weight})


def lift(client, clock, moment, *, day="push", share=1.0, effort=3, top=True, weight=None):
    """Does a whole day of the plan, or the first part of it, in 40 minutes."""
    clock(moment)
    workout = begin(client, day)
    planned = [(e, n) for e in workout["exercises"] for n in range(1, e["sets"] + 1)]
    for exercise, number in planned[: round(len(planned) * share)]:
        reps = exercise["high"] if top else exercise["low"]
        kilos = exercise["weight"] if weight is None else weight
        assert log(client, workout, exercise["name"], number, reps, kilos).status_code == 204
    clock(moment + timedelta(minutes=40))
    answer = client.post(f"/api/v1/workouts/{workout['id']}/finish", json={"effort": effort})
    assert answer.status_code == 200, answer.text
    return answer.json()


def overview(client):
    return client.get("/api/v1/gym").json()


def day_of(body, key="push"):
    return next(day for day in body["days"] if day["key"] == key)["exercises"]


# Building a plan

LIMITS = [frozenset(some) for size in range(3) for some in combinations(get_args(Area), size)]
KITS = [frozenset(), frozenset({"dumbbells"}), frozenset({"bands"}), frozenset(gym.KITS)]


@pytest.mark.parametrize("focus", get_args(gym.Focus))
@pytest.mark.parametrize("lifted", get_args(gym.Lifted))
def test_every_plan_is_safe_possible_and_fits_the_time(focus, lifted):
    everything = [*LIMITS, frozenset(get_args(Area))]
    for limits, kit, minutes in product(everything, KITS, gym.GYM_MINUTES):
        for split in get_args(gym.SplitName):
            who = needs(
                focus=focus, lifted=lifted, limits=limits, equipment=kit, place="home",
                minutes=minutes, split=split,
            )  # fmt: skip
            for day in gym.build(who):
                names = [exercise["name"] for exercise in day["exercises"]]
                assert names and len(set(names)) == len(names)
                for name in names:
                    assert set(BY_NAME[name].kit) <= kit
                    assert not limits & set(BY_NAME[name].loads)
                    assert not (BY_NAME[name].hard and lifted == "never")
                assert gym.minutes(day["exercises"]) <= minutes + 5


def test_the_split_follows_the_week_and_the_experience():
    assert gym.choose_split(needs(days_a_week=3)) == "full_body"
    assert gym.choose_split(needs(days_a_week=4)) == "upper_lower"
    assert gym.choose_split(needs(days_a_week=5)) == "push_pull_legs"
    assert gym.choose_split(needs(days_a_week=5, lifted="never")) == "full_body"
    assert gym.choose_split(needs(days_a_week=2, split="push_pull_legs")) == "push_pull_legs"


def test_goals_give_different_work():
    def first(focus, **more):
        return gym.build(needs(focus=focus, lifted="years", **more))[0]["exercises"][0]

    assert first("strength")["high"] < first("muscle")["high"] < first("endurance")["high"]
    assert first("strength")["rest"] > first("endurance")["rest"]


def test_teenagers_and_new_lifters_never_get_heavy_low_repetition_work():
    for who in (needs(age=15, focus="strength"), needs(lifted="never", focus="strength")):
        for day in gym.build(who):
            assert all(e["low"] >= 8 for e in day["exercises"])
            assert not any(BY_NAME[e["name"]].hard for e in day["exercises"])


def test_target_muscles_get_an_extra_set():
    plain = gym.dose(BY_NAME["Dumbbell bench press"], needs())
    more = gym.dose(BY_NAME["Dumbbell bench press"], needs(targets=frozenset({"chest"})))
    assert more["sets"] == plain["sets"] + 1


# Adapting

PRESS = {"name": "Dumbbell bench press", "sets": 3, "low": 8, "high": 12, "rest": 90}


def session(*sets, effort=3):
    return {"sets": list(sets), "effort": effort}


@pytest.mark.parametrize(
    ("past", "away", "tired", "weight", "why"),
    [
        ([], 0, False, 6, "first"),
        ([session((12, 10), (12, 10), (12, 10))], 2, False, 12, "up"),
        ([session((12, 10), (10, 10), (9, 10))], 2, False, 10, "same"),
        ([session((12, 10), (12, 10))], 2, False, 10, "same"),
        ([session((5, 20), (5, 20), (4, 20))] * 2, 2, False, 18, "down"),
        ([session((12, 10), (12, 10), (12, 10))], 20, False, 8, "back"),
        ([session((12, 20), (12, 20), (12, 20))], 20, False, 18, "back"),
        ([session((12, 10), (12, 10), (12, 10), effort=5)], 2, False, 10, "recover"),
        ([session((12, 10), (12, 10), (12, 10))], 1, True, 10, "recover"),
    ],
)
def test_the_next_weight_follows_what_really_happened(past, away, tired, weight, why):
    found = gym.suggest(PRESS, past, days_away=away, tired=tired)
    assert (found["weight"], found["why"]) == (weight, why)


def test_exercises_without_weight_grow_in_repetitions():
    push_ups = {"name": "Push-ups", "sets": 2, "low": 8, "high": 12, "rest": 60}
    found = gym.suggest(push_ups, [session((12, 0), (12, 0))], days_away=2, tired=False)
    assert (found["low"], found["high"], found["weight"]) == (10, 14, 0)


# The profile


def test_nothing_is_planned_before_the_interview(asha):
    assert overview(asha) == {"profile": None}
    assert asha.post("/api/v1/workouts", json={"day": "push"}).status_code == 409


def test_the_interview_makes_a_plan_and_keeps_the_answers(asha):
    body = interview(asha)
    assert body["profile"]["age"] == 24 and body["profile"]["weight_kg"] == 62.5
    assert [day["key"] for day in body["days"]] == ["push", "pull", "legs"]
    first = body["days"][0]["exercises"][0]
    assert first["how"] and first["muscle"] == "chest" and first["why"] == "first"
    player = asha.get("/api/v1/dashboard").json()["player"]
    assert player["training_days"] == [0, 1, 2, 3, 4] and player["limits"] == []


@pytest.mark.parametrize(
    "wrong", [{"age": 12}, {"age": 15}, {"training_days": [1]}, {"focus": "abs"}, {"minutes": 5}]
)
def test_answers_that_cannot_be_right_are_refused(asha, wrong):
    assert asha.put("/api/v1/gym/profile", json=PROFILE | wrong).status_code == 422


def test_fat_loss_is_not_offered_to_teenagers(client, clock):
    from tests.conftest import ASHA

    client.post("/api/v1/players", json=ASHA | {"age_band": "teen", "roast_level": 2})
    teen = PROFILE | {"age": 15}
    refused = client.put("/api/v1/gym/profile", json=teen | {"focus": "fat_loss"})
    assert refused.status_code == 422 and "under 18" in refused.json()["detail"]
    assert client.put("/api/v1/gym/profile", json=teen).status_code == 200


def test_a_sore_place_added_later_changes_the_workout(asha):
    interview(asha)
    interview_limits = {**PROFILE, "limits": ["knee"]}
    body = asha.put("/api/v1/gym/profile", json=interview_limits).json()
    assert all("knee" not in BY_NAME[e["name"]].loads for e in day_of(body, "legs"))


# Changing the plan


def test_a_plan_can_be_changed_and_put_back(asha):
    body = interview(asha)
    mine = [{"key": "arms", "name": "Arm day", "exercises": [
        {"name": "Dumbbell curls", "sets": 4, "low": 10, "high": 12, "rest": 60}]}]  # fmt: skip
    changed = asha.put("/api/v1/gym/plan", json={"days": mine}).json()
    assert changed["edited"] and [day["name"] for day in changed["days"]] == ["Arm day"]
    assert asha.delete("/api/v1/gym/plan").json()["plan"] == body["plan"]


def test_a_changed_plan_cannot_hurt(asha):
    interview(asha, limits=["knee"])
    day = {"key": "legs", "name": "Legs", "exercises": [
        {"name": "Leg press", "sets": 3, "low": 8, "high": 12, "rest": 90}]}  # fmt: skip
    refused = asha.put("/api/v1/gym/plan", json={"days": [day]})
    assert refused.status_code == 422 and "sore" in refused.json()["detail"]
    day["exercises"][0]["name"] = "Knee explosions"
    assert asha.put("/api/v1/gym/plan", json={"days": [day]}).status_code == 422


def test_swaps_are_safe_and_possible(asha):
    interview(asha, limits=["shoulder"], place="home", equipment=["dumbbells"])
    found = asha.get("/api/v1/gym/exercises", params={"instead_of": "Push-ups"}).json()
    assert found
    for exercise in found:
        known = BY_NAME[exercise["name"]]
        assert "shoulder" not in known.loads and set(known.kit) <= {"dumbbells"}


# Doing a workout


def test_a_finished_workout_scores_pays_and_moves_the_plan_on(asha, clock):
    interview(asha)
    before = asha.get("/api/v1/dashboard").json()
    done = lift(asha, clock, MONDAY)
    after = done["dashboard"]
    assert done["summary"]["sets"] == done["summary"]["planned_sets"]
    assert after["progress"]["xp"] > before["progress"]["xp"] + done["summary"]["xp"] - 1
    assert after["score"]["you"] == 1 and after["score"]["won_today"]
    body = overview(asha)
    assert body["days"][body["next"]]["key"] == "pull" and body["done_today"] == "Push"
    assert body["log"]["total"] == 1 and body["open"] is None


def test_weights_go_up_after_a_perfect_session(asha, clock):
    first = day_of(interview(asha))[0]
    lift(asha, clock, MONDAY)
    clock(MONDAY + timedelta(days=3))
    now = day_of(overview(asha))[0]
    assert now["weight"] == first["weight"] + first["step"] and now["why"] == "up"


def test_a_record_needs_an_earlier_time_to_beat(asha, clock):
    interview(asha)
    assert lift(asha, clock, MONDAY)["summary"]["records"] == []
    second = lift(asha, clock, MONDAY + timedelta(days=3))["summary"]
    assert second["records"]
    third = lift(asha, clock, MONDAY + timedelta(days=6), weight=1)["summary"]
    assert "Dumbbell bench press" not in third["records"]


def test_only_one_workout_a_day_is_paid(asha, clock):
    interview(asha)
    first = lift(asha, clock, MONDAY)
    again = lift(asha, clock, MONDAY + timedelta(hours=2), day="pull")
    assert again["summary"]["already_paid"] and again["summary"]["xp"] == 0
    assert again["dashboard"]["progress"]["xp"] == first["dashboard"]["progress"]["xp"]


def test_finishing_twice_pays_once(asha, clock):
    interview(asha)
    workout = begin(asha)
    log(asha, workout, workout["exercises"][0]["name"])
    clock(MONDAY + timedelta(minutes=5))
    path = f"/api/v1/workouts/{workout['id']}/finish"
    assert asha.post(path, json={"effort": 3}).status_code == 200
    assert asha.post(path, json={"effort": 3}).status_code == 409


def test_typing_in_a_whole_workout_at_once_earns_nothing(asha, clock):
    interview(asha)
    workout = begin(asha)
    for exercise in workout["exercises"]:
        for number in range(1, exercise["sets"] + 1):
            log(asha, workout, exercise["name"], number)
    clock(MONDAY + timedelta(seconds=30))
    path = f"/api/v1/workouts/{workout['id']}/finish"
    done = asha.post(path, json={"effort": 1}).json()
    assert done["summary"]["too_fast"] and done["summary"]["xp"] == 0
    assert not done["dashboard"]["score"]["won_today"]


def test_part_of_a_workout_earns_part_of_the_xp_and_under_half_is_a_draw(asha, clock):
    interview(asha)
    part = lift(asha, clock, MONDAY, share=0.3)
    assert 0 < part["summary"]["xp"] < 60
    assert part["dashboard"]["score"]["you"] == 0


def test_a_set_can_be_corrected_and_taken_back(asha):
    interview(asha)
    workout = begin(asha)
    name = workout["exercises"][0]["name"]
    log(asha, workout, name, 1, 8, 20)
    log(asha, workout, name, 1, 9, 22.5)
    assert overview(asha)["open"]["sets"] == [
        {"exercise": name, "number": 1, "reps": 9, "weight_kg": 22.5}
    ]
    asha.delete(f"/api/v1/workouts/{workout['id']}/sets/{name}/1")
    assert overview(asha)["open"]["sets"] == []
    path = f"/api/v1/workouts/{workout['id']}/finish"
    assert asha.post(path, json={"effort": 3}).status_code == 409


@pytest.mark.parametrize(
    "bad", [{"reps": 0}, {"reps": 5, "weight": 900}, {"reps": 5, "weight": -1}]
)
def test_impossible_sets_are_refused(asha, bad):
    interview(asha)
    workout = begin(asha)
    path = f"/api/v1/workouts/{workout['id']}/sets/{workout['exercises'][0]['name']}/1"
    assert asha.put(path, json=bad).status_code == 422


def test_an_exercise_can_be_traded_in_the_middle(asha):
    interview(asha)
    workout = begin(asha)
    old = workout["exercises"][0]["name"]
    path = f"/api/v1/workouts/{workout['id']}/swap"
    body = asha.post(path, json={"old": old, "new": "Machine chest press"}).json()
    assert body["open"]["exercises"][0]["name"] == "Machine chest press"


def test_a_workout_left_open_overnight_ends_with_what_was_logged(asha, clock):
    interview(asha)
    workout = begin(asha)
    clock(MONDAY + timedelta(minutes=6))
    log(asha, workout, workout["exercises"][0]["name"])
    clock(MONDAY + timedelta(days=1))
    begin(asha, "pull")
    past = overview(asha)["log"]["workouts"]
    assert len(past) == 1 and past[0]["minutes"] == 6


def test_nobody_else_can_touch_a_workout(asha, clock):
    from tests.conftest import ASHA

    interview(asha)
    workout = begin(asha)
    asha.cookies.clear()
    asha.post("/api/v1/players", json=ASHA)
    assert log(asha, workout, workout["exercises"][0]["name"]).status_code == 409
    path = f"/api/v1/workouts/{workout['id']}/finish"
    assert asha.post(path, json={"effort": 3}).status_code == 409


# Rest, streaks and the mentor


def test_no_workout_starts_on_a_day_of_pain(asha, sarvam):
    interview(asha)
    sarvam.message_scores = {**CALM, "unwell": 0.95}
    events(asha.post("/api/v1/companion/text", json={"text": "my knee hurts"}))
    refused = asha.post("/api/v1/workouts", json={"day": "push"})
    assert refused.status_code == 409 and "resting" in refused.json()["detail"]
    assert overview(asha)["resting"]


def test_a_gym_day_keeps_the_streak_and_a_day_with_both_counts_once(asha, clock):
    from tests.test_journey import train

    interview(asha)
    lift(asha, clock, MONDAY)
    train(asha, clock)
    lift(asha, clock, MONDAY + timedelta(days=1), day="pull")
    stats = asha.get("/api/v1/stats").json()
    assert stats["streak"] == 2 and stats["missions"] == 3 and stats["kinds"]["gym"] == 80
    body = asha.get("/api/v1/dashboard").json()
    assert body["score"]["you"] == 2
    week = next(c for c in body["challenges"] if c["kind"] == "week_days")
    assert week["done"] == 2


def test_planned_days_off_never_break_a_gym_streak(asha, clock):
    interview(asha, training_days=[0, 2])
    lift(asha, clock, MONDAY)
    lift(asha, clock, MONDAY + timedelta(days=2), day="pull")
    clock(MONDAY + timedelta(days=5))
    assert asha.get("/api/v1/stats").json()["streak"] == 2


def test_the_mentor_knows_the_gym_plan_and_the_unfinished_sets(asha, clock, sarvam):
    interview(asha)
    lift(asha, clock, MONDAY, share=0.6)
    clock(MONDAY + timedelta(days=3))
    sarvam.message_scores = {**CALM, "asks": 0.95}
    events(asha.post("/api/v1/companion/text", json={"text": "how am I doing"}))
    prompt = sarvam.prompts[-1]
    assert "Their next gym workout is Pull" in prompt
    assert "Their last gym workout was 3 days ago" in prompt
    assert "In the last one they did" in prompt


def test_progress_is_counted_from_logged_sets(asha, clock):
    interview(asha)
    lift(asha, clock, MONDAY)
    lift(asha, clock, MONDAY + timedelta(days=3))
    found = overview(asha)["log"]
    press = next(item for item in found["lifts"] if item["name"] == "Dumbbell bench press")
    assert [point["weight"] for point in press["points"]] == [6, 8]
    assert found["weeks"][-1]["days"] == 2 and found["weeks"][-1]["volume"] > 0
    assert next(m for m in found["muscles"] if m["muscle"] == "chest")["sets"] > 0
    assert players.now().date().isoformat() == found["records"][0]["date"]


# What the mentor says about it


def talk(client):
    return dict(events(client.post("/api/v1/companion/gym")))


def test_the_mentor_admits_defeat_after_every_set(asha, clock, sarvam):
    interview(asha)
    lift(asha, clock, MONDAY)
    assert talk(asha)["reply"]["text"]
    assert "Admit defeat" in sarvam.prompts[-1]


def test_the_mentor_roasts_the_sets_left_behind(asha, clock, sarvam):
    interview(asha)
    lift(asha, clock, MONDAY, share=0.6)
    talk(asha)
    assert "roast the sets they left behind" in sarvam.prompts[-1]
    assert "Never joke about how much weight" in sarvam.prompts[-1]


def test_stopping_because_it_was_too_hard_is_never_roasted(asha, clock, sarvam):
    interview(asha)
    lift(asha, clock, MONDAY, share=0.6, effort=5)
    talk(asha)
    assert "Do not roast" in sarvam.prompts[-1] and "without mercy" not in sarvam.prompts[-1]


def test_skipped_gym_days_are_counted_and_roasted(asha, clock, sarvam):
    interview(asha)
    clock(MONDAY + timedelta(days=3))
    talk(asha)
    assert "They skipped 3 planned training days" in sarvam.prompts[-1]


def test_a_new_plan_and_a_day_off_are_not_skipping(asha, clock, sarvam):
    interview(asha)
    talk(asha)
    assert "have not failed at anything yet" in sarvam.prompts[-1]
    interview(asha, training_days=[1, 3])
    talk(asha)
    assert "rest is part of the plan" in sarvam.prompts[-1]


def test_stopping_because_of_pain_means_rest_and_no_jokes(asha, clock):
    interview(asha)
    workout = begin(asha)
    clock(MONDAY + timedelta(minutes=5))
    path = f"/api/v1/workouts/{workout['id']}/finish"
    body = asha.post(path, json={"effort": 5, "hurt": True}).json()
    assert body["summary"] is None and body["dashboard"]["score"]["resting_today"]
    assert asha.post("/api/v1/companion/gym").status_code == 409


def test_a_line_with_an_invented_number_is_not_spoken(asha, sarvam):
    interview(asha)
    sarvam.lines = ["You skipped 97 sets."]
    assert "error" in talk(asha)
