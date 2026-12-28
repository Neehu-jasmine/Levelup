"""The first four days, Day 0 to Day 3: small missions that tick off from what a player really did.

A day is finished once at least half of its workout is done. A missed or rested day moves the rest
of the journey along by one, so nobody can fall off it.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta

from psycopg import Connection

from levelup import missions
from levelup.missions import Category, Step

LAST_DAY = 3
FIRST_WORKOUT_MINUTES = 10


@dataclass(frozen=True)
class Mission:
    key: str
    """A block of the day's workout, or "mentor" or "review", which happen outside it."""
    title: str
    xp: int


@dataclass(frozen=True)
class Day:
    story: Category
    blocks: tuple[tuple[str, tuple[Category, ...]], ...]
    missions: tuple[Mission, ...]


STRENGTH = ("strength", ("strength",))
STAMINA = ("stamina", ("stamina",))
MOBILITY = ("mobility", ("mobility",))

DAYS = (
    Day(
        "mobility",
        (("baseline", ("strength", "stamina", "mobility")),),
        (
            Mission("baseline", "Finish the baseline workout", 25),
            Mission("mentor", "Meet your mentor and say something", 25),
        ),
    ),
    Day(
        "strength",
        (STRENGTH, STAMINA),
        (
            Mission("warm-up", "Warm up", 20),
            Mission("strength", "Strength rounds", 20),
            Mission("stamina", "Endurance rounds", 20),
            Mission("cool-down", "Cool down", 20),
            Mission("mentor", "Report to your mentor", 20),
        ),
    ),
    Day(
        "mobility",
        (STRENGTH, STAMINA, MOBILITY),
        (
            Mission("warm-up", "Warm up", 20),
            Mission("strength", "Strength rounds", 20),
            Mission("stamina", "Cardio rounds", 20),
            Mission("mobility", "Mobility rounds", 20),
            Mission("cool-down", "Cool down", 20),
            Mission("mentor", "Report to your mentor", 20),
        ),
    ),
    Day(
        "stamina",
        (("challenge", ("strength", "stamina")),),
        (
            Mission("warm-up", "Warm up", 45),
            Mission("challenge", "The breakthrough challenge", 45),
            Mission("cool-down", "Cool down", 45),
            Mission("review", "See how far you have come", 45),
        ),
    ),
)
TOTAL_XP = sum(mission.xp for day in DAYS for mission in day.missions)


def level_on(day: int, level: missions.Level) -> missions.Level:
    """The first two days start with beginner exercises for everyone."""
    return "beginner" if day < 2 else level


def build_plan(
    day: int, rung: missions.Rung, minutes: int, limits: set[missions.Area]
) -> tuple[Category, list[Step]]:
    """The first day is never long."""
    if day == 0:
        minutes = min(minutes, FIRST_WORKOUT_MINUTES)
    stretch = missions.STRETCH_LADDER[missions.USUAL_STRETCH]
    slots = missions.slots(minutes)
    blocks = DAYS[day].blocks
    main: list[Step] = []
    for n, (name, kinds) in enumerate(blocks):
        rounds = slots // len(blocks) + (n < slots % len(blocks))
        choices = [missions.suitable(kind, rung.level, limits)[:3] for kind in kinds]
        for turn in range(rounds):
            options = choices[turn % len(kinds)]
            exercise = options[(turn // len(kinds) + day) % len(options)]
            pace = stretch if exercise.category == "mobility" else rung
            main.append(missions.main_step(exercise, pace, name))
    return DAYS[day].story, missions.wrap(main)


def finished_blocks(plan: Sequence[dict], finished: set[int], active_seconds: int) -> set[str]:
    """Blocks where at least half the steps were done. Steps that would need more time than the
    player trained for do not count."""
    done: dict[str, int] = {}
    total: dict[str, int] = {}
    spent = 0.0
    for index, step in enumerate(plan):
        block = step.get("block", step["part"])
        total[block] = total.get(block, 0) + 1
        needed = step["seconds"] / 2
        if index in finished and spent + needed <= active_seconds:
            spent += needed
            done[block] = done.get(block, 0) + 1
    return {block for block, count in done.items() if count * 2 >= total[block]}


def next_day(connection: Connection, player_id) -> int | None:
    """The journey day a new mission belongs to, or None once all four are finished."""
    reached = connection.execute(
        "select count(distinct journey_day) as days from missions "
        "where player_id = %s and earned_point and journey_day is not null",
        [player_id],
    ).fetchone()["days"]
    return reached if reached <= LAST_DAY else None


def reward(connection: Connection, player_id, day: int, keys: set[str]) -> None:
    for mission in DAYS[day].missions:
        if mission.key in keys:
            connection.execute(
                "insert into journey_rewards (player_id, day, mission, amount) "
                "values (%s, %s, %s, %s) on conflict do nothing",
                [player_id, day, mission.key, mission.xp],
            )


def talked(connection: Connection, player_id, today) -> None:
    """Counts a conversation for today, and for finished days where the player forgot to report."""
    rows = connection.execute(
        "select distinct journey_day from missions where player_id = %s "
        "and journey_day is not null and (earned_point or for_date = %s)",
        [player_id, today],
    ).fetchall()
    for row in rows:
        reward(connection, player_id, row["journey_day"], {"mentor"})


def finished_dates(connection: Connection, player_id) -> dict:
    rows = connection.execute(
        "select distinct on (journey_day) journey_day, for_date, effort from missions "
        "where player_id = %s and earned_point and journey_day is not null "
        "order by journey_day, for_date",
        [player_id],
    ).fetchall()
    return {row["journey_day"]: row for row in rows}


def review(connection: Connection, player_id) -> bool:
    """Marks the last mission, looking back. False until the Day 3 workout is done."""
    if LAST_DAY not in finished_dates(connection, player_id):
        return False
    reward(connection, player_id, LAST_DAY, {"review"})
    return True


def overview(connection: Connection, player_id, today, training_days) -> dict:
    finished = finished_dates(connection, player_id)
    paid = {
        (row["day"], row["mission"])
        for row in connection.execute(
            "select day, mission from journey_rewards where player_id = %s", [player_id]
        )
    }
    waiting = connection.execute(
        "select journey_day from missions "
        "where player_id = %s and for_date = %s and completed_at is null",
        [player_id, today],
    ).fetchone()
    current = waiting["journey_day"] if waiting else None

    def next_planned(day):
        day += timedelta(days=1)
        while day.weekday() not in training_days:
            day += timedelta(days=1)
        return day

    days, upcoming = [], next_planned(today)
    for n, day in enumerate(DAYS):
        if n in finished:
            state, when = "done", finished[n]["for_date"]
        elif n == current:
            state, when = "today", today
        else:
            state, when = "ahead", upcoming
            upcoming = next_planned(upcoming)
        days.append(
            {
                "day": n,
                "date": when.isoformat(),
                "state": state,
                "missions": [
                    {"key": m.key, "title": m.title, "xp": m.xp, "done": (n, m.key) in paid}
                    for m in day.missions
                ],
            }
        )
    earned = sum(m["xp"] for day in days for m in day["missions"] if m["done"])
    return {
        "days": days,
        "earned": earned,
        "total": TOTAL_XP,
        "review": look_back(connection, player_id, finished) if LAST_DAY in finished else None,
    }


def look_back(connection: Connection, player_id, finished: dict) -> dict:
    row = connection.execute(
        "select coalesce(sum(active_seconds), 0) as seconds, count(*) as workouts from missions "
        "where player_id = %s and journey_day is not null and completed_at is not null",
        [player_id],
    ).fetchone()
    return {
        "minutes": round(row["seconds"] / 60),
        "workouts": row["workouts"],
        "first_effort": finished[0]["effort"],
        "last_effort": finished[LAST_DAY]["effort"],
    }
