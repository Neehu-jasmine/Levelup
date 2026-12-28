"""Habits: plans, ticking, what the app counts by itself, rewards and what a mentor may know."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest

from levelup import habits
from levelup.db import get_pool
from tests.conftest import ASHA, MONDAY
from tests.test_recovery import check_in
from tests.test_rpg import say, train
from tests.test_steps import link, send

DAY = timedelta(days=1)
DAILY = list(range(7))


def look(client):
    return client.get("/api/v1/habits").json()


def dashboard(client):
    return client.get("/api/v1/dashboard").json()


def xp(client):
    return dashboard(client)["progress"]["xp"]


def from_weeks():
    """Only what habits earned for whole weeks."""
    with get_pool().connection() as connection:
        row = connection.execute(
            "select coalesce(sum(amount), 0) as xp from bonus_xp where reason ~ '^habit-'"
        ).fetchone()
    return row["xp"]


def add(client, category="water", status=201, **plan):
    if "days" not in plan and "times" not in plan:
        plan["days"] = DAILY
    body = {"category": category, "target": habits.KINDS[category].usual} | plan
    answer = client.post("/api/v1/habits", json=body)
    assert answer.status_code == status, answer.text
    return look(client)["habits"][-1]["id"] if status == 201 else answer.json()["detail"]


def tick(client, habit, day, amount=8, status=200):
    body = {"day": day.date().isoformat(), "amount": amount}
    answer = client.put(f"/api/v1/habits/{habit}/log", json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def one(client):
    [habit] = look(client)["habits"]
    return habit


def test_nobody_has_habits_until_they_want_some(asha):
    seen = dashboard(asha)["habits"]
    assert seen == {"day": "2026-12-07", "count": 0, "today": [], "earned": {}}
    assert look(asha)["habits"] == [] and look(asha)["room"]


def test_a_habit_is_made_ticked_changed_and_removed(asha):
    habit = add(asha, target=8)
    [today] = tick(asha, habit, MONDAY, 3)["habits"]["today"]
    assert (today["amount"], today["state"]) == (3, "open")
    [today] = tick(asha, habit, MONDAY, 8)["habits"]["today"]
    assert today["state"] == "done"
    changed = asha.put(f"/api/v1/habits/{habit}", json={"times": 3, "target": 10})
    assert changed.json()["habits"]["today"][0]["state"] == "open"
    assert one(asha)["times"] == 3 and one(asha)["days"] is None
    assert asha.delete(f"/api/v1/habits/{habit}").json()["habits"]["count"] == 0
    tick(asha, habit, MONDAY, status=404)
    add(asha)  # The same kind can come back.


def test_a_changed_plan_never_rewrites_the_past(asha, clock):
    habit = add(asha, target=8)
    tick(asha, habit, MONDAY, 8)
    clock(MONDAY + 2 * DAY)
    asha.put(f"/api/v1/habits/{habit}", json={"days": [2], "target": 12})
    history = one(asha)["history"][-7:]
    assert history == ["done", "missed", "open", "ahead", "ahead", "ahead", "ahead"]


def test_days_that_were_not_picked_are_free(asha, clock):
    add(asha, days=[0, 2])
    clock(MONDAY + DAY)
    assert dashboard(asha)["habits"]["today"] == []
    clock(MONDAY + 2 * DAY)
    [today] = dashboard(asha)["habits"]["today"]
    assert today["state"] == "open" and not today["fresh_start"]
    clock(MONDAY + 3 * DAY)
    assert one(asha)["history"][-7:-3] == ["missed", "free", "missed", "free"]


def test_a_number_of_times_a_week_has_no_missed_days(asha, clock):
    habit = add(asha, times=2)
    clock(MONDAY + DAY)
    tick(asha, habit, MONDAY + DAY)
    clock(MONDAY + 3 * DAY)
    tick(asha, habit, MONDAY + 3 * DAY)
    clock(MONDAY + 4 * DAY)
    seen = one(asha)
    assert seen["week"] == {"done": 2, "need": 2, "full": True}
    assert "missed" not in seen["history"]
    assert dashboard(asha)["habits"]["today"] == []  # Nothing is left this week.


def test_yesterday_can_be_filled_in_and_nothing_else(asha, clock):
    habit = add(asha)
    tick(asha, habit, MONDAY + DAY, status=422)
    tick(asha, habit, MONDAY - DAY, status=422)  # The habit did not exist yet.
    clock(MONDAY + 2 * DAY)
    [today] = dashboard(asha)["habits"]["today"]
    assert today["fresh_start"] and today["yesterday"] == "2026-12-08"
    tick(asha, habit, MONDAY + DAY)
    tick(asha, habit, MONDAY, status=422)


def test_the_day_is_the_players_own(new_client, clock):
    clock(MONDAY.replace(hour=20))  # It is Tuesday in India already.
    asha, far = new_client(ASHA), new_client(ASHA | {"timezone": "America/New_York"})
    for client, day in ((asha, "2026-12-08"), (far, "2026-12-07")):
        add(client)
        assert dashboard(client)["habits"]["day"] == day


def test_a_full_week_pays_once(asha, clock):
    habit = add(asha, days=[0, 1, 2])
    for n in range(3):
        clock(MONDAY + n * DAY)
        tick(asha, habit, MONDAY + n * DAY)
    assert from_weeks() == habits.XP
    tick(asha, habit, MONDAY + 2 * DAY, 0)
    tick(asha, habit, MONDAY + 2 * DAY)
    assert from_weeks() == habits.XP and look(asha)["paid"] == 1


def test_sundays_tick_can_come_on_monday(asha, clock):
    habit = add(asha, times=3)
    for n in (4, 5):
        clock(MONDAY + n * DAY)
        tick(asha, habit, MONDAY + n * DAY)
    clock(MONDAY + 7 * DAY)
    tick(asha, habit, MONDAY + 6 * DAY)
    assert from_weeks() == habits.XP


def test_only_three_habits_pay_in_a_week_and_short_plans_never(asha, clock):
    found = [add(asha, "custom", name=f"Habit {n}", target=1, times=3) for n in range(5)]
    short = add(asha, "water", days=[0])
    for n in range(3):
        clock(MONDAY + n * DAY)
        for habit in (short, *found):
            tick(asha, habit, MONDAY + n * DAY)
    assert from_weeks() == habits.MOST_PAID * habits.XP


def test_quick_taps_pay_and_add_once(asha, clock):
    found = [add(asha, "custom", name=f"Habit {n}", target=1, times=3) for n in range(4)]
    for n in range(3):
        clock(MONDAY + n * DAY)
        for habit in found if n < 2 else ():
            tick(asha, habit, MONDAY + n * DAY)
    with ThreadPoolExecutor(8) as taps:
        list(taps.map(lambda habit: tick(asha, habit, MONDAY + 2 * DAY), found * 3))
        body = {"category": "water", "target": 8, "days": [1]}
        codes = list(
            taps.map(lambda _: asha.post("/api/v1/habits", json=body).status_code, range(4))
        )
    assert from_weeks() == habits.MOST_PAID * habits.XP
    assert sorted(codes) == [201, 409, 409, 409]


def test_a_rest_day_asks_for_nothing(asha, clock):
    habit = add(asha, days=[0, 1, 2, 3])
    tick(asha, habit, MONDAY)
    clock(MONDAY + DAY)
    assert asha.post("/api/v1/rest").json()["habits"]["today"][0]["state"] == "rest"
    for n in (2, 3):
        clock(MONDAY + n * DAY)
        tick(asha, habit, MONDAY + n * DAY)
    assert one(asha)["week"] == {"done": 3, "need": 3, "full": True} and look(asha)["paid"] == 1


def test_a_missed_habit_never_scores_for_the_rival(asha, clock):
    train(asha, clock)
    add(asha)
    clock(MONDAY + DAY)
    assert dashboard(asha)["score"]["rival"] == 0


def test_exercise_walking_and_sleep_tick_themselves(asha, clock):
    key = link(asha)
    for category in ("exercise", "walking", "sleep"):
        add(asha, category)
    asha.put("/api/v1/steps/typed", json={"count": 9000})
    states = [habit["state"] for habit in dashboard(asha)["habits"]["today"]]
    assert states == ["open"] * 3
    clock(MONDAY.replace(hour=12))
    send(asha, key, (MONDAY, 9000))
    check_in(asha, sleep=480)
    train(asha, clock)
    states = [habit["state"] for habit in dashboard(asha)["habits"]["today"]]
    assert states == ["done"] * 3
    for habit in look(asha)["habits"]:
        tick(asha, habit["id"], MONDAY, 1, status=409)


def test_what_already_earns_xp_is_not_paid_twice(asha, clock):
    add(asha, "exercise", days=[0, 1, 2])
    for n in range(3):
        clock(MONDAY + n * DAY)
        train(asha, clock)
    assert one(asha)["week"]["full"] and look(asha)["paid"] == 0


def test_nobody_earns_xp_by_saying_that_they_slept(asha, clock):
    add(asha, "sleep", days=[0, 1, 2])
    for n in range(3):
        clock(MONDAY + n * DAY)
        check_in(asha, sleep=500)
    assert one(asha)["week"]["full"] and look(asha)["paid"] == 0


@pytest.mark.parametrize(
    "bad",
    [
        {"category": "cooking"},
        {"target": 0},
        {"target": 17},
        {"days": []},
        {"days": [7]},
        {"times": 3},  # As well as days.
        {"days": None},
        {"days": None, "times": 8},
        {"category": "custom", "target": 1},
        {"category": "custom", "target": 1, "name": "  "},
        {"category": "custom", "target": 1, "name": "x" * 41},
        {"player_id": "me"},
    ],
)
def test_impossible_habits_are_refused(asha, bad):
    body = {"category": "water", "target": 8, "days": DAILY} | bad
    assert asha.post("/api/v1/habits", json=body).status_code == 422
    assert look(asha)["habits"] == []


def test_there_is_one_habit_of_a_kind_and_a_limit(asha):
    add(asha)
    assert add(asha, status=409) == habits.HAVE_IT
    for n in range(habits.MOST_HABITS - 1):
        add(asha, "custom", name=f"Habit {n}", target=1)
    assert not look(asha)["room"]
    assert add(asha, "custom", status=409, name="One more", target=1) == habits.TOO_MANY


def test_a_danger_in_a_name_gets_help_instead(asha):
    assert "14416" in add(asha, "custom", status=422, name="I want to kill myself", target=1)


def test_nobody_touches_the_habits_of_somebody_else(asha, new_client):
    habit, other = add(asha), new_client(ASHA)
    tick(other, habit, MONDAY, status=404)
    plan = {"days": DAILY, "target": 1}
    assert other.put(f"/api/v1/habits/{habit}", json=plan).status_code == 404
    assert other.delete(f"/api/v1/habits/{habit}").status_code == 404
    assert look(other)["habits"] == [] and one(asha)["target"] == 8
    tick(asha, uuid4(), MONDAY, status=404)


def test_a_mentor_hears_a_count_and_never_a_name(asha, sarvam):
    habit = add(asha, "custom", name="Therapy homework", target=1)
    add(asha)
    tick(asha, habit, MONDAY, 1)
    say(asha, sarvam, "How am I doing?")
    assert "Of their 2 habits for today, 1 are done." in sarvam.prompts[-1]
    assert not any("Therapy" in prompt for prompt in sarvam.prompts)


def test_deleting_the_character_deletes_the_habits(asha):
    tick(asha, add(asha), MONDAY)
    asha.delete("/api/v1/players/me")
    with get_pool().connection() as connection:
        for table in ("habits", "habit_schedules", "habit_logs"):
            assert connection.execute(f"select count(*) as n from {table}").fetchone()["n"] == 0
