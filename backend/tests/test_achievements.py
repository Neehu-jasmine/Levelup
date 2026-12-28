"""Achievement cards: what unlocks them, what doesn't, and that each comes only once."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest

from levelup import achievements
from levelup.db import get_pool
from tests.conftest import ASHA, MONDAY
from tests.test_habits import DAY, add, dashboard, tick, xp
from tests.test_recovery import check_in
from tests.test_rpg import train
from tests.test_steps import link, send


def book(client):
    return client.get("/api/v1/achievements").json()


def mine(client):
    return {card["key"]: card["unlocked"] for card in book(client)["cards"] if card["unlocked"]}


def streak(client):
    return book(client)["counts"]["consistency"]


def keep(client, clock, habit, *days, amount=8):
    for n in days:
        clock(MONDAY + n * DAY)
        tick(client, habit, MONDAY + n * DAY, amount)


def test_opening_the_app_earns_nothing(asha, clock):
    add(asha)
    for n in range(4):
        clock(MONDAY + n * DAY)
        dashboard(asha)
        assert mine(asha) == {}
    assert set(book(asha)["counts"].values()) == {0}


def test_the_milestones_and_numbers():
    line = [card for card in achievements.CARDS if card.line == "consistency"]
    assert [card.milestone for card in line] == [1, 3, 5, 7, 14, 30, 50, 100]
    assert [card.title for card in line] == [
        "First Mission",
        "Consistency Activated",
        "Five-Day Warrior",
        "Week One Conquered",
        "Discipline Unlocked",
        "Elite Discipline",
        "Legendary",
        "Hall of Fame",
    ]
    assert len({card.number for card in achievements.CARDS}) == len(achievements.CARDS)
    assert {card.line for card in achievements.CARDS} == set(achievements.SERIES)


def test_a_kept_habit_unlocks_cards_with_the_right_facts(asha, clock):
    habit = add(asha)
    assert [card["key"] for card in tick(asha, habit, MONDAY)["cards"]] == ["consistency-1"]
    keep(asha, clock, habit, 1, 2)
    found = mine(asha)
    assert set(found) == {"consistency-1", "consistency-3", "hydration-3"}
    assert found["consistency-1"]["on"] == "2026-12-07"
    assert found["consistency-3"]["on"] == "2026-12-09"


def test_a_week_pays_once_and_the_card_keeps_its_level(asha, clock):
    habit = add(asha, "custom", name="Read", target=1)
    keep(asha, clock, habit, *range(6), amount=1)
    before = xp(asha)
    keep(asha, clock, habit, 6, amount=1)
    # The habit pays for its full week and for the day too.
    assert xp(asha) == before + 50 + 30 + 3
    level = mine(asha)["consistency-7"]["level"]
    tick(asha, habit, MONDAY + 6 * DAY, 0)
    tick(asha, habit, MONDAY + 6 * DAY, 1)
    assert xp(asha) == before + 50 + 30 + 3
    with get_pool().connection() as connection:
        connection.execute("insert into bonus_xp select id, 'gift', 9000 from players")
    assert dashboard(asha)["progress"]["level"] > level
    assert mine(asha)["consistency-7"]["level"] == level


def test_many_requests_at_once_unlock_one_card(asha, clock):
    habit = add(asha)
    keep(asha, clock, habit, *range(6))
    clock(MONDAY + 6 * DAY)
    with ThreadPoolExecutor(8) as taps:
        list(taps.map(lambda _: tick(asha, habit, MONDAY + 6 * DAY), range(16)))
    with get_pool().connection() as connection:
        cards = connection.execute(
            "select count(*) as n from achievements where line = 'consistency' and milestone = 7"
        ).fetchone()
        paid = connection.execute(
            "select count(*) as n from bonus_xp where reason = 'card-consistency-7'"
        ).fetchone()
    assert (cards["n"], paid["n"]) == (1, 1)


def test_a_missed_day_ends_the_streak_and_takes_no_card_away(asha, clock):
    habit = add(asha)
    keep(asha, clock, habit, 0, 1, 2)
    clock(MONDAY + 4 * DAY)
    assert streak(asha) == 0 and "consistency-3" in mine(asha)
    tick(asha, habit, MONDAY + 3 * DAY)  # Yesterday can still be filled in.
    assert streak(asha) == 4


def test_rest_and_days_off_neither_add_nor_break(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 1, 2, 3]})
    habit = add(asha, days=[0, 1, 2, 3])
    keep(asha, clock, habit, 0, 1)
    clock(MONDAY + 2 * DAY)
    asha.post("/api/v1/rest")
    keep(asha, clock, habit, 3, 7)  # Friday to Sunday are free.
    assert streak(asha) == 4


def test_a_day_the_recovery_lab_called_a_rest_day_breaks_nothing(asha, clock):
    habit = add(asha)
    keep(asha, clock, habit, 0, 1)
    clock(MONDAY + 2 * DAY)
    check_in(asha, fatigue=5, sleep=200)
    clock(MONDAY + 3 * DAY)
    assert streak(asha) == 2
    clock(MONDAY + 4 * DAY)
    assert streak(asha) == 0


def test_a_weekly_number_is_only_missed_when_the_week_is_over(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 1]})
    habit = add(asha, times=3)
    keep(asha, clock, habit, 0, 1)
    clock(MONDAY + 6 * DAY)
    assert streak(asha) == 2
    clock(MONDAY + 7 * DAY)
    assert streak(asha) == 0


def test_removing_a_habit_neither_hides_a_miss_nor_what_was_done(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 1]})
    habit = add(asha)
    keep(asha, clock, habit, 0, 1)
    clock(MONDAY + 3 * DAY)
    asha.delete(f"/api/v1/habits/{habit}")
    assert streak(asha) == 0 and book(asha)["counts"]["hydration"] == 2


def test_workouts_and_counted_steps_fill_their_own_lines(asha, clock):
    key = link(asha)
    asha.put("/api/v1/steps/goal", json={"goal": 5000})
    asha.put("/api/v1/steps/typed", json={"count": 9000})
    assert book(asha)["counts"]["walking"] == 0
    for n in range(3):
        clock((MONDAY + n * DAY).replace(hour=12))
        send(asha, key, (MONDAY + n * DAY, 6000))
        train(asha, clock)
    assert {"fitness-3", "walking-3", "consistency-3"} <= set(mine(asha))
    assert "hydration-3" not in mine(asha)


def test_sleep_unlocks_recovery_cards_at_the_check_in(asha, clock):
    add(asha, "sleep")
    for n in range(3):
        clock(MONDAY + n * DAY)
        check_in(asha, sleep=500)
    assert "recovery-3" in {card["key"] for card in dashboard(asha)["cards"]}


def test_a_beaten_boss_is_a_special_challenge(asha):
    with get_pool().connection() as connection:
        connection.execute("insert into bonus_xp select id, 'boss-2026-12-07', 100 from players")
        connection.execute("insert into bonus_xp select id, 'habit-2026-12-07-x', 30 from players")
    assert set(mine(asha)) == {"special-1"} and book(asha)["counts"]["special"] == 1


def test_a_card_is_shown_until_it_was_seen_and_only_by_its_owner(asha, new_client, clock):
    habit, other = add(asha), new_client(ASHA)
    tick(asha, habit, MONDAY)
    seen = {"keys": ["consistency-1"]}
    assert other.post("/api/v1/achievements/seen", json=seen).json()["cards"] == []
    assert len(dashboard(asha)["cards"]) == 1 and mine(other) == {}
    assert asha.post("/api/v1/achievements/seen", json=seen).json()["cards"] == []
    assert "consistency-1" in mine(asha)


@pytest.mark.parametrize("bad", [{}, {"keys": "all"}, {"keys": [], "line": "special"}])
def test_nonsense_is_refused(asha, bad):
    assert asha.post("/api/v1/achievements/seen", json=bad).status_code == 422


def test_a_hundred_days(asha, clock):
    """Filled in directly, because nobody can tick a day in the past."""
    habit = add(asha)
    with get_pool().connection() as connection:
        connection.execute(
            "insert into habit_logs select %s, date '2026-12-07' + n, 8, now() "
            "from generate_series(0, 99) n",
            [habit],
        )
    clock(MONDAY + timedelta(days=99))
    found = mine(asha)
    assert {f"consistency-{n}" for n in (1, 3, 5, 7, 14, 30, 50, 100)} <= set(found)
    assert found["consistency-100"]["on"] == "2027-03-16"
