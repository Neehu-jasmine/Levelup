"""Steps: the daily goal, walks, the weekly walking challenge and the link to the Android app.

Only steps that a sensor counted earn XP. Typed numbers are shown, and that is all they do.
"""

import secrets
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from psycopg import Connection
from pydantic import BaseModel, ConfigDict, Field

from levelup import awards, recovery
from levelup.accounts import hash_token

MOST_A_DAY = 60_000
FASTEST = 240
"""Steps a minute. Sprinters do more, but nobody does for long."""
DAYS_BACK = 7
"""How old a day may be when the phone sends it, for a phone that was offline."""
KM_PER_STEP = 0.00072
KCAL_PER_STEP = 0.04
"""Both are averages for adults, so the app always says "about"."""

GOAL_XP = 20
WALK_XP = 15
WEEK_XP = 60
WEEK_DAYS = 5
CODE_LIFETIME = timedelta(minutes=10)
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
LONGEST_WALK = timedelta(hours=3)

SUGGESTED = {"beginner": 5000, "regular": 7500, "advanced": 10_000}
GENTLE = 4000
"""Suggested to a player with an injury or a joint to protect."""
WALKS = {"beginner": 500, "regular": 1000, "advanced": 1500}

TOO_MANY = "That is more steps than anybody could have walked so far today."
TOO_FAST = "Those steps came too fast to be real. This walk was not saved."
NO_CODE = "This code is wrong or too old. Get a new one in LEVELUP."
NO_WALK = "This walk has already ended. Start a new one."
NO_STEPS = "No steps have been counted yet. Go for a short walk first."
Problem = Literal["permission", "unavailable", "update", "failed"]


class Refused(Exception):
    """The steps cannot be saved, with the reason for the player."""


class NewGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: int = Field(ge=2000, le=30_000)


class Count(BaseModel):
    model_config = ConfigDict(extra="forbid")
    count: int = Field(ge=0, le=MOST_A_DAY)


class PhoneDay(BaseModel):
    day: date
    count: int = Field(ge=0)
    typed: int = Field(default=0, ge=0)
    """Steps that somebody typed into a health app. No sensor saw them."""


class Sync(BaseModel):
    model_config = ConfigDict(extra="forbid")
    days: list[PhoneDay] = Field(default=[], max_length=31)
    nights: list[recovery.PhoneNight] = Field(default=[], max_length=31)
    """Sleep, which older versions of the app do not send."""
    problem: Problem | None = None


@dataclass(frozen=True)
class Day:
    day: date
    count: int
    """The biggest number any source gave."""
    counted: int
    """The biggest number a sensor gave."""
    goal: int
    rested: bool

    @property
    def met(self) -> bool:
        return self.goal > 0 and self.counted >= self.goal

    def as_json(self) -> dict:
        return {
            "day": self.day.isoformat(),
            "count": self.count,
            "goal": self.goal,
            "met": self.met,
            "rested": self.rested,
        }


def suggested(player) -> int:
    return GENTLE if player.limits else SUGGESTED[player.fitness_level]


def most_by_now(player, moment: datetime) -> int:
    """How many steps fit into today so far."""
    clock = moment.astimezone(ZoneInfo(player.timezone))
    return min(MOST_A_DAY, (clock.hour * 60 + clock.minute + 1) * FASTEST)


# Goals


def set_goal(connection: Connection, player, goal: int) -> None:
    """A higher goal counts today. A lower one waits for tomorrow, so it cannot buy today's XP."""
    today = player.today()
    now = goal_on(goals(connection, player.id), today)
    start = today if goal >= now else today + timedelta(days=1)
    connection.execute(
        "delete from step_goals where player_id = %s and from_day >= %s", [player.id, start]
    )
    connection.execute("insert into step_goals values (%s, %s, %s)", [player.id, start, goal])


def goals(connection: Connection, player_id: UUID) -> list[tuple[date, int]]:
    rows = connection.execute(
        "select from_day, goal from step_goals where player_id = %s order by from_day", [player_id]
    )
    return [(row["from_day"], row["goal"]) for row in rows]


def goal_on(known: list[tuple[date, int]], day: date) -> int:
    """Zero before the first goal."""
    return next((goal for start, goal in reversed(known) if start <= day), 0)


# Counting


def save(connection: Connection, player_id, day: date, source: str, count: int, at) -> None:
    connection.execute(
        "insert into steps values (%s, %s, %s, %s, %s) on conflict (player_id, day, source) "
        "do update set count = excluded.count, updated_at = excluded.updated_at",
        [player_id, day, source, count, at],
    )


def type_in(connection: Connection, player, count: int, moment: datetime) -> None:
    if count > most_by_now(player, moment):
        raise Refused(TOO_MANY)
    save(connection, player.id, player.today(), "typed", count, moment)


def days(connection: Connection, player, first: date, last: date) -> list[Day]:
    rows = connection.execute(
        "select day, max(count) as count, "
        "coalesce(max(count) filter (where source <> 'typed'), 0) as counted "
        "from steps where player_id = %s and day between %s and %s group by day",
        [player.id, first, last],
    )
    found = {row["day"]: row for row in rows}
    rested = {
        row["day"]
        for row in connection.execute("select day from rest_days where player_id = %s", [player.id])
    }
    known = goals(connection, player.id)
    result = []
    for n in range((last - first).days + 1):
        day = first + timedelta(days=n)
        row = found.get(day, {"count": 0, "counted": 0})
        result.append(
            Day(day, row["count"], row["counted"], goal_on(known, day), rested=day in rested)
        )
    return result


def start_walk(connection: Connection, player, moment: datetime) -> str:
    connection.execute(
        "delete from walks where player_id = %s and finished_at is null", [player.id]
    )
    row = connection.execute(
        "insert into walks (player_id, for_date, started_at) values (%s, %s, %s) returning id",
        [player.id, player.today(), moment],
    ).fetchone()
    return str(row["id"])


def end_walk(connection: Connection, player, walk_id: UUID, count: int, moment: datetime) -> None:
    walk = connection.execute(
        "select * from walks where id = %s and player_id = %s and finished_at is null for update",
        [walk_id, player.id],
    ).fetchone()
    if walk is None or moment - walk["started_at"] > LONGEST_WALK:
        raise Refused(NO_WALK)
    # The server's own clock decides how many steps are possible.
    minutes = (moment - walk["started_at"]).total_seconds() / 60
    if count > minutes * FASTEST + 10:
        raise Refused(TOO_FAST)
    connection.execute(
        "update walks set finished_at = %s, count = %s where id = %s", [moment, count, walk_id]
    )
    total = connection.execute(
        "select sum(count) as n from walks where player_id = %s and for_date = %s",
        [player.id, walk["for_date"]],
    ).fetchone()["n"]
    save(connection, player.id, walk["for_date"], "walk", min(total, MOST_A_DAY), moment)


# The Android app


def new_code(connection: Connection, player_id: UUID, moment: datetime) -> str:
    code = "".join(secrets.choice(CODE_LETTERS) for _ in range(8))
    connection.execute(
        "insert into step_links (player_id, code_hash, code_expires) values (%s, %s, %s) "
        "on conflict (player_id) do update set code_hash = excluded.code_hash, "
        "code_expires = excluded.code_expires",
        [player_id, hash_token(code), moment + CODE_LIFETIME],
    )
    return code


def use_code(connection: Connection, code: str, moment: datetime) -> str:
    """Gives the phone its own token. A code works once, and a new phone replaces the old one."""
    token = secrets.token_urlsafe(32)
    row = connection.execute(
        "update step_links set token_hash = %s, linked_at = %s, last_sync = null, problem = null, "
        "code_hash = null, code_expires = null "
        "where code_hash = %s and code_expires > %s returning player_id",
        [hash_token(token), moment, hash_token(code.replace("-", "").strip().upper()), moment],
    ).fetchone()
    if row is None:
        raise Refused(NO_CODE)
    return token


def owner(connection: Connection, token: str) -> UUID | None:
    row = connection.execute(
        "select player_id from step_links where token_hash = %s", [hash_token(token)]
    ).fetchone()
    return row and row["player_id"]


def unlink(connection: Connection, player_id: UUID) -> None:
    connection.execute("delete from step_links where player_id = %s", [player_id])


def sync(connection: Connection, player, new: Sync, moment: datetime) -> list[str]:
    """Saves what the phone counted. Impossible days are left out and named in the answer."""
    today, refused = player.today(), []
    for item in new.days:
        most = most_by_now(player, moment) if item.day == today else MOST_A_DAY
        old = item.day < today - timedelta(days=DAYS_BACK)
        if old or item.day > today or item.count > most:
            refused.append(item.day.isoformat())
            continue
        save(connection, player.id, item.day, "phone", item.count, moment)
        if item.typed and item.count + item.typed <= most:
            save(connection, player.id, item.day, "typed", item.count + item.typed, moment)
    connection.execute(
        "update step_links set last_sync = case when %s::text is null then %s else last_sync end, "
        "problem = %s where player_id = %s",
        [new.problem, moment, new.problem, player.id],
    )
    return refused


# Rewards


def reward(connection: Connection, player) -> None:
    """Pays for goals, walks and the week. Safe to repeat: each can pay only once."""
    today = player.today()
    first = max(player.joined(), today - timedelta(days=DAYS_BACK))
    for day in days(connection, player, first, today):
        if day.met and not day.rested:
            awards.pay(connection, player.id, f"steps-{day.day}", GOAL_XP)
    if walked(connection, player) >= WALKS[player.fitness_level]:
        awards.pay(connection, player.id, f"walk-{today}", WALK_XP)
    week = this_week(connection, player)
    if week["complete"]:
        awards.pay(connection, player.id, f"stepweek-{week['monday']}", WEEK_XP)


def walked(connection: Connection, player) -> int:
    """The longest walk of today."""
    return connection.execute(
        "select coalesce(max(count), 0) as n from walks "
        "where player_id = %s and for_date = %s and finished_at is not null",
        [player.id, player.today()],
    ).fetchone()["n"]


def this_week(connection: Connection, player) -> dict:
    """Five good days out of seven are enough, and rest lowers the target."""
    today = player.today()
    monday = today - timedelta(days=today.weekday())
    week = days(connection, player, monday, monday + timedelta(days=6))
    open_days = [day for day in week if day.goal and not day.rested and day.day >= player.joined()]
    typical = max((day.goal for day in open_days), default=0)
    target = typical * min(WEEK_DAYS, len(open_days))
    done = sum(day.counted for day in week)
    return {
        "monday": monday.isoformat(),
        "done": done,
        "target": target,
        "complete": target > 0 and done >= target,
        "xp": WEEK_XP,
    }


def streaks(found: list[Day], today: date) -> tuple[int, int]:
    """Days in a row with the goal reached, now and at best. Rest never breaks one."""
    run = best = 0
    for day in found:
        if day.met:
            run += 1
            best = max(best, run)
        elif day.day < today and day.goal and not day.rested:
            run = 0
    return run, best


# Looking back


def overview(connection: Connection, player) -> dict:
    today = player.today()
    first = min([start for start, _ in goals(connection, player.id)] + [today - timedelta(days=29)])
    found = days(connection, player, first, today)
    now, best = streaks(found, today)
    month = found[-30:]
    walked_days = [day.count for day in month if day.count]
    link = connection.execute(
        "select linked_at, last_sync, problem from step_links "
        "where player_id = %s and token_hash is not null",
        [player.id],
    ).fetchone()
    later = [
        goal for start, goal in goals(connection, player.id) if start == today + timedelta(days=1)
    ]
    count = found[-1].count
    return {
        **brief_of(found[-1]),
        "typed": found[-1].count > found[-1].counted,
        "suggested": suggested(player),
        "goal_tomorrow": later[0] if later else None,
        "km": round(count * KM_PER_STEP, 1),
        "kcal": round(count * KCAL_PER_STEP),
        "xp": GOAL_XP,
        "streak": now,
        "best_streak": best,
        "walk": {
            "done": walked(connection, player),
            "target": WALKS[player.fitness_level],
            "xp": WALK_XP,
        },
        "week": this_week(connection, player),
        "days": [day.as_json() for day in month],
        "average": round(sum(walked_days) / len(walked_days)) if walked_days else 0,
        "goals_met": sum(day.met for day in month),
        "phone": link
        and {
            "linked_at": link["linked_at"].isoformat(),
            "last_sync": link["last_sync"] and link["last_sync"].isoformat(),
            "problem": link["problem"],
        },
    }


def brief(connection: Connection, player) -> dict:
    """For the home screen."""
    today = player.today()
    return brief_of(days(connection, player, today, today)[0])


def brief_of(day: Day) -> dict:
    return {"count": day.count, "goal": day.goal, "met": day.met, "paused": day.rested}


def forget(connection: Connection, player_id: UUID) -> None:
    """Every number, walk and goal, and the link to the phone. XP already earned stays."""
    for table in ("steps", "step_goals", "walks", "step_links"):
        connection.execute(f"delete from {table} where player_id = %s", [player_id])


def opinion(connection: Connection, player, moment: datetime) -> tuple[str, str]:
    """What the mentor says about the steps: a mood and the facts behind it."""
    today = player.today()
    before, now = days(connection, player, today - timedelta(days=1), today)
    if not now.goal:
        raise Refused(NO_STEPS)
    facts = f"Their goal is {now.goal} steps a day. Today they have {now.count} steps."
    if now.count > now.counted:
        facts += " They typed that number in themselves and no sensor saw it."
    if now.met:
        run, _ = streaks(days(connection, player, today - timedelta(days=60), today), today)
        if run > 1:
            facts += f" That is {run} days in a row."
        return "steps_done", facts
    if now.count < now.goal:
        facts += f" {now.goal - now.count} are missing."
    if now.count > now.counted:
        return "steps_typed", facts
    hour = moment.astimezone(ZoneInfo(player.timezone)).hour
    if hour < 12:
        missed = before.goal and before.count and not before.met and not before.rested
        if missed:
            facts += f" Yesterday they stopped at {before.count}."
        return "steps_early", facts
    return ("steps_low" if now.count * 2 < now.goal else "steps_close"), facts
