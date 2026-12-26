"""Recovery: sleep, tiredness, sore muscles and hard workouts, turned into advice for today.

Fixed rules in this file decide, not AI, and the player sees every reason with its points. It is a
rule of thumb for planning a workout. It is not a medical measurement and never names a condition.
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Literal

from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from levelup.gym import MUSCLES, Muscle

Advice = Literal["ready", "easy", "rest"]
CHECK_IN_FIRST = "Check in first: how did you sleep, and how do you feel?"
DAYS_SHOWN = 14
WEEK = 7
ENOUGH = 7 * 60
"""Adults are advised to sleep seven hours or more."""
SHORT, VERY_SHORT = 6 * 60, 5 * 60
HARD = 4
TIRED = 4
READY_FROM, EASY_FROM = 75, 45
FEW_NIGHTS = 3
"""Fewer nights than this say nothing about a habit."""

FATIGUE_COSTS = {1: 0, 2: 0, 3: 10, 4: 30, 5: 45}
SORE_COSTS = {1: 5, 2: 12}
MOST_FOR_SORE = 25


class CheckIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sleep_minutes: int | None = Field(default=None, ge=0, le=16 * 60)
    """None when they don't know, or when the phone's number is right."""
    fatigue: int = Field(ge=1, le=5)
    sore: dict[Muscle, Literal[1, 2]] = Field(default={}, max_length=len(MUSCLES))


class PhoneNight(BaseModel):
    day: date
    minutes: int = Field(ge=0)


@dataclass(frozen=True)
class Day:
    day: date
    sleep: int | None = None
    from_phone: bool = False
    fatigue: int | None = None
    sore: dict[str, int] = field(default_factory=dict)
    effort: int | None = None
    """The hardest thing they finished that day, 1 to 5. None when they did not train."""
    rested: bool = False


@dataclass(frozen=True)
class Today:
    """What today's workouts need to know."""

    advice: Advice | None = None
    sore: dict[str, int] = field(default_factory=dict)


# Reading and saving


def save(connection: Connection, player, new: CheckIn, at: datetime) -> None:
    today = player.today()
    connection.execute(
        "insert into check_ins values (%s, %s, %s, %s, %s) on conflict (player_id, day) "
        "do update set fatigue = excluded.fatigue, sore = excluded.sore, "
        "updated_at = excluded.updated_at",
        [player.id, today, new.fatigue, Jsonb(new.sore), at],
    )
    if new.sleep_minutes is None:
        connection.execute(
            "delete from nights where player_id = %s and day = %s and source = 'typed'",
            [player.id, today],
        )
    else:
        save_night(connection, player.id, today, "typed", new.sleep_minutes, at)


def save_night(connection: Connection, player_id, day: date, source: str, minutes: int, at) -> None:
    connection.execute(
        "insert into nights values (%s, %s, %s, %s, %s) on conflict (player_id, day, source) "
        "do update set minutes = excluded.minutes, updated_at = excluded.updated_at",
        [player_id, day, source, minutes, at],
    )


def sync(connection: Connection, player, sent: list[PhoneNight], at: datetime) -> int:
    """Nights from the phone. Returns how many could not be true or are too old to take."""
    today, refused = player.today(), 0
    for night in sent:
        if night.minutes > 16 * 60 or not today - timedelta(days=WEEK) <= night.day <= today:
            refused += 1
        else:
            save_night(connection, player.id, night.day, "phone", night.minutes, at)
    return refused


def forget(connection: Connection, player_id) -> None:
    connection.execute("delete from check_ins where player_id = %s", [player_id])
    connection.execute("delete from nights where player_id = %s", [player_id])


def days(connection: Connection, player, count: int = DAYS_SHOWN) -> list[Day]:
    """The last days, today last. What somebody typed counts before what the phone saw, because a
    phone cannot tell sleeping from lying awake."""
    today = player.today()
    first = today - timedelta(days=count - 1)
    span = {"id": player.id, "first": first, "last": today}
    nights: dict[date, dict[str, int]] = {}
    for row in connection.execute(
        "select day, source, minutes from nights "
        "where player_id = %(id)s and day between %(first)s and %(last)s",
        span,
    ):
        nights.setdefault(row["day"], {})[row["source"]] = row["minutes"]
    felt = {
        row["day"]: row
        for row in connection.execute(
            "select day, fatigue, sore from check_ins "
            "where player_id = %(id)s and day between %(first)s and %(last)s",
            span,
        )
    }
    efforts = {
        row["for_date"]: row["effort"]
        for row in connection.execute(
            "select for_date, max(effort) as effort from training "
            "where player_id = %(id)s and for_date between %(first)s and %(last)s group by 1",
            span,
        )
    }
    rested = {
        row["day"]
        for row in connection.execute(
            "select day from rest_days "
            "where player_id = %(id)s and day between %(first)s and %(last)s",
            span,
        )
    }
    found = []
    for n in range(count):
        day = first + timedelta(days=n)
        night, feeling = nights.get(day, {}), felt.get(day)
        found.append(
            Day(
                day,
                sleep=night.get("typed", night.get("phone")),
                from_phone="phone" in night and "typed" not in night,
                fatigue=feeling and feeling["fatigue"],
                sore=feeling["sore"] if feeling else {},
                effort=efforts.get(day),
                rested=day in rested,
            )
        )
    return found


# The rules


def costs(week: list[Day]) -> list[dict]:
    """What took points away on the last of these days, each with its reason."""
    today, before = week[-1], week[:-1]
    found = []

    def cost(reason: str, points: int, **details) -> None:
        if points:
            found.append({"reason": reason, "points": points, **details})

    if today.sleep is not None:
        slept = today.sleep
        cost(
            "sleep",
            35 if slept < VERY_SHORT else 22 if slept < SHORT else 10 if slept < ENOUGH else 0,
            minutes=slept,
        )
    cost("fatigue", FATIGUE_COSTS[today.fatigue or 1], fatigue=today.fatigue)
    cost(
        "sore",
        min(MOST_FOR_SORE, sum(SORE_COSTS[level] for level in today.sore.values())),
        muscles=sorted(today.sore, key=lambda muscle: -today.sore[muscle]),
    )
    if before and (before[-1].effort or 0) >= HARD:
        cost("hard", 15 if before[-1].effort == 5 else 8)
    row = 0
    for day in reversed(before):
        if day.effort is None:
            break
        row += 1
    if row >= 3:
        cost("no_break", 8 if row == 3 else 15, days=row)
    return found


def score(week: list[Day]) -> int | None:
    """100 less every reason. None on a day without a check-in."""
    if week[-1].fatigue is None:
        return None
    return max(5, 100 - sum(one["points"] for one in costs(week)))


def advice_for(points: int | None) -> Advice | None:
    if points is None:
        return None
    return "ready" if points >= READY_FROM else "easy" if points >= EASY_FROM else "rest"


def patterns(book: list[Day]) -> list[dict]:
    """Habits that keep somebody from recovering. Each needs enough days to be worth saying."""
    week, found = book[-WEEK:], []
    nights = [day.sleep for day in week if day.sleep is not None]
    short = sum(minutes < ENOUGH for minutes in nights)
    if len(nights) >= FEW_NIGHTS and short >= FEW_NIGHTS:
        found.append({"kind": "short_nights", "n": short, "of": len(nights)})
    felt = [day.fatigue for day in week if day.fatigue]
    tired = sum(fatigue >= TIRED for fatigue in felt)
    if tired >= 3:
        found.append({"kind": "tired_days", "n": tired, "of": len(felt)})
    trained = sum(day.effort is not None for day in week)
    if trained >= 6:
        found.append({"kind": "no_rest_day", "n": trained, "of": WEEK})
    efforts = [day.effort for day in book if day.effort is not None][-3:]
    if len(efforts) == 3 and min(efforts) >= HARD:
        found.append({"kind": "all_hard", "n": 3, "of": 3})
    sore = Counter(muscle for day in week for muscle in day.sore)
    for muscle, n in sore.most_common(1):
        if n >= 4:
            found.append({"kind": "always_sore", "n": n, "of": len(felt), "muscle": muscle})
    # Does this person's own tiredness follow their nights?
    after = {True: [], False: []}
    for day in book:
        if day.sleep is not None and day.fatigue:
            after[day.sleep < ENOUGH].append(day.fatigue)
    if min(map(len, after.values())) >= FEW_NIGHTS:
        bad, good = (sum(after[kind]) / len(after[kind]) for kind in (True, False))
        if bad - good >= 1:
            found.append({"kind": "sleep_helps", "bad": round(bad, 1), "good": round(good, 1)})
    return found


def today(connection: Connection, player) -> Today:
    book = days(connection, player, WEEK)
    return Today(advice_for(score(book)), book[-1].sore)


# What the screens show


def overview(connection: Connection, player) -> dict:
    book = days(connection, player, DAYS_SHOWN + WEEK)
    shown = range(len(book) - DAYS_SHOWN, len(book))
    scores = {n: score(book[n - WEEK + 1 : n + 1]) for n in shown}
    now, points = book[-1], scores[len(book) - 1]
    nights = [day.sleep for day in book[-WEEK:] if day.sleep is not None]
    phone = connection.execute(
        "select max(updated_at) as at from nights where player_id = %s and source = 'phone'",
        [player.id],
    ).fetchone()["at"]
    last_rest = next(
        (n for n, day in enumerate(reversed(book[:-1]), 1) if day.effort is None), None
    )
    return {
        "checked": now.fatigue is not None,
        "score": points,
        "advice": "rest" if now.rested else advice_for(points),
        "resting": now.rested,
        "costs": costs(book[-WEEK:]) if points is not None else [],
        "today": {
            "sleep": now.sleep,
            "from_phone": now.from_phone,
            "fatigue": now.fatigue,
            "sore": now.sore,
        },
        "average_sleep": round(sum(nights) / len(nights)) if nights else None,
        "nights": len(nights),
        "trained": sum(day.effort is not None for day in book[-WEEK:]),
        "last_rest": last_rest,
        "patterns": patterns(book[-DAYS_SHOWN:]),
        "days": [
            {
                "day": book[n].day.isoformat(),
                "score": scores[n],
                "sleep": book[n].sleep,
                "fatigue": book[n].fatigue,
                "effort": book[n].effort,
                "rested": book[n].rested,
            }
            for n in shown
        ],
        "phone_sleep": phone and phone.isoformat(),
    }


def brief(connection: Connection, player) -> dict:
    """Recovery on the home screen and in the gym."""
    book = days(connection, player, WEEK)
    points = score(book)
    return {
        "score": points,
        "advice": "rest" if book[-1].rested else advice_for(points),
        "resting": book[-1].rested,
    }


def facts(state: Today) -> list[str]:
    """What the mentor may know: the advice, never the sleep, the tiredness or the sore places."""
    if state.advice == "rest":
        return ["Their recovery is low today. Rest is the right plan, so never push them to train."]
    if state.advice == "easy":
        return ["They are only half recovered today. An easier workout is the right plan."]
    if state.advice == "ready":
        return ["They checked in today and are well recovered."]
    return []


def opinion(state: Today) -> tuple[str, str] | None:
    """How the mentor should talk about today's recovery."""
    return state.advice and (f"recovery_{state.advice}", facts(state)[0])
