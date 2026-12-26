"""Fitness profiles, gym plans, the workout log and the records in it."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from levelup import awards, coach, comeback, gym, progression, recovery
from levelup.gym import BY_NAME, Needs
from levelup.missions import FEWEST_TRAINING_DAYS, Area, Weekday

NOT_A_LIFT = "That exercise isn’t on the list."
STRAINS = "That exercise strains a place you marked as sore. Pick another one."
RESTING = "You’re resting today. Your plan will wait for you."
FAT_LOSS_ADULTS = "Players under 18 can’t pick fat loss. Growing comes first. Pick another goal."
WRONG_AGE = "That age doesn’t match the age group of your character."
NO_SETS = "Log at least one set before you finish."
BUSY_LASTS = timedelta(minutes=20)
"""Nobody uses a machine for longer, and nobody remembers to say that it is free again."""
FASTEST_SET = 15
"""Seconds. Sets logged faster than this on average were typed in, not lifted."""
RECORD_XP = 20
MOST_RECORDS_PAID = 3
WEEKS = 8
FRESH = recovery.Today()
"""Nothing is known about today, so the plan stays as it is."""


class Profile(BaseModel):
    """The answers of the fitness interview."""

    model_config = ConfigDict(extra="forbid")

    age: int = Field(ge=13, le=100)
    weight_kg: float | None = Field(default=None, ge=25, le=300)
    focus: gym.Focus
    lifted: gym.Lifted
    place: gym.Place
    equipment: set[gym.Kit] = set()
    targets: set[gym.Muscle] = set()
    split: gym.SplitName | Literal["auto"] = "auto"
    minutes: Literal[30, 45, 60, 75] = 45
    training_days: set[Weekday] = Field(min_length=FEWEST_TRAINING_DAYS)
    limits: set[Area] = set()

    @model_validator(mode="after")
    def growing_first(self) -> "Profile":
        if self.age < gym.ADULT and self.focus == "fat_loss":
            raise ValueError(FAT_LOSS_ADULTS)
        return self


class PlannedExercise(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    sets: int = Field(ge=1, le=8)
    low: int = Field(ge=1, le=300)
    high: int = Field(ge=1, le=300)
    rest: int = Field(ge=15, le=300)

    @field_validator("name")
    @classmethod
    def on_the_list(cls, name: str) -> str:
        if name not in BY_NAME:
            raise ValueError(NOT_A_LIFT)
        return name

    @model_validator(mode="after")
    def in_order(self) -> "PlannedExercise":
        self.low, self.high = min(self.low, self.high), max(self.low, self.high)
        return self


class PlannedDay(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    key: str = Field(pattern=r"^[a-z0-9-]{1,20}$")
    name: str = Field(min_length=1, max_length=24)
    exercises: list[PlannedExercise] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def each_once(self) -> "PlannedDay":
        if len({exercise.name for exercise in self.exercises}) < len(self.exercises):
            raise ValueError("Each exercise can be in a day only once.")
        return self


class NewPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    days: list[PlannedDay] = Field(min_length=1, max_length=7)

    @model_validator(mode="after")
    def different_days(self) -> "NewPlan":
        if len({day.key for day in self.days}) < len(self.days):
            raise ValueError("Give each day its own name.")
        return self


class LoggedSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reps: int = Field(ge=1, le=600)
    weight: float = Field(default=0, ge=0, le=500)


@dataclass(frozen=True)
class Verdict:
    """What the mentor has to say about the gym right now. Code picks the mood, never the model."""

    mood: Literal[
        "won",
        "short",
        "tough",
        "skipped",
        "ready",
        "day_off",
        "inside",
        "fled",
        "stayed",
        "boss_untouched",
        "boss_hurt",
        "boss_beaten",
    ]
    facts: str


Effort = Annotated[int, Field(ge=1, le=5)]


# The profile and the plan


def find_profile(connection: Connection, player) -> dict | None:
    row = connection.execute(
        "select * from fitness_profiles where player_id = %s", [player.id]
    ).fetchone()
    if row is None:
        return None
    del row["player_id"], row["made_on"]
    row["weight_kg"] = row["weight_kg"] and float(row["weight_kg"])
    return row


def save_profile(connection: Connection, player, new: Profile) -> None:
    """Keeps the answers and builds a new plan from them."""
    if (new.age < gym.ADULT) != (player.age_band == "teen"):
        raise ValueError(WRONG_AGE)
    fields = new.model_dump(exclude={"training_days", "limits"}) | {
        "equipment": sorted(new.equipment),
        "targets": sorted(new.targets),
        "player_id": player.id,
        "made_on": player.today(),
    }
    columns = ", ".join(fields)
    values = ", ".join(f"%({name})s" for name in fields)
    old = find_profile(connection, player)
    if old and (old["place"], set(old["equipment"])) != (new.place, new.equipment):
        # Another place, so what was ticked there says nothing any more.
        fields |= {"stations": None, "busy": Jsonb({})}
        columns = ", ".join(fields)
        values = ", ".join(f"%({name})s" for name in fields)
    kept = {"player_id", "made_on"}
    changes = ", ".join(f"{name} = excluded.{name}" for name in fields if name not in kept)
    connection.execute(
        f"insert into fitness_profiles ({columns}) values ({values}) "
        f"on conflict (player_id) do update set {changes}",
        fields,
    )


def needs_of(player, profile: dict, now: datetime | None = None) -> Needs:
    """With `now`, equipment that somebody else is using counts as missing."""
    return Needs(
        age=profile["age"],
        focus=profile["focus"],
        lifted=profile["lifted"],
        place=profile["place"],
        equipment=frozenset(profile["equipment"]),
        targets=frozenset(profile["targets"]),
        split=profile["split"],
        minutes=profile["minutes"],
        days_a_week=len(player.training_days),
        limits=frozenset(player.limits),
        stations=None if profile["stations"] is None else frozenset(profile["stations"]),
        busy=frozenset(busy_now(profile, now)) if now else frozenset(),
    )


def busy_now(profile: dict, now: datetime) -> dict[str, str]:
    """What is taken, and until when it counts as taken."""
    until = {name: datetime.fromisoformat(at) + BUSY_LASTS for name, at in profile["busy"].items()}
    return {name: end.isoformat() for name, end in until.items() if end > now}


def save_stations(connection: Connection, player, stations: set[gym.Station]) -> None:
    """Keeps what the player's gym has. A plan they never changed by hand is built again."""
    connection.execute(
        "update fitness_profiles set stations = %s where player_id = %s",
        [sorted(stations), player.id],
    )
    if not find_plan(connection, player)["edited"]:
        rebuild_plan(connection, player)


def mark_busy(
    connection: Connection, player, station: gym.Station, busy: bool, now: datetime
) -> None:
    change = "busy || %s" if busy else "busy - %s::text"
    value = Jsonb({station: now.isoformat()}) if busy else station
    connection.execute(
        f"update fitness_profiles set busy = {change} where player_id = %s", [value, player.id]
    )


def rebuild_plan(connection: Connection, player) -> None:
    keep_plan(connection, player, gym.build(needs_of(player, find_profile(connection, player))))


def change_plan(connection: Connection, player, new: NewPlan) -> None:
    for day in new.days:
        for exercise in day.exercises:
            if player.limits.intersection(BY_NAME[exercise.name].loads):
                raise ValueError(STRAINS)
    keep_plan(connection, player, new.model_dump()["days"], edited=True)


def keep_plan(connection: Connection, player, days: list[dict], edited: bool = False) -> None:
    connection.execute(
        "insert into workout_plans values (%s, %s, %s) on conflict (player_id) "
        "do update set days = excluded.days, edited = excluded.edited",
        [player.id, Jsonb(days), edited],
    )


def find_plan(connection: Connection, player) -> dict | None:
    return connection.execute(
        "select days, edited from workout_plans where player_id = %s", [player.id]
    ).fetchone()


# Working out the next session


def sessions(connection: Connection, player) -> list[dict]:
    """Every finished workout with its sets, newest first."""
    rows = connection.execute(
        """
        select id, for_date, day_key, name, active_seconds, effort, xp, records, exercises,
          coalesce((select jsonb_agg(jsonb_build_array(exercise, number, reps, weight_kg)
            order by number) from workout_sets where workout_id = workouts.id), '[]') as sets
        from workouts where player_id = %s and finished_at is not null
        order by finished_at desc
        """,
        [player.id],
    ).fetchall()
    for row in rows:
        done = defaultdict(list)
        for exercise, _, reps, weight in row["sets"]:
            done[exercise].append((reps, float(weight)))
        row["sets"] = done
    return rows


def next_day(days: list[dict], past: list[dict]) -> int:
    """The day after the last one trained, so a missed day is never lost."""
    keys = [day["key"] for day in days]
    last = next((keys.index(s["day_key"]) for s in past if s["day_key"] in keys), None)
    return 0 if last is None else (last + 1) % len(days)


def prepare(
    day: dict,
    needs: Needs,
    past: list[dict],
    today: date,
    state: recovery.Today = FRESH,
    returning: bool = False,
) -> list[dict]:
    """One day of the plan with weights, sized by what the player did last time, by how recovered
    they are today and by whether they are only just back."""
    yesterday = {
        BY_NAME[name].muscle
        for session in past
        if session["for_date"] == today - timedelta(days=1)
        for name in session["sets"]
    }
    away = (today - past[0]["for_date"]).days if past else 0
    ready: list[dict] = []
    for planned in day["exercises"]:
        lift = BY_NAME[planned["name"]]
        exercise = planned
        # Sore places and gyms change. What strains one or needs equipment that isn't there is
        # traded for something that fits.
        if needs.limits.intersection(lift.loads) or not needs.there.issuperset(lift.stations):
            taken = {e["name"] for e in [*day["exercises"], *ready]}
            safe = [other for other in gym.options(lift, needs) if other.name not in taken]
            if not safe:
                continue
            lift = safe[0]
            exercise = gym.dose(lift, needs)
        history = [
            {"sets": session["sets"][lift.name], "effort": session["effort"]}
            for session in past
            if lift.name in session["sets"]
        ]
        size = gym.suggest(exercise, history, days_away=away, tired=lift.muscle in yesterday)
        very_sore = state.sore.get(lift.muscle, 0) == 2
        if state.advice == "rest" or very_sore:
            size = gym.ease(size, exercise["sets"], "sore" if very_sore else "easy", lighter=True)
        elif state.advice == "easy" or state.sore.get(lift.muscle):
            size = gym.ease(size, exercise["sets"], "easy" if state.advice == "easy" else "sore")
        elif returning:
            size = gym.ease(size, exercise["sets"], "back")
        ready.append(size)
    return ready


def coming_day(days: list[dict], past: list[dict], state: recovery.Today = FRESH) -> int:
    """The next day of the plan. If that trains something very sore and another day doesn't, the
    other day comes first today."""
    first = next_day(days, past)
    for n in range(len(days)):
        at = (first + n) % len(days)
        trained = {BY_NAME[exercise["name"]].muscle for exercise in days[at]["exercises"]}
        if not any(state.sore.get(muscle) == 2 for muscle in trained):
            return at
    return first


def described(exercise: dict, how: dict[str, str]) -> dict:
    lift = BY_NAME[exercise["name"]]
    return {
        **exercise,
        "how": how[lift.name],
        "line": coach.key(lift.name),
        "muscle": lift.muscle,
        "kit": lift.kit,
        "stations": lift.stations,
        "held": lift.held,
        "step": lift.step,
    }


def overview(connection: Connection, player, now: datetime) -> dict:
    """Everything the gym screens show."""
    profile = find_profile(connection, player)
    if profile is None:
        return {"profile": None}
    needs = needs_of(player, profile)
    plan = find_plan(connection, player)
    past = sessions(connection, player)
    today = player.today()
    how = coach.instructions(player.language)
    state = recovery.today(connection, player)
    returning = comeback.under_way(connection, player.id)
    at = coming_day(plan["days"], past, state)
    days = [
        {
            "key": day["key"],
            "name": day["name"],
            "exercises": [
                described(e, how) for e in prepare(day, needs, past, today, state, returning)
            ],
        }
        for day in plan["days"]
    ]
    for day in days:
        day["minutes"] = gym.minutes(day["exercises"]) if day["exercises"] else 0
    ticked = profile.pop("stations")
    busy = busy_now(profile, now)
    del profile["busy"]
    return {
        "profile": profile,
        "stations": {
            "there": [name for name in gym.STATIONS if name in needs.there],
            "busy": busy,
            "ticked": ticked is not None,
        },
        "days": days,
        "plan": plan["days"],
        "edited": plan["edited"],
        "next": at,
        "open": open_workout(connection, player, how),
        "done_today": next((s["name"] for s in past if s["for_date"] == today), None),
        "resting": resting(connection, player),
        "recovery": {"advice": state.advice, "sore": state.sore},
        "log": log(past, today),
    }


def brief(connection: Connection, player) -> dict | None:
    """The gym on the home screen. None before the interview."""
    plan = find_plan(connection, player)
    if plan is None:
        return None
    past = sessions(connection, player)
    day = plan["days"][coming_day(plan["days"], past, recovery.today(connection, player))]
    today = player.today()
    under_way = connection.execute(
        "select name from workouts where player_id = %s and for_date = %s and finished_at is null",
        [player.id, today],
    ).fetchone()
    return {
        "name": day["name"],
        "minutes": gym.minutes(day["exercises"]),
        "exercises": len(day["exercises"]),
        "under_way": under_way["name"] if under_way else None,
        "done_today": next((s["name"] for s in past if s["for_date"] == today), None),
    }


def swaps(connection: Connection, player, name: str, now: datetime | None = None) -> list[dict]:
    """What the player can do instead of an exercise, or everything that suits them. With `now`
    only fair swaps on equipment that is free at this moment."""
    needs = needs_of(player, find_profile(connection, player), now)
    lift = BY_NAME.get(name)
    if lift:
        found = gym.options(lift, needs, fair=now is not None)
    else:
        found = gym.ranked(gym.LIFTS, needs)
    how = coach.instructions(player.language)
    return [
        described(gym.dose(other, needs), how) | {"match": lift and gym.match(lift, other)}
        for other in found
    ]


def resting(connection: Connection, player) -> bool:
    return (
        connection.execute(
            "select 1 from rest_days where player_id = %s and day = %s", [player.id, player.today()]
        ).fetchone()
        is not None
    )


# Doing a workout


def open_workout(connection: Connection, player, how: dict[str, str]) -> dict | None:
    row = connection.execute(
        "select id, for_date, day_key, name, exercises, started_at from workouts "
        "where player_id = %s and finished_at is null",
        [player.id],
    ).fetchone()
    if row is None:
        return None
    done = connection.execute(
        "select exercise, number, reps, weight_kg from workout_sets where workout_id = %s "
        "order by number",
        [row["id"]],
    ).fetchall()
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "started_at": row["started_at"].isoformat(),
        "exercises": [described(e, how) for e in row["exercises"]],
        "sets": [{**s, "weight_kg": float(s["weight_kg"])} for s in done],
    }


def start(connection: Connection, player, day_key: str, moment: datetime) -> str | None:
    """Begins a day of the plan. Returns a reason when that isn't possible."""
    if resting(connection, player):
        return RESTING
    today = player.today()
    # One left open on an earlier day is closed with what was really logged in it.
    old = connection.execute(
        "select id, for_date from workouts where player_id = %s and finished_at is null",
        [player.id],
    ).fetchone()
    if old and old["for_date"] == today:
        return None
    if old:
        close(connection, player, old["id"])
    plan = find_plan(connection, player)
    day = plan and next((d for d in plan["days"] if d["key"] == day_key), None)
    if day is None:
        return "That day isn’t in your plan."
    profile = find_profile(connection, player)
    exercises = prepare(
        day,
        needs_of(player, profile),
        sessions(connection, player),
        today,
        recovery.today(connection, player),
        comeback.under_way(connection, player.id),
    )
    if not exercises:
        return "Nothing in this day is safe for your sore places. Try another day."
    connection.execute(
        "insert into workouts (player_id, for_date, day_key, name, exercises, started_at) "
        "values (%s, %s, %s, %s, %s, %s) on conflict do nothing",
        [player.id, today, day["key"], day["name"], Jsonb(exercises), moment],
    )
    return None


def swap(connection: Connection, player, workout_id: UUID, old: str, new: str) -> dict | None:
    """Trades one exercise in the workout under way and returns the new one. Sets already logged
    stay. None if the workout isn't open or has that exercise already."""
    row = find_open(connection, player, workout_id)
    if row is None or new not in BY_NAME or new in {e["name"] for e in row["exercises"]}:
        return None
    if player.limits.intersection(BY_NAME[new].loads):
        raise ValueError(STRAINS)
    needs = needs_of(player, find_profile(connection, player))
    history = [
        {"sets": s["sets"][new], "effort": s["effort"]}
        for s in sessions(connection, player)
        if new in s["sets"]
    ]
    ready = gym.suggest(gym.dose(BY_NAME[new], needs), history, days_away=0, tired=False)
    exercises = [ready if e["name"] == old else e for e in row["exercises"]]
    connection.execute(
        "update workouts set exercises = %s where id = %s", [Jsonb(exercises), workout_id]
    )
    return ready


def find_open(connection: Connection, player, workout_id: UUID) -> dict | None:
    return connection.execute(
        "select * from workouts where id = %s and player_id = %s and finished_at is null "
        "for update",
        [workout_id, player.id],
    ).fetchone()


def log_set(
    connection: Connection,
    player,
    workout_id: UUID,
    exercise: str,
    number: int,
    done: LoggedSet,
    moment: datetime,
) -> bool:
    row = find_open(connection, player, workout_id)
    if row is None or exercise not in {e["name"] for e in row["exercises"]}:
        return False
    # Correcting a set keeps the time it was first logged.
    connection.execute(
        "insert into workout_sets values (%s, %s, %s, %s, %s, %s) "
        "on conflict (workout_id, exercise, number) "
        "do update set reps = excluded.reps, weight_kg = excluded.weight_kg",
        [workout_id, exercise, number, done.reps, done.weight, moment],
    )
    return True


def drop_set(connection: Connection, player, workout_id: UUID, exercise: str, number: int) -> None:
    if find_open(connection, player, workout_id):
        connection.execute(
            "delete from workout_sets where workout_id = %s and exercise = %s and number = %s",
            [workout_id, exercise, number],
        )


def abandon(connection: Connection, player, workout_id: UUID) -> None:
    connection.execute(
        "delete from workouts where id = %s and player_id = %s and finished_at is null",
        [workout_id, player.id],
    )


def finish(
    connection: Connection, player, workout_id: UUID, effort: int, moment: datetime
) -> dict | None:
    """Closes a workout and pays it once. None if it isn't open or has no sets."""
    row = find_open(connection, player, workout_id)
    if row is None:
        return None
    sets = connection.execute(
        "select exercise, reps, weight_kg, logged_at from workout_sets where workout_id = %s",
        [workout_id],
    ).fetchall()
    if not sets:
        return None
    planned = {e["name"]: e["sets"] for e in row["exercises"]}
    done: dict[str, int] = defaultdict(int)
    for item in sets:
        done[item["exercise"]] += 1
    # Extra sets of one exercise can't stand in for the ones left out.
    counted = sum(min(n, planned.get(name, 0)) for name, n in done.items())
    share = counted / sum(planned.values())
    elapsed = int((moment - row["started_at"]).total_seconds())
    expected = gym.minutes(row["exercises"]) * 60
    honest = elapsed >= FASTEST_SET * len(sets)
    paid_today = connection.execute(
        "select 1 from workouts where player_id = %s and for_date = %s and xp > 0",
        [player.id, row["for_date"]],
    ).fetchone()
    records = new_records(connection, player, sets) if honest else []
    active = min(elapsed, round(expected * 1.5))
    xp = 0
    if honest and not paid_today:
        xp = progression.mission_xp(round(expected * share), expected)
    connection.execute(
        "update workouts set finished_at = %s, active_seconds = %s, effort = %s, xp = %s, "
        "earned_point = %s, records = %s where id = %s",
        [moment, active, effort, xp, honest and share >= 0.5, records, workout_id],
    )
    if xp:
        awards.pay(connection, player.id, f"workout-{row['for_date']}", xp)
        for name in records[:MOST_RECORDS_PAID]:
            awards.pay(connection, player.id, f"record-{row['for_date']}-{name}", RECORD_XP)
    paid = xp + RECORD_XP * len(records[:MOST_RECORDS_PAID]) if xp else 0
    return {
        "name": row["name"],
        "minutes": round(active / 60),
        "sets": len(sets),
        "planned_sets": sum(planned.values()),
        "volume": round(sum(s["reps"] * float(s["weight_kg"]) for s in sets)),
        "records": records,
        "xp": paid,
        "too_fast": not honest,
        "already_paid": bool(paid_today),
    }


def close(connection: Connection, player, workout_id: UUID) -> None:
    """A workout nobody ended. It ends at its last set, or goes if there is none."""
    last = connection.execute(
        "select max(logged_at) as at from workout_sets where workout_id = %s", [workout_id]
    ).fetchone()["at"]
    if last is None:
        abandon(connection, player, workout_id)
    else:
        finish(connection, player, workout_id, 3, last)


def new_records(connection: Connection, player, sets: list[dict]) -> list[str]:
    """Exercises where this workout beat every earlier one. The first time sets no record."""
    before: dict[str, float] = {}
    for session in sessions(connection, player):
        for name, done in session["sets"].items():
            best = max(gym.strength(reps, weight) for reps, weight in done)
            before[name] = max(before.get(name, 0), best)
    now: dict[str, float] = {}
    for item in sets:
        score = gym.strength(item["reps"], float(item["weight_kg"]))
        now[item["exercise"]] = max(now.get(item["exercise"], 0), score)
    return sorted(name for name, best in now.items() if name in before and best > before[name])


# Looking back


def log(past: list[dict], today: date) -> dict:
    """History, records, strength over time and muscles, all counted from logged sets."""
    monday = today - timedelta(days=today.weekday())
    lifts: dict[str, list[dict]] = defaultdict(list)
    weeks = [
        {"start": (monday - timedelta(weeks=back)).isoformat(), "volume": 0, "sets": 0, "days": 0}
        for back in reversed(range(WEEKS))
    ]
    muscles = dict.fromkeys(gym.MUSCLES, 0)
    last_trained: dict[str, str] = {}
    for session in reversed(past):
        day = session["for_date"]
        behind = (monday - (day - timedelta(days=day.weekday()))).days // 7
        week = weeks[-1 - behind] if behind < WEEKS else None
        if week:
            week["days"] += 1
        for name, done in session["sets"].items():
            best = max(done, key=lambda one: (gym.strength(*one), one[0]))
            lifts[name].append(
                {
                    "date": day.isoformat(),
                    "reps": best[0],
                    "weight": best[1],
                    "strength": gym.strength(*best),
                }
            )
            muscle = BY_NAME[name].muscle
            last_trained[muscle] = day.isoformat()
            if week:
                week["sets"] += len(done)
                week["volume"] += round(sum(reps * weight for reps, weight in done))
            if behind == 0:
                muscles[muscle] += len(done)
    records = [
        max(points, key=lambda point: (point["strength"], point["date"])) | {"name": name}
        for name, points in lifts.items()
    ]
    return {
        "workouts": [
            {
                "id": str(session["id"]),
                "date": session["for_date"].isoformat(),
                "name": session["name"],
                "minutes": round((session["active_seconds"] or 0) / 60),
                "effort": session["effort"],
                "xp": session["xp"],
                "records": session["records"],
                "volume": round(sum(r * w for done in session["sets"].values() for r, w in done)),
                "sets": [{"name": name, "done": done} for name, done in session["sets"].items()],
            }
            for session in past[:20]
        ],
        "total": len(past),
        "weeks": weeks,
        "muscles": [
            {"muscle": muscle, "sets": sets, "last": last_trained.get(muscle)}
            for muscle, sets in muscles.items()
        ],
        "records": sorted(records, key=lambda record: record["date"], reverse=True),
        "lifts": [
            {"name": name, "held": BY_NAME[name].held, "points": points[-20:]}
            for name, points in sorted(lifts.items(), key=lambda item: -len(item[1]))
        ],
    }


def missed_days(connection: Connection, player, past: list[dict]) -> int:
    """Planned training days since the last gym workout with no training and no rest."""
    today = player.today()
    if past:
        since = past[0]["for_date"]
    else:
        since = connection.execute(
            "select made_on from fitness_profiles where player_id = %s", [player.id]
        ).fetchone()["made_on"] - timedelta(days=1)
    excused = {
        row["day"]
        for row in connection.execute(
            "select for_date as day from training where player_id = %(id)s "
            "union select day from rest_days where player_id = %(id)s",
            {"id": player.id},
        )
    }
    days = [since + timedelta(days=n) for n in range(1, (today - since).days)]
    return sum(day.weekday() in player.training_days and day not in excused for day in days)


def verdict(connection: Connection, player) -> Verdict | None:
    """None when there is no plan yet, or the player is resting and must not be roasted."""
    plan = find_plan(connection, player)
    if plan is None or resting(connection, player):
        return None
    past, today = sessions(connection, player), player.today()
    if past and past[0]["for_date"] == today:
        return on_todays(past[0], player)
    state = recovery.today(connection, player)
    if state.advice == "rest":
        # A body that has not recovered is a reason, not an excuse.
        return Verdict(*recovery.opinion(state))
    coming = plan["days"][coming_day(plan["days"], past, state)]
    lines = [f"Their next gym workout is {coming['name']}. They have not done it."]
    missed = missed_days(connection, player, past)
    if today.weekday() not in player.training_days:
        return Verdict("day_off", " ".join([*lines, "Today is a planned day off."]))
    if not past:
        lines.append("They have never done one gym workout from this plan.")
    if not missed and past:
        lines.append("They have skipped nothing so far.")
    else:
        if past:
            lines.append(
                f"Their last gym workout was {(today - past[0]['for_date']).days} days ago."
            )
        lines.append(f"They skipped {missed} planned training day{'s' if missed > 1 else ''}.")
    return Verdict("skipped" if missed else "ready", " ".join(lines))


def on_todays(session: dict, player) -> Verdict:
    planned = sum(exercise["sets"] for exercise in session["exercises"])
    done = sum(len(sets) for sets in session["sets"].values())
    lines = [f"Today they did the gym workout {session['name']}: {done} of {planned} planned sets."]
    if session["records"]:
        lines.append(f"New personal records: {', '.join(session['records'])}.")
    if done >= planned:
        return Verdict("won", " ".join(lines))
    # Too hard is not an excuse. Somebody who stopped there did the right thing.
    if session["effort"] == 5:
        return Verdict("tough", " ".join([*lines, "It was too hard today, so they stopped."]))
    return Verdict("short", " ".join([*lines, f"They left {planned - done} sets undone."]))


def facts(connection: Connection, player) -> list[str]:
    """What a mentor may say about the gym, in words."""
    plan = find_plan(connection, player)
    if plan is None:
        return []
    past, today = sessions(connection, player), player.today()
    coming = plan["days"][coming_day(plan["days"], past, recovery.today(connection, player))]
    if any(session["for_date"] == today for session in past):
        lines = [f"Today they finished the gym workout {past[0]['name']}."]
    else:
        names = ", ".join(exercise["name"] for exercise in coming["exercises"])
        lines = [f"Their next gym workout is {coming['name']}: {names}. They have not done it yet."]
    if past:
        away = (today - past[0]["for_date"]).days
        if away > 1:
            lines.append(f"Their last gym workout was {away} days ago.")
        week = [s for s in past if s["for_date"] >= today - timedelta(days=today.weekday())]
        lines.append(f"Gym workouts this week: {len(week)}. In all: {len(past)}.")
        half = past[0]
        planned = sum(exercise["sets"] for exercise in half["exercises"])
        done = sum(len(sets) for sets in half["sets"].values())
        if done < planned:
            lines.append(f"In the last one they did {done} of {planned} sets.")
        best = max(
            (
                (gym.strength(reps, weight), name, reps, weight)
                for session in past
                for name, sets in session["sets"].items()
                for reps, weight in sets
                if weight
            ),
            default=None,
        )
        if best:
            lines.append(f"Their best lift is {best[1]}, {best[3]:g} kilos for {best[2]} reps.")
    else:
        lines.append("They have a gym plan but have never logged a gym workout.")
    return lines
