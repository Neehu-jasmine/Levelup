"""The Quest Board: what there is to win today, this week and this month.

A quest is counted again each time from what was really done, and its reward is one row in bonus_xp
with the quest's own name on it, so the same quest can never pay twice. Every quest that was won
gives a star, and stars unlock effects for the player's training ground.
"""

import re
from calendar import monthrange
from datetime import date, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from psycopg import Connection
from pydantic import BaseModel, ConfigDict

from levelup import challenges, journey, missions, steps
from levelup.challenges import Challenge, plural

DAY_XP = 15
GYM_XP_PER_DAY = 20
STRENGTH_XP = 50
WHOLE = 0.95
"""The share of the planned time that counts as a whole mission."""
EVENING = 18
SETS_A_DAY = 10
FOCUS = {
    "strength": "strength",
    "stamina": "stamina",
    "flexibility": "mobility",
    "habit": "stamina",
}
"""The kind of mission that serves each goal most."""
MOST_FOCUS = 3
MOST_GYM_DAYS = {"beginner": 3, "regular": 4, "advanced": 5}

Effect = Literal["none", "fireflies", "petals", "embers", "aurora"]
EFFECTS: list[tuple[Effect, str, int]] = [
    ("fireflies", "Fireflies", 5),
    ("petals", "Falling petals", 15),
    ("embers", "Rising embers", 30),
    ("aurora", "Northern lights", 60),
]
MANY_QUESTS = 25
LOCKED = "You haven’t unlocked that yet. Win more quests first."
WON = r"^(day|week|month|stepweek|steps|walk)-\d{4}-"
"""The reasons in bonus_xp that belong to a quest."""


class NewEffect(BaseModel):
    model_config = ConfigDict(extra="forbid")
    effect: Effect


def current(connection: Connection, player, today: date) -> list[Challenge]:
    """Everything on the board, with what is done so far."""
    long = challenges.current(connection, player, player.joined(), today)
    week = [one for one in long if one.period == "week"]
    month = [one for one in long if one.period == "month"]
    return [
        *daily(connection, player, today),
        *week,
        *weekly(connection, player, today),
        *month,
        *monthly(connection, player, today),
    ]


# Today


def daily(connection: Connection, player, today: date) -> list[Challenge]:
    done = finished(connection, player, today, today)
    rested = today in rest_days(connection, player)
    found = []

    def quest(kind: str, objective: str, count: int, target: int, xp: int = DAY_XP) -> None:
        found.append(
            Challenge(f"day-{today}-{kind}", f"day_{kind}", "day", objective, count, target, xp,
                      today)
        )  # fmt: skip

    if rested:
        return []  # Rest is the whole plan for today.
    if done or player.trains_on(today):
        halves = [row for row in done if row["earned_point"]]
        quest("train", "Finish today’s mission or a gym workout", min(1, len(halves)), 1)
        # The second one takes turns, so no two days in a row ask for the same.
        turn = ("whole", "early", "proud")[today.toordinal() % 3]
        if turn == "whole":
            whole = any(row["whole"] for row in done)
            quest("whole", "Leave nothing out: every round or every set", int(whole), 1)
        elif turn == "early":
            zone = ZoneInfo(player.timezone)
            early = any(row["completed_at"].astimezone(zone).hour < EVENING for row in halves)
            quest("early", "Finish a workout before 6 in the evening", int(early), 1)
        else:
            told = connection.execute(
                "select 1 from talks where player_id = %s and day = %s and intent = 'win' limit 1",
                [player.id, today],
            ).fetchone()
            quest("proud", "Train, then tell your mentor what you’re proud of",
                  int(bool(halves)) + int(bool(halves and told)), 2)  # fmt: skip
    # Walking has rewards of its own. They show here under the same names and pay once.
    goal = steps.brief(connection, player)
    if goal["goal"]:
        found.append(
            Challenge(f"steps-{today}", "day_steps", "day", f"Walk {goal['goal']} steps today",
                      steps.days(connection, player, today, today)[-1].counted, goal["goal"],
                      steps.GOAL_XP, today)
        )  # fmt: skip
    target = steps.WALKS[player.fitness_level]
    found.append(
        Challenge(f"walk-{today}", "day_walk", "day", f"Walk {target} steps in one walk",
                  steps.walked(connection, player), target, steps.WALK_XP, today)
    )  # fmt: skip
    return found


def finished(connection: Connection, player, first: date, last: date) -> list[dict]:
    """Missions and gym workouts, and whether anything was left out of them."""
    rows = connection.execute(
        """
        select 'mission' as kind, for_date, completed_at, earned_point, active_seconds, plan,
            null::bigint as sets from missions
          where player_id = %(id)s and completed_at is not null
            and for_date between %(first)s and %(last)s
        union all
        select 'gym', for_date, finished_at, earned_point, active_seconds, exercises,
            (select count(*) from workout_sets where workout_id = workouts.id) from workouts
          where player_id = %(id)s and finished_at is not null
            and for_date between %(first)s and %(last)s
        """,
        {"id": player.id, "first": first, "last": last},
    ).fetchall()
    for row in rows:
        if row["kind"] == "gym":
            planned = sum(exercise["sets"] for exercise in row["plan"])
            row["whole"] = row["earned_point"] and row["sets"] >= planned
        else:
            planned = sum(step["seconds"] + step["rest"] for step in row["plan"])
            row["whole"] = row["active_seconds"] >= planned * WHOLE
    return rows


def rest_days(connection: Connection, player) -> set[date]:
    return {
        row["day"]
        for row in connection.execute("select day from rest_days where player_id = %s", [player.id])
    }


# This week and this month


def weekly(connection: Connection, player, today: date) -> list[Challenge]:
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    year, number, _ = today.isocalendar()
    key = f"week-{year}-{number:02}"
    found = []
    gym = gym_since(connection, player)
    if gym:
        target = gym_target(connection, player, monday, sunday, gym)
        done = [row for row in finished(connection, player, monday, sunday) if row["kind"] == "gym"]
        # One workout a day counts, the same as for XP.
        sets = {}
        for row in done:
            if row["earned_point"]:
                sets[row["for_date"]] = max(sets.get(row["for_date"], 0), row["sets"])
        found.append(
            Challenge(f"{key}-gym", "week_gym", "week",
                      f"Do {plural(target, 'gym workout')} this week", len(sets), target,
                      target * GYM_XP_PER_DAY, sunday)
        )  # fmt: skip
        # Records only for grown-ups with something to beat, every other week.
        if number % 2 and player.age_band == "adult" and lifted_before(connection, player, monday):
            beaten = connection.execute(
                "select count(*) as n from bonus_xp where player_id = %s "
                "and reason ~ '^record-' and substr(reason, 8, 10)::date between %s and %s",
                [player.id, monday, sunday],
            ).fetchone()["n"]
            found.append(
                Challenge(f"{key}-record", "week_record", "week",
                          "Beat one of your own gym records", beaten, 1, STRENGTH_XP, sunday)
            )  # fmt: skip
        else:
            found.append(
                Challenge(f"{key}-sets", "week_sets", "week",
                          f"Log {target * SETS_A_DAY} sets at the gym this week",
                          sum(sets.values()),
                          target * SETS_A_DAY, STRENGTH_XP, sunday)
            )  # fmt: skip
    kind = FOCUS[player.goal]
    if journey.next_day(connection, player.id) is None:
        # Missions follow the goal, so the week holds a known number of this kind.
        rested = rest_days(connection, player)
        days = [monday + timedelta(days=n) for n in range(7)]
        planned = sum(
            missions.WEEK[player.goal][day.weekday()] == kind
            and player.trains_on(day)
            and day not in rested
            and day >= player.joined()
            for day in days
        )
        target = min(MOST_FOCUS, planned)
        if target:
            count = connection.execute(
                "select count(*) as n from missions where player_id = %s and category = %s "
                "and earned_point and for_date between %s and %s",
                [player.id, kind, monday, sunday],
            ).fetchone()["n"]
            found.append(
                Challenge(f"{key}-focus", "week_focus", "week",
                          f"Finish {plural(target, f'{kind} mission')} this week", count, target,
                          target * GYM_XP_PER_DAY, sunday)
            )  # fmt: skip
    walk = steps.this_week(connection, player)
    if walk["target"]:
        found.append(
            Challenge(f"stepweek-{walk['monday']}", "week_steps", "week",
                      f"Walk {walk['target']} steps this week", walk["done"], walk["target"],
                      steps.WEEK_XP, sunday)
        )  # fmt: skip
    return found


def monthly(connection: Connection, player, today: date) -> list[Challenge]:
    first = today.replace(day=1)
    last = today.replace(day=monthrange(today.year, today.month)[1])
    gym = gym_since(connection, player)
    if not gym:
        return []
    start, most = max(first, gym), MOST_GYM_DAYS[player.fitness_level]
    days = [start + timedelta(days=n) for n in range(1, (last - start).days + 1)]
    planned = sum(min(most, len(player.days_on(day))) for day in days) / 7
    # Three in four, like the other monthly ones, so one bad week does not end it.
    target = max(1, round(planned * 0.75))
    done = {
        row["for_date"]
        for row in finished(connection, player, first, last)
        if row["kind"] == "gym" and row["earned_point"]
    }
    return [
        Challenge(f"month-{today:%Y-%m}-gym", "month_gym", "month",
                  f"Do {plural(target, 'gym workout')} this month", len(done), target,
                  target * GYM_XP_PER_DAY, last)
    ]  # fmt: skip


def gym_since(connection: Connection, player) -> date | None:
    """The day of the fitness interview. Without a plan there are no gym quests."""
    row = connection.execute(
        "select made_on from fitness_profiles where player_id = %s", [player.id]
    ).fetchone()
    return row and row["made_on"]


def gym_target(connection: Connection, player, first: date, last: date, since: date) -> int:
    rested = rest_days(connection, player)
    start = max(first, min(since, last))
    days = [start + timedelta(days=n) for n in range((last - start).days + 1)]
    planned = sum(player.trains_on(day) and day not in rested for day in days)
    return max(1, min(MOST_GYM_DAYS[player.fitness_level], planned))


def lifted_before(connection: Connection, player, monday: date) -> bool:
    return (
        connection.execute(
            "select 1 from workouts where player_id = %s and finished_at is not null "
            "and earned_point and for_date < %s limit 1",
            [player.id, monday],
        ).fetchone()
        is not None
    )


# Winning


def kind_of(reason: str) -> str:
    """Which title a paid reason goes by, such as week-2026-52-days → week_days."""
    period, _, _ = reason.partition("-")
    if period == "stepweek":
        return "week_steps"
    if period in ("steps", "walk"):
        return f"day_{period}"
    return f"{period}_{re.sub(r'^[a-z]+-[0-9-]+-', '', reason)}"


def stars(connection: Connection, player_id) -> int:
    return connection.execute(
        "select count(*) as n from bonus_xp where player_id = %s and reason ~ %s",
        [player_id, WON],
    ).fetchone()["n"]


def board(connection: Connection, player, titles: dict[str, str]) -> dict:
    today = player.today()
    found = current(connection, player, today)
    paid = {
        row["reason"]
        for row in connection.execute(
            "select reason from bonus_xp where player_id = %s and reason = any(%s)",
            [player.id, [one.key for one in found]],
        )
    }
    return {
        # A quest that was won stays won, even if its target moves later in the week.
        "quests": [
            one.as_json()
            | {"title": titles[one.kind]}
            | ({"done": one.target, "complete": True} if one.key in paid else {})
            for one in found
        ],
        "resting": today in rest_days(connection, player),
        **collection(connection, player, titles),
    }


def collection(connection: Connection, player, titles: dict[str, str]) -> dict:
    """Stars, what they unlocked, and the wins the player has not been shown yet."""
    row = connection.execute(
        "select effect, quests_seen_at from players where id = %s", [player.id]
    ).fetchone()
    won = connection.execute(
        "select reason, amount from bonus_xp where player_id = %s and reason ~ %s "
        "and created_at > %s order by created_at, reason",
        [player.id, WON, row["quests_seen_at"]],
    ).fetchall()
    have = stars(connection, player.id)
    return {
        "stars": have,
        "effect": row["effect"],
        "effects": [
            {"key": key, "name": name, "stars": need, "earned": have >= need}
            for key, name, need in EFFECTS
        ],
        "won": [{"title": titles[kind_of(w["reason"])], "xp": w["amount"]} for w in won],
        "unlocked": [name for _, name, need in EFFECTS if have - len(won) < need <= have],
    }


def seen(connection: Connection, player_id) -> None:
    connection.execute(
        "update players set quests_seen_at = greatest(quests_seen_at, clock_timestamp()) "
        "where id = %s",
        [player_id],
    )


def wear(connection: Connection, player_id, effect: Effect) -> bool:
    """False while it is still locked."""
    need = {key: stars for key, _, stars in EFFECTS}.get(effect, 0)
    if stars(connection, player_id) < need:
        return False
    connection.execute("update players set effect = %s where id = %s", [effect, player_id])
    return True


def opinion(connection: Connection, player, titles: dict[str, str]) -> tuple[str, str]:
    """How the mentor should talk about the board: a mood and the facts behind it."""
    week = [q for q in board(connection, player, titles)["quests"] if q["period"] == "week"]
    won = [q for q in week if q["complete"]]
    left = [q for q in week if not q["complete"]]
    if not left:
        return "quests_all", "They have won every quest of this week."
    near = max(left, key=lambda q: q["done"] / q["target"])
    facts = (
        f"They have won {len(won)} of this week's {len(week)} quests. The closest one still open: "
        f"{near['objective'].lower()}. Done so far: {near['done']}. "
        f"Still missing: {near['target'] - near['done']}."
    )
    return ("quests_some" if won or near["done"] else "quests_none"), facts
