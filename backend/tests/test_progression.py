import pytest

from levelup.progression import mission_xp, rank

NAMES = ["one", "two", "three", "four", "five"]


def test_part_of_a_mission_earns_part_of_the_xp():
    assert mission_xp(600, 600) == 60
    assert mission_xp(300, 600) == 30
    assert mission_xp(0, 600) == 0


@pytest.mark.parametrize(
    ("xp", "weeks", "name"),
    [(0, 0, "one"), (299, 9, "one"), (300, 0, "two"), (1200, 2, "two"), (1200, 3, "three"),
     (99999, 0, "two"), (8000, 16, "five")],
)  # fmt: skip
def test_ranks_need_both_xp_and_steady_weeks(xp, weeks, name):
    assert rank(xp, weeks, NAMES)["rank"] == name


def test_the_last_rank_has_nothing_after_it():
    assert rank(8000, 16, NAMES)["next_rank"] is None
