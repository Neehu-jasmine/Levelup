"""Habits: what the player wants to do on some days of the week, and what was really done.

Exercise, walking and sleep are read from workouts, counted steps and the Recovery Lab, so nobody
writes anything down twice. The other habits are ticked off by hand. A missed habit costs nothing
and never scores for the rival.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID

from psycopg import Connection
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from levelup import awards, bosses, recovery, safety, steps
from levelup.missions import Weekday
from levelup.student import one_plain_line

Category = Literal["exercise", "walking", "water", "sleep", "stretching", "meditation", "custom"]
Unit = Literal["workout", "steps", "glasses", "minutes", "times"]
State = Literal["done", "missed", "rest", "open", "free", "ahead", "before"]


@dataclass(frozen=True)
class Kind:
    unit: Unit
    usual: int
    least: int
    most: int
    counted: bool = False
    """True when the app sees it by itself, so nobody can tick it off. It pays nothing here:
    workouts and steps have XP of their own, and nobody should gain by a wrong answer on sleep."""


KINDS: dict[Category, Kind] = {
    "exercise": Kind("workout", 1, 1, 1, counted=True),
    "walking": Kind("steps", 5000, 1000, 30_000, counted=True),
    "water": Kind("glasses", 8, 1, 16),
    "sleep": Kind("minutes", 8 * 60, 6 * 60, 12 * 60, counted=True),
    "stretching": Kind("minutes", 5, 1, 60),
    "meditation": Kind("minutes", 5, 1, 60),
    "custom": Kind("times", 1, 1, 20),
}
MOST_HABITS = 12
WEEKS_SHOWN = 4
WEEK = 7
XP = 30
"""For a habit that was kept for a whole week."""
MOST_PAID = 3
"""Habits that can pay in one week, so that a long list is no way to collect XP."""
FEWEST_PAID_DAYS = 3
"""A week with fewer days than this pays nothing."""

TOO_MANY = "That is enough habits for now. Remove one before you add another."
HAVE_IT = "You already have this habit. You can change it instead."
NOT_YOURS = "That habit isn’t on your list."
COUNTS_ITSELF = "This habit ticks itself, from what you really did."
WRONG_DAY = "You can only fill in today and yesterday."
NO_NAME = "Give your habit a name."
WRONG_PLAN = "Pick the days, or how many times a week."
WRONG_AMOUNT = "That amount doesn’t fit this habit."


class Refused(Exception):
    """Holds the words for the player."""

    def __init__(self, message: str, status: int = 409):
        super().__init__(message)
        self.status = status


class Plan(BaseModel):
    """What a player can change about a habit at any time."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(default="", max_length=40)
    days: set[Weekday] | None = Field(default=None, min_length=1)
    times: int | None = Field(default=None, ge=1, le=WEEK)
    target: int = Field(ge=1)

    @field_validator("name")
    @classmethod
    def plain_name(cls, name: str) -> str:
        return one_plain_line(name)

    @model_validator(mode="after")
    def one_kind_of_plan(self) -> "Plan":
        if (self.days is None) == (self.times is None):
            raise ValueError(WRONG_PLAN)
        return self


class NewHabit(Plan):
    category: Category


class Tick(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day: date
    amount: int = Field(ge=0, le=100)
    """All of that day, not what is added, so that a double tap changes nothing."""


@dataclass(frozen=True)
class Schedule:
    from_day: date
    days: frozenset[int] | None
    times: int | None
    target: int


@dataclass
class Habit:
    id: UUID
    category: Category
    name: str | None
    created_on: date
    schedules: list[Schedule]
    """Oldest first."""
    amounts: dict[date, int] = field(default_factory=dict)
    rested: set[date] = field(default_factory=set)
    archived_on: date | None = None

    @property
    def kind(self) -> Kind:
        return KINDS[self.category]

    def plan_on(self, day: date) -> Schedule:
        return next(
            (one for one in reversed(self.schedules) if one.from_day <= day), self.schedules[0]
        )

    def done_on(self, day: date) -> bool:
        return day >= self.created_on and self.amounts.get(day, 0) >= self.plan_on(day).target

    def planned_on(self, day: date) -> bool:
        """True on a day that was picked. A number of times a week leaves the day open."""
        days = self.plan_on(day).days
        return day >= self.created_on and days is not None and day.weekday() in days

    def missed_on(self, day: date, today: date) -> bool:
        """True on a day that is over and asked for something. A number of times a week is asked
        for on Sunday, unless they rested that week. A removed habit asks for nothing more."""
        if day >= (self.archived_on or today):
            return False
        if self.plan_on(day).days is not None:
            return self.state(day, today) == "missed"
        week = {day - timedelta(days=n) for n in range(WEEK)}
        last = day == bosses.monday_of(day) + timedelta(days=WEEK - 1)
        return (
            day >= self.created_on and last and not self.week(day).full and not week & self.rested
        )

    def state(self, day: date, today: date) -> State:
        if day < self.created_on:
            return "before"
        if day > today:
            return "ahead"
        if self.done_on(day):
            return "done"
        if day in self.rested:
            return "rest"
        if day == today:
            wanted = self.planned_on(day) or (
                self.plan_on(day).days is None and not self.week(day).full
            )
            return "open" if wanted else "free"
        return "missed" if self.planned_on(day) else "free"

    def week(self, day: date) -> "Week":
        """How far they are in the week that this day belongs to. A rest day asks for nothing."""
        monday = bosses.monday_of(day)
        days = [
            one
            for one in (monday + timedelta(days=n) for n in range(WEEK))
            if one >= self.created_on
        ]
        done = [one for one in days if self.done_on(one)]
        if times := self.plan_on(days[-1]).times:
            return Week(len(done), min(times, len(days)), len(done))
        wanted = [
            one
            for one in days
            if self.planned_on(one) and (one not in self.rested or self.done_on(one))
        ]
        return Week(sum(one in done for one in wanted), len(wanted), len(done))


@dataclass(frozen=True)
class Week:
    done: int
    need: int
    days_done: int

    @property
    def full(self) -> bool:
        return self.need > 0 and self.done >= self.need

    @property
    def pays(self) -> bool:
        return self.full and self.days_done >= FEWEST_PAID_DAYS


# Reading


def find_all(
    connection: Connection, player, first: date, last: date, removed: bool = False
) -> list[Habit]:
    """The player's habits, with what was done on these days. `removed` adds the old ones."""
    rows = connection.execute(
        "select id, category, name, created_on, archived_on from habits "
        "where player_id = %s and (%s or archived_on is null) order by created_at, id",
        [player.id, removed],
    ).fetchall()
    if not rows:
        return []
    found = {row["id"]: Habit(**row, schedules=[]) for row in rows}
    ids = list(found)
    for row in connection.execute(
        "select habit_id, from_day, days, times, target from habit_schedules "
        "where habit_id = any(%s) order by from_day",
        [ids],
    ):
        days = None if row["days"] is None else frozenset(row["days"])
        found[row["habit_id"]].schedules.append(
            Schedule(row["from_day"], days, row["times"], row["target"])
        )
    for row in connection.execute(
        "select habit_id, day, amount from habit_logs "
        "where habit_id = any(%s) and day between %s and %s",
        [ids, first, last],
    ):
        found[row["habit_id"]].amounts[row["day"]] = row["amount"]
    rested = {
        row["day"]
        for row in connection.execute(
            "select day from rest_days where player_id = %s and day between %s and %s",
            [player.id, first, last],
        )
    }
    for habit in found.values():
        habit.rested = rested
        if habit.kind.counted:
            habit.amounts = seen_by_the_app(connection, player, habit.category, first, last)
    return list(found.values())


def seen_by_the_app(
    connection: Connection, player, category: Category, first: date, last: date
) -> dict[date, int]:
    if category == "walking":  # Typed steps are not counted ones.
        walked = steps.days(connection, player, first, last)
        return {day.day: day.counted for day in walked if day.counted}
    if category == "sleep":
        nights = recovery.days(connection, player, (player.today() - first).days + 1)
        return {night.day: night.sleep for night in nights if night.sleep and night.day <= last}
    rows = connection.execute(
        "select distinct for_date from training "
        "where player_id = %s and earned_point and for_date between %s and %s",
        [player.id, first, last],
    )
    return {row["for_date"]: 1 for row in rows}


def this_week(connection: Connection, player) -> list[Habit]:
    """Also holds yesterday, on a Monday."""
    today = player.today()
    return find_all(connection, player, bosses.monday_of(today) - timedelta(days=1), today)


def brief(connection: Connection, player) -> dict:
    """What is on today, for the home screen, and how many habits there are in all."""
    today, found = player.today(), this_week(connection, player)
    return {
        "day": today.isoformat(),
        "count": len(found),
        "today": [
            as_json(habit, today)
            for habit in found
            if habit.state(today, today) in ("open", "done", "rest")
        ],
    }


def overview(connection: Connection, player) -> dict:
    today = player.today()
    monday = bosses.monday_of(today)
    first = monday - timedelta(weeks=WEEKS_SHOWN - 1)
    shown = [first + timedelta(days=n) for n in range(WEEKS_SHOWN * WEEK)]
    found = []
    for habit in find_all(connection, player, first, today):
        plan, states = habit.plan_on(today), [habit.state(day, today) for day in shown]
        found.append(
            as_json(habit, today)
            | {
                "days": None if plan.days is None else sorted(plan.days),
                "times": plan.times,
                "history": states,
                "kept": states.count("done"),
            }
        )
    return {
        "day": today.isoformat(),
        "first": first.isoformat(),
        "habits": found,
        "paid": paid(connection, player.id, monday),
        "most_paid": MOST_PAID,
        "xp": XP,
        "kinds": {
            name: {"unit": kind.unit, "usual": kind.usual, "least": kind.least, "most": kind.most}
            for name, kind in KINDS.items()
        },
        "room": len(found) < MOST_HABITS,
    }


def as_json(habit: Habit, today: date) -> dict:
    yesterday, week = today - timedelta(days=1), habit.week(today)
    state = habit.state(today, today)
    return {
        "id": str(habit.id),
        "category": habit.category,
        "name": habit.name,
        "unit": habit.kind.unit,
        "target": habit.plan_on(today).target,
        "amount": habit.amounts.get(today, 0),
        "state": state,
        "counted": habit.kind.counted,
        "week": {"done": week.done, "need": week.need, "full": week.full},
        # A kind word instead of a reproach, and only on a day when there is something to do.
        "fresh_start": state == "open" and habit.state(yesterday, today) == "missed",
        "yesterday": yesterday.isoformat()
        if not habit.kind.counted and habit.state(yesterday, today) == "missed"
        else None,
    }


def facts(connection: Connection, player) -> str:
    """All that a mentor hears about habits. Never a name, because those can be private."""
    todays = brief(connection, player)["today"]
    asked = [habit for habit in todays if habit["state"] != "rest"]
    if not asked:
        return ""
    done = sum(habit["state"] == "done" for habit in asked)
    return f"Of their {len(asked)} habits for today, {done} are done. Never tease them about this."


# Changing


def check(category: Category, plan: Plan) -> None:
    kind = KINDS[category]
    if not kind.least <= plan.target <= kind.most:
        raise Refused(WRONG_AMOUNT, 422)
    if category == "custom" and not plan.name:
        raise Refused(NO_NAME, 422)


def check_words(name: str, language: str) -> None:
    """Somebody who writes down a danger gets help and no habit."""
    mode = safety.read_words(name)
    if mode in safety.FIXED_MODES:
        raise Refused(safety.stored_reply(mode, language), 422)


def add(connection: Connection, player, new: NewHabit) -> None:
    check(new.category, new)
    check_words(new.name, player.language)
    one_at_a_time(connection, player.id)
    have = connection.execute(
        "select count(*) as n from habits where player_id = %s and archived_on is null",
        [player.id],
    ).fetchone()
    if have["n"] >= MOST_HABITS:
        raise Refused(TOO_MANY)
    try:
        with connection.transaction():
            row = connection.execute(
                "insert into habits (player_id, category, name, created_on) "
                "values (%s, %s, %s, %s) returning id",
                [
                    player.id,
                    new.category,
                    new.name if new.category == "custom" else None,
                    player.today(),
                ],
            ).fetchone()
    except UniqueViolation as error:
        raise Refused(HAVE_IT) from error
    schedule(connection, row["id"], new, player.today())


def change(connection: Connection, player, habit_id: UUID, new: Plan) -> None:
    category = category_of(connection, player.id, habit_id)
    check(category, new)
    check_words(new.name, player.language)
    if category == "custom":
        connection.execute("update habits set name = %s where id = %s", [new.name, habit_id])
    schedule(connection, habit_id, new, player.today())


def schedule(connection: Connection, habit_id: UUID, plan: Plan, today: date) -> None:
    connection.execute(
        "insert into habit_schedules values (%s, %s, %s, %s, %s) "
        "on conflict (habit_id, from_day) do update "
        "set days = excluded.days, times = excluded.times, target = excluded.target",
        [habit_id, today, plan.days and sorted(plan.days), plan.times, plan.target],
    )


def remove(connection: Connection, player, habit_id: UUID) -> None:
    category_of(connection, player.id, habit_id)
    connection.execute(
        "update habits set archived_on = %s where id = %s", [player.today(), habit_id]
    )


def tick(connection: Connection, player, habit_id: UUID, new: Tick, at: datetime) -> None:
    if KINDS[category_of(connection, player.id, habit_id)].counted:
        raise Refused(COUNTS_ITSELF)
    created = connection.execute(
        "select created_on from habits where id = %s", [habit_id]
    ).fetchone()["created_on"]
    today = player.today()
    if not max(created, today - timedelta(days=1)) <= new.day <= today:
        raise Refused(WRONG_DAY, 422)
    connection.execute(
        "insert into habit_logs values (%s, %s, %s, %s) on conflict (habit_id, day) "
        "do update set amount = excluded.amount, updated_at = excluded.updated_at",
        [habit_id, new.day, new.amount, at],
    )


def category_of(connection: Connection, player_id: UUID, habit_id: UUID) -> Category:
    row = connection.execute(
        "select category from habits "
        "where id = %s and player_id = %s and archived_on is null for update",
        [habit_id, player_id],
    ).fetchone()
    if row is None:
        raise Refused(NOT_YOURS, 404)
    return row["category"]


def one_at_a_time(connection: Connection, player_id: UUID) -> None:
    """Until the end of the transaction, so two quick taps cannot both slip under a limit."""
    connection.execute("select pg_advisory_xact_lock(hashtext(%s))", [f"habits-{player_id}"])


# Rewards


def reasons(monday: date) -> str:
    return f"habit-{monday.isoformat()}-"


def paid(connection: Connection, player_id: UUID, monday: date) -> int:
    row = connection.execute(
        "select count(*) as n from bonus_xp where player_id = %s and starts_with(reason, %s)",
        [player_id, reasons(monday)],
    ).fetchone()
    return row["n"]


def settle(connection: Connection, player) -> None:
    """Pays for every habit that was kept for a week. Safe to repeat. Last week is looked at again,
    because its last evening can be filled in on Monday."""
    today = player.today()
    this = bosses.monday_of(today)
    last = this - timedelta(days=WEEK)
    earning = [one for one in find_all(connection, player, last, today) if not one.kind.counted]
    for monday in (last, this):
        full = [
            habit
            for habit in earning
            if habit.created_on < monday + timedelta(days=WEEK) and habit.week(monday).pays
        ]
        if full:
            pay(connection, player.id, monday, full)


def pay(connection: Connection, player_id: UUID, monday: date, full: Iterable[Habit]) -> None:
    one_at_a_time(connection, player_id)
    for habit in full:
        if paid(connection, player_id, monday) >= MOST_PAID:
            return
        awards.pay(connection, player_id, f"{reasons(monday)}{habit.id}", XP)
