from datetime import date, timedelta
from itertools import chain, combinations, product
from typing import get_args

import pytest

from levelup import missions
from levelup.missions import Area, Goal, Level, build_plan, category_for, summarise

MONDAY = date(2026, 12, 28)
WEEK = [MONDAY + timedelta(days=n) for n in range(7)]
AREAS = get_args(Area)
EVERY_LIMIT = [
    set(c) for c in chain.from_iterable(combinations(AREAS, n) for n in range(len(AREAS) + 1))
]


@pytest.mark.parametrize("goal", get_args(Goal))
@pytest.mark.parametrize("level", get_args(Level))
def test_every_onboarding_answer_gives_a_safe_mission_that_fits(goal, level):
    strain = {e.name: set(e.loads) for e in missions.EXERCISES}
    difficulty = {e.name: missions.LEVEL_ORDER.index(e.level) for e in missions.EXERCISES}
    rung = missions.LADDER[missions.USUAL[level]]
    for minutes, limits, day in product(missions.SESSION_MINUTES, EVERY_LIMIT, WEEK):
        _, steps = build_plan(goal, rung, minutes, limits, day)
        total = sum(step.seconds + step.rest for step in steps)
        assert minutes * 60 - 60 < total <= minutes * 60
        main = [step.name for step in steps if step.part == "main"]
        assert len(set(main)) >= 2
        assert not any(strain[name] & limits for name in main)
        assert all(difficulty[name] <= missions.LEVEL_ORDER.index(level) for name in main)
        assert [steps[0].part, steps[-1].part] == ["warm-up", "cool-down"]


@pytest.mark.parametrize("goal", get_args(Goal))
def test_the_same_hard_category_never_falls_on_consecutive_days(goal):
    days = [category_for(goal, MONDAY + timedelta(days=n)) for n in range(15)]
    for today, tomorrow in zip(days, days[1:], strict=False):
        assert today == "mobility" or today != tomorrow


def test_the_summary_counts_rounds():
    _, steps = build_plan("habit", missions.LADDER[2], 10, set(), MONDAY)
    summary = summarise(missions.as_json(steps))
    assert sum(entry["rounds"] for entry in summary) == len(steps)
    assert len({(entry["part"], entry["name"]) for entry in summary}) == len(summary)
