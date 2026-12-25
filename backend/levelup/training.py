"""Fitness profiles, gym plans, the workout log and the records in it."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from levelup import awards, coach, gym, progression
from levelup.gym import BY_NAME, Needs
from levelup.missions import FEWEST_TRAINING_DAYS, Area, Weekday

NOT_A_LIFT = "That exercise isn’t on the list."
STRAINS = "That exercise strains a place you marked as sore. Pick another one."
RESTING = "You’re resting today. Your plan will wait for you."
FAT_LOSS_ADULTS = "Players under 18 can’t pick fat loss. Growing comes first. Pick another goal."
WRONG_AGE = "That age doesn’t match the age group of your character."
NO_SETS = "Log at least one set before you finish."
FASTEST_SET = 15
"""Seconds. Sets logged faster than this on average were typed in, not lifted."""
RECORD_XP = 20
MOST_RECORDS_PAID = 3
WEEKS = 8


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


Effort = Annotated[int, Field(ge=1, le=5)]


# The profile and the plan


def find_profile(connection: Connection, player) -> dict | None:
    row = connection.execute(
        "select * from fitness_profiles where player_id = %s", [player.id]
    ).fetchone()
    if row is None:
        return None
    del row["player_id"]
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
    }
    columns = ", ".join(fields)
    values = ", ".join(f"%({name})s" for name in fields)
    changes = ", ".join(f"{name} = excluded.{name}" for name in fields)
    connection.execute(
        f"insert into fitness_profiles ({columns}) values ({values}) "
        f"on conflict (player_id) do update set {changes}",
        fields,
    )


def needs_of(player, profile: dict) -> Needs:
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


def prepare(day: dict, needs: Needs, past: list[dict], today: date) -> list[dict]:
    """One day of the plan with weights, sized by what the player did last time."""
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
        # Sore places change. An exercise that strains one now is traded for a safe one.
        if needs.limits.intersection(lift.loads):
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
        ready.append(gym.suggest(exercise, history, days_away=away, tired=lift.muscle in yesterday))
    return ready


def described(exercise: dict, how: dict[str, str]) -> dict:
    lift = BY_NAME[exercise["name"]]
    return {
        **exercise,
        "how": how[lift.name],
        "line": coach.key(lift.name),
        "muscle": lift.muscle,
        "kit": lift.kit,
        "held": lift.held,
        "step": lift.step,
    }


def overview(connection: Connection, player) -> dict:
    """Everything the gym screens show."""
    profile = find_profile(connection, player)
    if profile is None:
        return {"profile": None}
    needs = needs_of(player, profile)
    plan = find_plan(connection, player)
    past = sessions(connection, player)
    today = player.today()
    how = coach.instructions(player.language)
    at = next_day(plan["days"], past)
    days = [
        {
            "key": day["key"],
            "name": day["name"],
            "exercises": [described(e, how) for e in prepare(day, needs, past, today)],
        }
        for day in plan["days"]
    ]
    for day in days:
        day["minutes"] = gym.minutes(day["exercises"]) if day["exercises"] else 0
    return {
        "profile": profile,
        "days": days,
        "plan": plan["days"],
        "edited": plan["edited"],
        "next": at,
        "open": open_workout(connection, player, how),
        "done_today": next((s["name"] for s in past if s["for_date"] == today), None),
        "resting": resting(connection, player),
        "log": log(past, today),
    }


def swaps(connection: Connection, player, name: str) -> list[dict]:
    """What the player can do instead of an exercise, or everything that suits them."""
    needs = needs_of(player, find_profile(connection, player))
    lift = BY_NAME.get(name)
    found = gym.options(lift, needs) if lift else gym.ranked(gym.LIFTS, needs)
    how = coach.instructions(player.language)
    return [described(gym.dose(other, needs), how) for other in found]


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
    exercises = prepare(day, needs_of(player, profile), sessions(connection, player), today)
    if not exercises:
        return "Nothing in this day is safe for your sore places. Try another day."
    connection.execute(
        "insert into workouts (player_id, for_date, day_key, name, exercises, started_at) "
        "values (%s, %s, %s, %s, %s, %s) on conflict do nothing",
        [player.id, today, day["key"], day["name"], Jsonb(exercises), moment],
    )
    return None


def swap(connection: Connection, player, workout_id: UUID, old: str, new: str) -> bool:
    """Trades one exercise in the workout under way. Sets already logged stay."""
    row = find_open(connection, player, workout_id)
    if row is None or new not in BY_NAME or new in {e["name"] for e in row["exercises"]}:
        return False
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
    return True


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


def facts(connection: Connection, player) -> list[str]:
    """What a mentor may say about the gym, in words."""
    plan = find_plan(connection, player)
    if plan is None:
        return []
    past, today = sessions(connection, player), player.today()
    coming = plan["days"][next_day(plan["days"], past)]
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
