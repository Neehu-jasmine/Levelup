"""Habits as daily quests: difficulty, XP for a day, the calendar, details and their reminders."""

import json

import pytest

from levelup import habits, reminders
from levelup.db import get_pool
from tests.conftest import MONDAY
from tests.test_achievements import mine
from tests.test_habits import DAY, add, dashboard, look, one, tick, xp
from tests.test_reminders import at, turn_on


def three(client):
    """A full day: 3 XP, 5 XP and 5 XP, and 5 more for all of them."""
    return [
        (add(client, "custom", name="Read"), 1),
        (add(client, "water"), 8),
        (add(client, "stretching"), 5),
    ]


def month(client, name="2026-12", status=200):
    answer = client.get(f"/api/v1/habits/calendar/{name}")
    assert answer.status_code == status, answer.text
    return answer.json()


def on(client, day):
    return month(client)["days"][day - 1]


@pytest.mark.parametrize(
    ("category", "target", "difficulty", "worth"),
    [
        ("water", 5, "easy", 3),
        ("water", 6, "medium", 5),
        ("water", 16, "medium", 5),
        ("stretching", 1, "easy", 3),
        ("meditation", 15, "hard", 8),
        ("walking", 8000, "hard", 0),
        ("sleep", 480, "medium", 0),
        ("exercise", 1, "hard", 0),
    ],
)
def test_the_app_sets_difficulty_and_xp(asha, category, target, difficulty, worth):
    add(asha, category, target=target)
    assert (one(asha)["difficulty"], one(asha)["xp"]) == (difficulty, worth)


def test_nobody_can_name_their_own_xp(asha):
    body = {"category": "water", "target": 8, "days": [0], "xp": 5000}
    assert asha.post("/api/v1/habits", json=body).status_code == 422


def test_a_quest_pays_once_and_gives_back_what_was_taken_back(asha):
    habit = add(asha)
    for _ in range(3):
        earned = tick(asha, habit, MONDAY)["habits"]["earned"]
    assert earned == {f"2026-12-07-{habit}": 5} and xp(asha) == 5
    tick(asha, habit, MONDAY, 3)
    assert xp(asha) == 0
    tick(asha, habit, MONDAY)
    assert xp(asha) == 5


def test_a_complete_day_pays_a_little_more(asha):
    quests = three(asha)
    for habit, amount in quests[:2]:
        tick(asha, habit, MONDAY, amount)
    assert xp(asha) == 8
    tick(asha, quests[2][0], MONDAY, 5)
    assert xp(asha) == 18
    late = add(asha, "meditation", target=15)  # A new quest takes nothing away.
    assert xp(asha) == 18
    # Three quests a day pay, and the best three count.
    tick(asha, late, MONDAY, 15)
    assert xp(asha) == 8 + 5 + 5 + 5


def test_two_quests_are_no_complete_day_and_sleep_never_helps(asha):
    for habit, amount in three(asha)[:2]:
        tick(asha, habit, MONDAY, amount)
    add(asha, "sleep")
    asha.put("/api/v1/recovery", json={"fatigue": 1, "sleep_minutes": 500, "sore": {}})
    assert xp(asha) == 8


def test_old_days_keep_their_xp(asha, clock):
    habit = add(asha)
    tick(asha, habit, MONDAY)
    clock(MONDAY + 3 * DAY)
    tick(asha, habit, MONDAY + 3 * DAY)
    asha.delete(f"/api/v1/habits/{habit}")
    assert xp(asha) == 10
    assert on(asha, 7)["xp"] == 5


def test_complete_days_unlock_a_card(asha, clock):
    quests = three(asha)
    for n in range(3):
        clock(MONDAY + n * DAY)
        for habit, amount in quests:
            tick(asha, habit, MONDAY + n * DAY, amount)
    assert "quests-3" in mine(asha)


def test_the_calendar_shows_what_really_happened(asha, clock):
    water, stretch = add(asha), add(asha, "stretching", days=[0, 1, 2, 3])
    tick(asha, water, MONDAY)
    tick(asha, stretch, MONDAY, 5)
    clock(MONDAY + DAY)
    tick(asha, water, MONDAY + DAY)
    clock(MONDAY + 3 * DAY)
    asha.post("/api/v1/rest")
    clock(MONDAY + 4 * DAY)
    seen = month(asha)
    states = [day["state"] for day in seen["days"][5:13]]
    assert states == ["free", "done", "partial", "missed", "rest", "open", "ahead", "ahead"]
    assert seen["days"][7]["quests"] == [
        {"id": water, "state": "done"},
        {"id": stretch, "state": "missed"},
    ]
    assert (seen["kept"], seen["asked"]) == (3, 6)
    assert {habit["id"] for habit in seen["habits"]} == {water, stretch}
    assert seen["days"][6]["xp"] == 10
    asha.delete(f"/api/v1/habits/{water}")
    assert on(asha, 7)["done"] == 2 and on(asha, 12)["quests"] == []


def test_only_months_that_can_hold_something(asha):
    assert len(month(asha, "2027-01")["days"]) == 31
    for wrong in ("2026-11", "2027-06"):
        assert "nothing to show" in month(asha, wrong, 422)["detail"]
    assert asha.get("/api/v1/habits/calendar/2026-13").status_code == 422


def test_the_details_count_from_the_first_day(asha, clock):
    habit = add(asha)
    for n in (0, 1, 3):
        clock(MONDAY + n * DAY)
        tick(asha, habit, MONDAY + n * DAY)
    clock(MONDAY + 4 * DAY)
    seen = asha.get(f"/api/v1/habits/{habit}").json()
    assert (seen["done"], seen["asked"], seen["days_done"]) == (3, 4, 3)
    assert (seen["best_run"], seen["run"], seen["xp"]) == (2, 1, 15)
    assert seen["weeks"] == [{"from": "2026-12-07", "done": 3, "need": 7, "full": False}]


def test_rest_never_lowers_consistency(asha, clock):
    habit = add(asha)
    tick(asha, habit, MONDAY)
    clock(MONDAY + DAY)
    asha.post("/api/v1/rest")
    clock(MONDAY + 2 * DAY)
    seen = asha.get(f"/api/v1/habits/{habit}").json()
    assert (seen["done"], seen["asked"], seen["run"]) == (1, 1, 1)


def test_nobody_sees_the_habit_of_another(asha, new_client):
    from tests.conftest import ASHA

    habit = add(asha)
    other = new_client(ASHA)
    assert other.get(f"/api/v1/habits/{habit}").status_code == 404
    assert month(other)["habits"] == []


def test_the_same_kind_fits_in_the_morning_and_the_evening(asha):
    add(asha, "stretching")
    add(asha, "stretching", part="evening")
    assert "already have" in add(asha, "stretching", part="evening", status=409)
    add(asha, "walking")
    assert "already have" in add(asha, "walking", part="evening", status=409)
    assert [habit["part"] for habit in look(asha)["habits"]] == ["morning", "evening", "morning"]


def test_what_is_left_out_stays_as_it_was(asha):
    habit = add(asha, "custom", name="Read", part="evening", note="Ten pages", icon="book")
    asha.put(f"/api/v1/habits/{habit}", json={"name": "Read", "days": [0], "target": 1})
    seen = one(asha)
    assert (seen["part"], seen["note"], seen["icon"]) == ("evening", "Ten pages", "book")
    body = {"name": "Read", "days": [0], "target": 1, "note": "", "remind_at": "07:30"}
    asha.put(f"/api/v1/habits/{habit}", json=body)
    assert (one(asha)["note"], one(asha)["remind_at"]) == ("", "07:30")


def test_a_danger_in_the_description_gets_help(asha):
    assert add(asha, "custom", name="Rest", note="I want to kill myself", status=422)
    assert look(asha)["habits"] == []


def quest_messages():
    with get_pool().connection() as connection:
        return [json.loads(one.payload) for one in reminders.collect_quests(connection)]


def test_a_habit_reminds_once_at_its_time_and_never_names_a_private_one(asha, clock):
    clock(at(7, 6))
    turn_on(asha, 18)
    add(asha, "custom", name="Therapy notes", remind_at="07:30")
    clock(at(7, 7, 29))
    assert quest_messages() == []
    clock(at(7, 7, 31))
    [message] = quest_messages()
    assert message["kind"] == "quest" and "Therapy" not in message["body"]
    assert quest_messages() == []


def test_no_reminder_for_what_is_done_resting_or_not_planned(asha, clock):
    clock(at(7, 6))
    turn_on(asha, 18)
    habit = add(asha, days=[0, 1], remind_at="07:30")
    tick(asha, habit, at(7, 6))
    clock(at(7, 7, 31))
    assert quest_messages() == []
    clock(at(8, 6))
    asha.post("/api/v1/rest")
    clock(at(8, 7, 31))
    assert quest_messages() == []
    clock(at(9, 7, 31))
    assert quest_messages() == []


def test_a_new_time_never_brings_back_an_earlier_one(asha, clock):
    clock(at(7, 7, 40))
    turn_on(asha, 18)
    add(asha, remind_at="07:30")
    assert quest_messages() == []


def test_the_mentor_never_hears_a_description(asha, sarvam):
    from tests.test_rpg import say

    add(asha, "custom", name="Read", note="A secret diary")
    say(asha, sarvam, "how am I doing", asks=0.9)
    assert sarvam.prompts and "secret" not in "".join(sarvam.prompts)
    assert habits.MOST_QUESTS * 8 + habits.FULL_DAY_XP < 40  # Less than the smallest mission.
    assert dashboard(asha)["habits"]["count"] == 1
