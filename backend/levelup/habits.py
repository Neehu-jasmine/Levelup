"""Habits: what the player wants to do on some days of the week, and what was really done.

Exercise, walking and sleep are read from workouts, counted steps and the Recovery Lab, so nobody
writes anything down twice. The other habits are ticked off by hand. A missed habit costs nothing
and never scores for the rival.

On screen each habit is a daily quest. The app sets its difficulty and its XP from the amount.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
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
Part = Literal["morning", "afternoon", "evening"]
Difficulty = Literal["easy", "medium", "hard"]
Picture = Literal[
    "star", "book", "food", "sun", "brush", "music", "heart", "leaf", "phone", "broom", "coin"
]
State = Literal["done", "missed", "rest", "open", "free", "ahead", "before"]


@dataclass(frozen=True)
class Kind:
    unit: Unit
    usual: int
    least: int
    most: int
    part: Part
    medium: int
    """From this amount on it is no longer easy."""
    hard: int | None = None
    counted: bool = False
    """True when the app sees it by itself, so nobody can tick it off. It pays nothing here:
    workouts and steps have XP of their own, and nobody should gain by a wrong answer on sleep."""


KINDS: dict[Category, Kind] = {
    "exercise": Kind("workout", 1, 1, 1, "afternoon", 1, 1, counted=True),
    "walking": Kind("steps", 5000, 1000, 30_000, "morning", 4000, 8000, counted=True),
    # Never hard, so that nobody gains by drinking too much.
    "water": Kind("glasses", 8, 1, 16, "morning", 6),
    "sleep": Kind("minutes", 8 * 60, 6 * 60, 12 * 60, "evening", 0, counted=True),
    "stretching": Kind("minutes", 5, 1, 60, "morning", 5, 15),
    "meditation": Kind("minutes", 5, 1, 60, "evening", 5, 15),
    "custom": Kind("times", 1, 1, 20, "afternoon", 2, 4),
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

QUEST_XP: dict[Difficulty, int] = {"easy": 3, "medium": 5, "hard": 8}
"""For a habit that was ticked off on one day."""
MOST_QUESTS = 3
"""Quests that can pay in one day."""
FULL_DAY_XP = 5
FULL_DAY = 3
"""A complete day has at least this many quests."""
WEEKS_IN_DETAIL = 8

TOO_MANY = "That is enough habits for now. Remove one before you add another."
HAVE_IT = "You already have this habit. You can change it instead."
NO_SUCH_MONTH = "There’s nothing to show for that month."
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
    # What is left out stays as it was, or as usual for a new habit.
    part: Part | None = None
    note: str | None = Field(default=None, max_length=200)
    icon: Picture | None = None
    remind_at: time | None = None

    @field_validator("name")
    @classmethod
    def plain_name(cls, name: str) -> str:
        return one_plain_line(name)

    @field_validator("note")
    @classmethod
    def plain_note(cls, note: str | None) -> str | None:
        return note and one_plain_line(note)

    @field_validator("remind_at")
    @classmethod
    def clock_time(cls, at: time | None) -> time | None:
        return at and time(at.hour, at.minute)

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
    part: Part = "afternoon"
    note: str = ""
    icon: Picture = "star"
    remind_at: time | None = None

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

    def difficulty_on(self, day: date) -> Difficulty:
        target = self.plan_on(day).target
        if self.kind.hard and target >= self.kind.hard:
            return "hard"
        return "medium" if target >= self.kind.medium else "easy"

    def xp_on(self, day: date) -> int:
        """What ticking it off is worth. Nothing when the app counts it."""
        return 0 if self.kind.counted else QUEST_XP[self.difficulty_on(day)]

    def quest_on(self, day: date, today: date) -> State | None:
        """How it stands on one day of the calendar, or None when nothing was asked or done."""
        state = self.state(day, today)
        if state == "done":
            return state
        if self.archived_on and day >= self.archived_on:
            return None
        if state == "ahead":
            return state if self.planned_on(day) else None
        if state == "rest":
            return state if self.planned_on(day) else None
        return state if state in ("missed", "open") else None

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
        "select id, category, name, created_on, archived_on, part, note, icon, remind_at "
        "from habits "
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
        "earned": earned(connection, player.id, today, today),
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
                "note": habit.note,
            }
        )
    return {
        "day": today.isoformat(),
        "first": first.isoformat(),
        "habits": found,
        "paid": paid(connection, player.id, monday),
        "most_paid": MOST_PAID,
        "xp": XP,
        "quest_xp": QUEST_XP,
        "most_quests": MOST_QUESTS,
        "full_day": {"quests": FULL_DAY, "xp": FULL_DAY_XP},
        "kinds": {
            name: {
                "unit": kind.unit,
                "usual": kind.usual,
                "least": kind.least,
                "most": kind.most,
                "part": kind.part,
                "medium": kind.medium,
                "hard": kind.hard,
                "counted": kind.counted,
            }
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
        "part": habit.part,
        "icon": habit.icon,
        "difficulty": habit.difficulty_on(today),
        "xp": habit.xp_on(today),
        "remind_at": habit.remind_at and habit.remind_at.strftime("%H:%M"),
        "week": {"done": week.done, "need": week.need, "full": week.full},
        # A kind word instead of a reproach, and only on a day when there is something to do.
        "fresh_start": state == "open" and habit.state(yesterday, today) == "missed",
        "yesterday": yesterday.isoformat()
        if not habit.kind.counted and habit.state(yesterday, today) == "missed"
        else None,
    }


def calendar(connection: Connection, player, month: date) -> dict:
    """One month, day by day, with every quest that was asked for or done."""
    today = player.today()
    last = (month + timedelta(days=31)).replace(day=1) - timedelta(days=1)
    if not player.joined().replace(day=1) <= month <= today + timedelta(days=31):
        raise Refused(NO_SUCH_MONTH, 422)
    until = max(month, min(last, today))
    found = find_all(connection, player, bosses.monday_of(month), until, removed=True)
    paid_for = earned(connection, player.id, month, last)
    days, shown = [], set()
    for day in (month + timedelta(days=n) for n in range(last.day)):
        quests = {
            habit.id: state for habit in found if (state := habit.quest_on(day, today)) is not None
        }
        shown |= set(quests)
        prefix = f"{day.isoformat()}-"
        days.append(
            {
                "day": day.isoformat(),
                "state": day_state(day, today, list(quests.values()), found),
                "done": sum(state == "done" for state in quests.values()),
                "asked": sum(state != "rest" for state in quests.values()),
                "xp": sum(xp for key, xp in paid_for.items() if key.startswith(prefix)),
                "quests": [{"id": str(one), "state": state} for one, state in quests.items()],
            }
        )
    past = [day for day in days if day["day"] < today.isoformat()]
    return {
        "month": month.strftime("%Y-%m"),
        "first": player.joined().strftime("%Y-%m"),
        "today": today.isoformat(),
        "days": days,
        "habits": [
            {
                "id": str(habit.id),
                "category": habit.category,
                "name": habit.name,
                "icon": habit.icon,
                "part": habit.part,
            }
            for habit in found
            if habit.id in shown
        ],
        "kept": sum(day["done"] for day in past),
        "asked": sum(day["asked"] for day in past),
        "full_days": sum(full_day(found, date.fromisoformat(day["day"])) for day in days),
    }


def day_state(day: date, today: date, states: list[State], found: list[Habit]) -> str:
    if day > today:
        return "ahead" if states else "free"
    asked = [state for state in states if state != "rest"]
    if not asked:
        return "rest" if any(day in habit.rested for habit in found) else "free"
    done = asked.count("done")
    if done == len(asked):
        return "done"
    if done:
        return "partial"
    return "open" if day == today else "missed"


def detail(connection: Connection, player, habit_id: UUID) -> dict:
    """Everything about one habit, from the day it was made."""
    category_of(connection, player.id, habit_id)
    today = player.today()
    first = min(player.joined(), today - timedelta(weeks=WEEKS_IN_DETAIL))
    [habit] = [
        one
        for one in find_all(connection, player, bosses.monday_of(first), today)
        if one.id == habit_id
    ]
    span = [
        habit.created_on + timedelta(days=n) for n in range((today - habit.created_on).days + 1)
    ]
    monday = bosses.monday_of(today)
    weeks = [
        one
        for one in (monday - timedelta(weeks=n) for n in reversed(range(WEEKS_IN_DETAIL)))
        if one + timedelta(days=WEEK) > habit.created_on
    ]
    done, asked = consistency(habit, today)
    best, now = runs(habit, span, today)
    return {
        "id": str(habit.id),
        "created_on": habit.created_on.isoformat(),
        "days_done": sum(habit.done_on(day) for day in span),
        "done": done,
        "asked": asked,
        "best_run": best,
        "run": now,
        "xp": xp_of(connection, player.id, habit_id),
        "weeks": [
            {"from": one.isoformat(), "done": week.done, "need": week.need, "full": week.full}
            for one in weeks
            for week in [habit.week(one)]
        ],
    }


def consistency(habit: Habit, today: date) -> tuple[int, int]:
    """What was kept out of what was asked. Today and this week can still change, so what is
    missing there isn't counted yet, and rest is never asked for."""
    done = asked = 0
    for n in range((today - habit.created_on).days + 1):
        day = habit.created_on + timedelta(days=n)
        times = habit.plan_on(day).times
        if times is None:
            wanted = habit.quest_on(day, today) in ("done", "missed")
            asked += wanted and habit.planned_on(day)
            done += habit.planned_on(day) and habit.done_on(day)
        elif day == bosses.monday_of(day) + timedelta(days=WEEK - 1) and day < today:
            week = habit.week(day)
            rested = any(day - timedelta(days=n) in habit.rested for n in range(WEEK))
            kept = min(week.done, week.need)
            done += kept
            asked += kept if rested else week.need
    return done, asked


def runs(habit: Habit, span: list[date], today: date) -> tuple[int, int]:
    """The longest and the present row of kept days. Days off and rest never end it."""
    best = run = 0
    for day in span:
        if habit.done_on(day):
            run += 1
            best = max(best, run)
        elif habit.missed_on(day, today):
            run = 0
    return best, run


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


def add(connection: Connection, player, new: NewHabit, at: datetime) -> None:
    check(new.category, new)
    check_words(f"{new.name} {new.note or ''}", player.language)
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
                "insert into habits (player_id, category, name, created_on, part) "
                "values (%s, %s, %s, %s, %s) returning id",
                [
                    player.id,
                    new.category,
                    new.name if new.category == "custom" else None,
                    player.today(),
                    new.part or KINDS[new.category].part,
                ],
            ).fetchone()
    except UniqueViolation as error:
        raise Refused(HAVE_IT) from error
    describe(connection, row["id"], new, at)
    schedule(connection, row["id"], new, player.today())


def change(
    connection: Connection, player, habit_id: UUID, new: Plan, at: datetime | None = None
) -> None:
    category = category_of(connection, player.id, habit_id)
    check(category, new)
    check_words(f"{new.name} {new.note or ''}", player.language)
    describe(connection, habit_id, new, at)
    if category == "custom":
        connection.execute("update habits set name = %s where id = %s", [new.name, habit_id])
    schedule(connection, habit_id, new, player.today())


def describe(connection: Connection, habit_id: UUID, plan: Plan, at: datetime | None) -> None:
    """Only what was sent changes, so a plan made by voice leaves the rest alone."""
    try:
        with connection.transaction():
            connection.execute(
                "update habits set part = coalesce(%s, part), note = coalesce(%s, note), "
                "icon = coalesce(%s, icon) where id = %s",
                [plan.part, plan.note, plan.icon, habit_id],
            )
    except UniqueViolation as error:
        raise Refused(HAVE_IT) from error
    if "remind_at" in plan.model_fields_set:
        connection.execute(
            "update habits set remind_at = %(time)s, remind_set_at = %(at)s "
            "where id = %(id)s and remind_at is distinct from %(time)s",
            {"time": plan.remind_at, "at": at, "id": habit_id},
        )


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


def quest_reasons(day: date) -> str:
    return f"habitday-{day.isoformat()}-"


def earned(connection: Connection, player_id: UUID, first: date, last: date) -> dict[str, int]:
    """XP for single days. The keys are such as “2026-12-28-” and the habit, or “all” for a
    complete day."""
    rows = connection.execute(
        "select substr(reason, 10) as key, amount from bonus_xp where player_id = %s "
        "and starts_with(reason, 'habitday-') and substr(reason, 10, 10) between %s and %s",
        [player_id, first.isoformat(), last.isoformat()],
    )
    return {row["key"]: row["amount"] for row in rows}


def xp_of(connection: Connection, player_id: UUID, habit_id: UUID) -> int:
    row = connection.execute(
        "select coalesce(sum(amount), 0) as xp from bonus_xp where player_id = %s "
        "and reason ~ '^habit(day)?-' and right(reason, 36) = %s",
        [player_id, str(habit_id)],
    ).fetchone()
    return row["xp"]


def full_day(found: Iterable[Habit], day: date) -> bool:
    """True when every quest of a day was done, and there were enough of them. Sleep is left out,
    because nobody should gain by a wrong answer on it. A quest that was made on that very day
    only counts once it is done, so adding one takes nothing away."""
    asked = [
        habit
        for habit in found
        if habit.category != "sleep"
        and habit.quest_on(day, day + timedelta(days=1)) is not None
        and (habit.created_on < day or habit.done_on(day))
    ]
    return len(asked) >= FULL_DAY and all(habit.done_on(day) for habit in asked)


def rewards(found: list[Habit], day: date) -> dict[str, int]:
    """What one day has earned, the best paid quests first."""
    done = [habit for habit in found if habit.done_on(day) and habit.xp_on(day)]
    best = sorted(done, key=lambda habit: -habit.xp_on(day))[:MOST_QUESTS]
    prefix = f"{day.isoformat()}-"
    paid_for = {f"{prefix}{habit.id}": habit.xp_on(day) for habit in best}
    return paid_for | ({f"{prefix}all": FULL_DAY_XP} if full_day(found, day) else {})


def settle_days(connection: Connection, player) -> None:
    """Makes the XP of today and yesterday match what is ticked. A quest that is ticked off twice
    pays once, and one that is taken back gives its XP back. Older days never change."""
    one_at_a_time(connection, player.id)
    today = player.today()
    yesterday = today - timedelta(days=1)
    found = find_all(connection, player, yesterday, today, removed=True)
    want = rewards(found, yesterday) | rewards(found, today)
    have = earned(connection, player.id, yesterday, today)
    if want == have:
        return
    gone = [f"habitday-{key}" for key, amount in have.items() if want.get(key) != amount]
    connection.execute(
        "delete from bonus_xp where player_id = %s and reason = any(%s)", [player.id, gone]
    )
    for key, amount in want.items():
        awards.pay(connection, player.id, f"habitday-{key}", amount)


def settle(connection: Connection, player) -> None:
    """Pays for every habit that was kept for a week. Safe to repeat. Last week is looked at again,
    because its last evening can be filled in on Monday."""
    settle_days(connection, player)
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
