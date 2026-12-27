"""What a mentor notices about somebody's weeks, and the one smaller step to offer.

Code counts and code picks the step. The mentor only puts it into words, and nothing changes before
the player says yes. Nobody is offered less sleep, and rest days never count as missed.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Literal

from psycopg import Connection

from levelup import comeback, habits, missions
from levelup.live import Line

LOOK_BACK = 21
LAST_ASKED = 4
OFTEN_MISSED = 3
"""Out of the last four days on which a habit was planned."""
MISSED_WORKOUTS = 2
MOST_COUNTED = 6
"""More missed days than this are not counted out to anybody."""
QUIET_DAYS = 7
"""A pattern that was answered isn't brought up again for this long."""
SMALLEST_STEP = {"steps": 500, "minutes": 5, "glasses": 1, "times": 1}


@dataclass(frozen=True)
class Offer:
    key: str
    """The same pattern has the same key, so that it is answered once."""
    kind: Literal["mission", "habit"]
    line: Line
    """The offer in fixed words, for the screen and for when no model can be reached."""
    facts: str
    """The same for the writing model, in English and without a private name."""
    habit: habits.Habit | None = None
    plan: habits.Plan | None = field(default=None, compare=False)

    def said(self, language: str) -> str:
        values = dict(self.line.values)
        if "habit" in values:
            amount = {"target": values["target"]}
            values["target"] = Line(f"amount_{values['habit']}", amount).said(language)
            values["habit"] = Line(f"habit_{values['habit']}").said(language)
        return Line(self.line.key, values).said(language)


def notice(connection: Connection, player, mission: dict) -> Offer | None:
    """The pattern that matters most today, if it has not been answered."""
    today = player.today()
    if resting(connection, player, today):
        return None
    answered = {
        row["key"]
        for row in connection.execute(
            "select key from offers where player_id = %s and answered_on > %s",
            [player.id, today - timedelta(days=QUIET_DAYS)],
        )
    }
    found = [missed_workouts(connection, player, mission, today), *skipped(connection, player)]
    return next((offer for offer in found if offer and offer.key not in answered), None)


def resting(connection: Connection, player, today: date) -> bool:
    row = connection.execute(
        "select 1 from rest_days where player_id = %s and day = %s", [player.id, today]
    ).fetchone()
    return row is not None


def missed_workouts(connection: Connection, player, mission: dict, today: date) -> Offer | None:
    """Two or more planned days in a row without training. Longer breaks have their own way back:
    the comeback."""
    if (
        mission["completed"]
        or mission["minutes"] <= missions.SHORT_MINUTES
        or mission["twists"]
        or comeback.active(connection, player.id)
    ):
        return None
    missed = missed_in_a_row(connection, player, today)
    if missed < MISSED_WORKOUTS:
        return None
    counted = missed <= MOST_COUNTED
    values = {"days": missed, "minutes": missions.SHORT_MINUTES}
    told = f"their last {missed} planned training days" if counted else "training for a while"
    return Offer(
        f"mission-{today}",
        "mission",
        Line("offer_mission" if counted else "offer_back", values),
        f"They missed {told}. You offer to make today's mission "
        f"only {missions.SHORT_MINUTES} minutes long, as an easy way back in.",
    )


def missed_in_a_row(connection: Connection, player, today: date) -> int:
    kept = {
        row["day"]
        for row in connection.execute(
            "select for_date as day from training where player_id = %(id)s and earned_point "
            "union select day from rest_days where player_id = %(id)s",
            {"id": player.id},
        )
    }
    missed, day = 0, today - timedelta(days=1)
    while day >= player.joined() and day not in kept:
        missed += day.weekday() in player.training_days
        day -= timedelta(days=1)
    return missed


def skipped(connection: Connection, player) -> list[Offer]:
    """Habits that were missed on most of the last days they were planned for."""
    today = player.today()
    found = habits.find_all(connection, player, today - timedelta(days=LOOK_BACK), today)
    offers = []
    for habit in found:
        since = habit.schedules[-1].from_day  # A changed plan gets a fresh chance.
        days = [today - timedelta(days=n) for n in range(1, LOOK_BACK + 1)]
        asked = [
            habit.missed_on(day, today)
            for day in days
            if day >= since
            and (habit.missed_on(day, today) or (habit.planned_on(day) and habit.done_on(day)))
        ][:LAST_ASKED]
        plan = smaller(habit, today)
        if sum(asked) >= OFTEN_MISSED and plan:
            offers.append(offer_for(habit, plan, sum(asked), len(asked), today))
    return offers


def smaller(habit: habits.Habit, today: date) -> habits.Plan | None:
    """Half as much, or fewer days when it can't be less. None for sleep and workouts."""
    if habit.category in ("sleep", "exercise"):
        return None
    now, kind = habit.plan_on(today), habit.kind
    step = SMALLEST_STEP[kind.unit]
    target = max(kind.least, now.target // 2 // step * step)
    name = habit.name or ""
    if target < now.target:
        days = None if now.days is None else set(now.days)
        return habits.Plan(name=name, days=days, times=now.times, target=target)
    times = (now.times or len(now.days)) // 2
    return habits.Plan(name=name, times=times, target=now.target) if times else None


def offer_for(
    habit: habits.Habit, plan: habits.Plan, missed: int, asked: int, today: date
) -> Offer:
    now, label = habit.plan_on(today), called(habit)
    less = plan.target < now.target
    change = (
        f"from {now.target} to {plan.target} {habit.kind.unit} a day"
        if less
        else f"to {plan.times} days a week of their choice"
    )
    key = "offer_target" if less else "offer_days"
    values = {"habit": habit.category, "target": plan.target, "times": plan.times}
    return Offer(
        f"habit-{habit.id}-{now.from_day}",
        "habit",
        Line(key, values),
        f"They missed {label} on {missed} of the last {asked} planned days. You offer to change it "
        f"{change}, so that it can be kept.",
        habit,
        plan,
    )


def called(habit: habits.Habit) -> str:
    """What a model may hear. The screen promises that a name of their own stays private."""
    if habit.category == "custom":
        return "a habit of their own (you do not know its name)"
    return f"their {habit.category} habit"


def answer(connection: Connection, player, offer: Offer, yes: bool) -> None:
    """Keeps the answer. The change itself is made by whoever asked: see tools.py."""
    connection.execute(
        "insert into offers values (%s, %s, %s, %s) on conflict (player_id, key) "
        "do update set accepted = excluded.accepted, answered_on = excluded.answered_on",
        [player.id, offer.key, yes, player.today()],
    )
