"""New training days count from the day they are chosen. What already happened stays as it was."""

from datetime import timedelta

import pytest

from levelup import players, progression
from levelup.db import get_pool
from tests.conftest import ASHA, MONDAY
from tests.test_achievements import mine, streak
from tests.test_guilds import join, see, start
from tests.test_gym import interview
from tests.test_promise import RUN
from tests.test_rpg import SETTINGS, board, train

DAY = timedelta(days=1)
EVERY_DAY = list(range(7))


def in_settings(player, days):
    assert player.put("/api/v1/players/me", json=SETTINGS | {"training_days": days}).is_success


def in_the_gym_interview(player, days):
    interview(player, training_days=days)


def in_a_promise(player, days):
    assert player.put("/api/v1/promise", json=RUN | {"training_days": days}).is_success


def train_on(player, clock, *days):
    for n in days:
        clock(MONDAY + n * DAY)
        train(player, clock)


def numbers(player):
    """Everything about the past that depends on the planned days."""
    body = board(player)
    stats = player.get("/api/v1/stats").json()
    return {
        "score": (body["score"]["you"], body["score"]["rival"]),
        "streak": (stats["streak"], stats["best_streak"]),
        "cards": (streak(player), set(mine(player))),
        "steady": body["progress"]["steady_weeks"],
    }


@pytest.mark.parametrize("change", [in_settings, in_the_gym_interview, in_a_promise])
def test_more_days_never_break_an_old_streak(new_client, clock, change):
    asha = new_client(ASHA | {"training_days": [0, 2, 4]})
    train_on(asha, clock, 0, 2, 4, 7, 9, 11)
    clock(MONDAY + 14 * DAY)
    before = numbers(asha)
    assert before["score"] == (6, 0) and before["streak"] == (6, 6) and before["cards"][0] == 6
    change(asha, EVERY_DAY)
    assert numbers(asha) == before


def test_fewer_days_never_take_the_rivals_points_back(asha, clock):
    train_on(asha, clock, 0)
    clock(MONDAY + 3 * DAY)
    before = numbers(asha)
    assert before["score"] == (1, 2) and before["streak"] == (0, 1)
    in_settings(asha, [0, 3])
    assert numbers(asha) == before


def test_the_new_days_count_from_the_day_they_are_chosen(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 2]})
    train_on(asha, clock, 0, 2)
    clock(MONDAY + 3 * DAY)
    in_settings(asha, EVERY_DAY)
    assert board(asha)["score"]["training_day"]
    clock(MONDAY + 4 * DAY)
    after = numbers(asha)
    assert after["score"] == (2, 1) and after["streak"] == (0, 2)


def test_several_changes_each_keep_their_own_time(asha, clock):
    clock(MONDAY + 2 * DAY)  # Monday and Tuesday were missed.
    in_settings(asha, [0, 1])
    in_settings(asha, [5, 6])  # Changed their mind on the same day.
    clock(MONDAY + 7 * DAY)  # Saturday and Sunday were missed.
    assert board(asha)["score"]["rival"] == 3  # The rival is bored after three in a row.
    in_settings(asha, EVERY_DAY)
    train(asha, clock)
    clock(MONDAY + 9 * DAY)
    assert board(asha)["score"]["rival"] == 4


def test_saving_the_same_days_again_changes_nothing(asha):
    in_settings(asha, EVERY_DAY)
    with get_pool().connection() as connection:
        assert not connection.execute("select 1 from earlier_training_days").fetchall()


def test_steady_weeks_and_so_the_rank_are_kept(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 3]})
    train_on(asha, clock, 0, 3, 7, 10, 14)
    clock(MONDAY + 15 * DAY)
    assert numbers(asha)["steady"] == 2
    in_settings(asha, EVERY_DAY)
    assert numbers(asha)["steady"] == 2
    train_on(asha, clock, 17)  # Two days are enough in the week of the change,
    assert numbers(asha)["steady"] == 3
    train_on(asha, clock, 21, 24)  # and no longer in the week after it.
    assert numbers(asha)["steady"] == 3
    assert progression.DAYS_IN_A_STEADY_WEEK == 3


def test_the_weekly_boss_keeps_the_days_that_have_passed(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 1, 5]})
    clock(MONDAY + 4 * DAY)
    assert board(asha)["boss"]["health"] == 300
    in_settings(asha, [0, 1])
    assert board(asha)["boss"]["health"] == 200
    in_settings(asha, EVERY_DAY)
    assert board(asha)["boss"]["health"] == 500


def test_a_squads_enemy_follows_the_days_of_that_time(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 1]})
    ravi = new_client(ASHA | {"nickname": "Ravi", "training_days": [0, 1]})
    join(ravi, start(asha)["code"])
    clock(MONDAY + 5 * DAY)
    before = see(asha)["boss"]["health"]
    in_settings(ravi, [2, 3])  # Those have passed, so only Monday and Tuesday count this week.
    assert see(asha)["boss"]["health"] == before


def test_the_day_is_the_players_own(new_client, clock):
    asha = new_client(ASHA | {"training_days": [0, 1], "timezone": "Asia/Kolkata"})
    clock(MONDAY.replace(hour=20))  # Already Tuesday in India.
    in_settings(asha, [4, 5])
    with get_pool().connection() as connection:
        row = connection.execute("select player_id, until_day from earlier_training_days")
        found = row.fetchone()
        assert found["until_day"] == (MONDAY + DAY).date()
        player = players.by_id(connection, found["player_id"])
    assert player.trains_on(MONDAY.date()) and not player.trains_on((MONDAY + DAY).date())


def test_a_change_on_the_first_day_leaves_nothing_behind(asha, clock):
    in_settings(asha, [0, 1])
    in_settings(asha, EVERY_DAY)
    train_on(asha, clock, 0, 1)
    assert numbers(asha)["steady"] == 0
