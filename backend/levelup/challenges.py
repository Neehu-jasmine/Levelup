"""Weekly and monthly challenges. Targets follow the days a player chose, and rest lowers them.

Nothing is lost when one runs out: a new one simply starts.
"""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from psycopg import Connection

MOST_DAYS_A_WEEK = 5
XP_PER_DAY = 20
WEEKLY_EXTRA_XP = 50
MONTHLY_EXTRA_XP = 150
EXTRAS = ("minutes", "mix", "dare")
"""The second weekly challenge takes turns between these."""


@dataclass(frozen=True)
class Challenge:
    key: str
    """Names one challenge in one week or month, so it can pay only once."""
    kind: str
    """Which title in the universe pack it uses."""
    period: str
    objective: str
    done: int
    target: int
    xp: int
    ends: date

    @property
    def complete(self) -> bool:
        return self.done >= self.target

    def as_json(self) -> dict:
        return {
            "key": self.key,
            "kind": self.kind,
            "period": self.period,
            "objective": self.objective,
            "done": min(self.done, self.target),
            "target": self.target,
            "xp": self.xp,
            "ends": self.ends.isoformat(),
            "complete": self.complete,
        }


def current(connection: Connection, player, joined: date, today: date) -> list[Challenge]:
    monday = today - timedelta(days=today.weekday())
    week = (monday, monday + timedelta(days=6))
    month = (today.replace(day=1), today.replace(day=monthrange(today.year, today.month)[1]))
    year, number, _ = today.isocalendar()
    weekly, monthly = f"week-{year}-{number:02}", f"month-{today:%Y-%m}"

    trained = connection.execute(
        "select for_date, category, active_seconds, exists (select 1 from talks "
        "where talks.player_id = training.player_id and day = for_date and intent = 'accept') "
        "as dared from training where player_id = %s and earned_point and for_date >= %s",
        [player.id, min(monday, month[0])],
    ).fetchall()
    rested = {
        row["day"]
        for row in connection.execute("select day from rest_days where player_id = %s", [player.id])
    }

    def days_to_train(first: date, last: date) -> list[date]:
        first = max(first, joined)
        days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
        return [day for day in days if player.trains_on(day) and day not in rested]

    def fair_days(first: date, last: date) -> float:
        """At most five a week, by the plan of each day."""
        return sum(min(1, 5 / len(player.days_on(day))) for day in days_to_train(first, last))

    def during(period: tuple[date, date]) -> list[dict]:
        return [row for row in trained if period[0] <= row["for_date"] <= period[1]]

    this_week, this_month = during(week), during(month)
    week_days = max(1, min(MOST_DAYS_A_WEEK, len(days_to_train(*week))))
    # Three in four of the planned days, so a busy week does not end the month.
    month_days = max(1, round(fair_days(*month) * 0.75))

    extra = EXTRAS[number % len(EXTRAS)]
    minutes = max(5, round(week_days * player.session_minutes * 0.8 / 5) * 5)
    extras = {
        "minutes": (f"Train for {minutes} minutes in all", total_minutes(this_week), minutes),
        "mix": (
            "Finish two different kinds of mission",
            len({r["category"] for r in this_week}),
            2,
        ),
        "dare": (
            "Tell your mentor “watch me”, then finish that day’s mission",
            len({row["for_date"] for row in this_week if row["dared"]}),
            1,
        ),
    }
    text, done, target = extras[extra]
    month_minutes = max(10, round(month_days * player.session_minutes * 0.8 / 10) * 10)
    return [
        Challenge(
            f"{weekly}-days", "week_days", "week", f"Train on {plural(week_days, 'day')} this week",
            days_in(this_week), week_days, week_days * XP_PER_DAY, week[1],
        ),
        Challenge(
            f"{weekly}-{extra}", f"week_{extra}", "week", text, done, target, WEEKLY_EXTRA_XP,
            week[1],
        ),
        Challenge(
            f"{monthly}-days", "month_days", "month",
            f"Train on {plural(month_days, 'day')} this month",
            days_in(this_month), month_days, month_days * XP_PER_DAY, month[1],
        ),
        Challenge(
            f"{monthly}-minutes", "month_minutes", "month",
            f"Train for {month_minutes} minutes in all this month",
            total_minutes(this_month), month_minutes, MONTHLY_EXTRA_XP, month[1],
        ),
    ]  # fmt: skip


def days_in(rows: list[dict]) -> int:
    return len({row["for_date"] for row in rows})


def total_minutes(rows: list[dict]) -> int:
    return sum(row["active_seconds"] for row in rows) // 60


def plural(number: int, word: str) -> str:
    return f"{number} {word}" if number == 1 else f"{number} {word}s"
