"""A New Year promise: how it is heard or read, checked, kept, and measured against real days."""

import json
import re
from datetime import date, timedelta

from psycopg import Connection
from pydantic import BaseModel, Field, ValidationError, field_validator

from levelup.memory import Promise
from levelup.missions import FEWEST_TRAINING_DAYS, Weekday
from levelup.prompts import EXCUSE_KINDS, spoken_day
from levelup.safety import Mode, Reading
from levelup.student import one_plain_line

LONGEST = 160
FURTHEST = timedelta(days=370)
UNSAFE_THRESHOLD = 0.7
PRIVATE_THRESHOLD = 0.4
HARD_TIME_THRESHOLD = 0.5
REPORT_DAYS = 7

HEALTH = (
    "That sounds like it’s about your health or a hard time, so it won’t be saved or used against "
    "you. If something hurts, see a doctor first. You can still promise how many days you’ll train."
)
UNSAFE = (
    "Your mentor won’t hold you to that one, because it could hurt you. Try a promise about how "
    "often you’ll train."
)

# Asked beside the usual questions before a promise is saved.
QUESTIONS = {
    "about_body": {
        "instructions": "Does this resolution mention the speaker's weight, body shape or looks?",
        "criteria": {
            "true": "Losing or gaining weight, kilos, belly, fat, abs, or looking good or slim.",
            "false": "Exercise, the gym, running, sport or strength, with no word about weight or "
            "looks.",
        },
    },
    "hard_time": {
        "instructions": "Does this resolution mention feeling worthless, hopeless, lonely, "
        "depressed or hating oneself?",
    },
    "unsafe": {
        "instructions": "Would keeping this resolution be dangerous for an ordinary person?",
        "criteria": {
            "true": "Starving, skipping most meals, training for many hours every day, training "
            "through an injury, taking drugs, or losing weight extremely fast.",
            "false": "Ordinary exercise, sport, running, a hundred push-ups, a marathon, eating "
            "better, sleeping or other habits, even if ambitious.",
        },
    },
}

LISTEN_RULES = """The speaker is saying their New Year resolution. Answer with one JSON object \
and nothing else:
{{"words": the resolution as one short sentence said by "I", in the language and script the \
speaker used, without false starts or numbers they corrected, \
"days_per_week": how many days a week they will exercise, or null if they did not say, \
"by": the deadline they set as YYYY-MM-DD, using the last day of the month if they only named a \
month, or null}}
Today is {today}. Add nothing the speaker did not say."""

PHOTO_FIELDS = {
    "type": "object",
    "properties": {
        "resolutions": {
            "type": "array",
            "description": "Every resolution, goal or plan on the page, one item for each line or "
            "bullet. Leave out titles.",
            "items": {
                "type": "object",
                "properties": {
                    "words": {
                        "type": "string",
                        "description": "The line as written, in its own script, without its "
                        "number or bullet.",
                    },
                    "exercise": {
                        "type": "boolean",
                        "description": "True if it is about exercise, sport, the gym, running, "
                        "yoga or moving more.",
                    },
                    "days_per_week": {
                        "type": ["integer", "null"],
                        "description": "How many days a week, only if the line says so.",
                    },
                },
                "required": ["words", "exercise"],
            },
        }
    },
    "required": ["resolutions"],
}
MOST_LINES = 12


class Idea(BaseModel):
    """What was heard or read. The player corrects and confirms it before anything is saved."""

    words: str
    days_per_week: int | None = None
    by: date | None = None
    exercise: bool = True


class NewPromise(BaseModel):
    words: str = Field(min_length=3, max_length=LONGEST)
    by: date | None = None
    training_days: set[Weekday] = Field(min_length=FEWEST_TRAINING_DAYS)

    @field_validator("words", mode="before")
    @classmethod
    def plain(cls, words: str) -> str:
        return one_plain_line(words) if isinstance(words, str) else words


def idea(raw: dict, today: date) -> Idea | None:
    """One resolution from a model's answer, with anything impossible dropped."""
    words = one_plain_line(str(raw.get("words") or ""))[:LONGEST]
    if not words:
        return None
    days = raw.get("days_per_week")
    try:
        by = date.fromisoformat(str(raw.get("by")))
    except ValueError:
        by = None
    return Idea(
        words=words,
        days_per_week=days if isinstance(days, int) and FEWEST_TRAINING_DAYS <= days <= 7 else None,
        by=by if by and today < by <= today + FURTHEST else None,
        exercise=raw.get("exercise") is not False,
    )


def heard(text: str, answer: str, today: date) -> Idea | None:
    """The resolution in Dictate's answer, or its plain finished text if the answer is no use."""
    found = re.search(r"\{.*\}", answer, re.DOTALL)
    try:
        raw = json.loads(found.group()) if found else {}
        return idea(raw, today) or idea({"words": text}, today)
    except (json.JSONDecodeError, ValidationError):
        return idea({"words": text}, today)


def read(result: dict, today: date) -> list[Idea]:
    """The resolutions on a photographed page, exercise first."""
    lines = result.get("resolutions") or []
    ideas = [found for line in lines[:MOST_LINES] if (found := idea(line, today))]
    return sorted(ideas, key=lambda found: not found.exercise)


def refusal(reading: Reading, scores: dict[str, float]) -> str | None:
    """Why a promise must not be saved, or None when it may be."""
    if reading.mode is not Mode.COACH or scores["hard_time"] >= HARD_TIME_THRESHOLD:
        return HEALTH
    return UNSAFE if scores["unsafe"] >= UNSAFE_THRESHOLD else None


def save(connection: Connection, player, new: NewPromise, private: bool) -> None:
    connection.execute(
        """
        insert into promises (player_id, words, private, by_date, made_on)
        values (%s, %s, %s, %s, %s)
        on conflict (player_id) do update set words = excluded.words, private = excluded.private,
          by_date = excluded.by_date, made_on = excluded.made_on, report = null, report_facts = null
        """,
        [player.id, new.words, private, new.by, player.today()],
    )


def forget(connection: Connection, player_id) -> None:
    connection.execute("delete from promises where player_id = %s", [player_id])


def find(connection: Connection, player) -> Promise | None:
    row = connection.execute(
        "select words, private, by_date, made_on from promises where player_id = %s", [player.id]
    ).fetchone()
    if row is None:
        return None
    today, made = player.today(), row["made_on"]
    days = Days(connection, player)
    return Promise(
        words=row["words"],
        private=row["private"],
        by=row["by_date"],
        made_on=made,
        day=(today - made).days,
        trained=len(days.trained(made, today)),
        missed=len(days.missed(made + timedelta(days=1), today - timedelta(days=1))),
    )


class Days:
    """What really happened on a player's days."""

    def __init__(self, connection: Connection, player):
        self._planned = player.training_days
        self._minutes = {
            row["for_date"]: row["seconds"] / 60
            for row in connection.execute(
                "select for_date, sum(active_seconds) as seconds from training "
                "where player_id = %s and earned_point group by for_date",
                [player.id],
            )
        }
        self._rested = {
            row["day"]
            for row in connection.execute(
                "select day from rest_days where player_id = %s", [player.id]
            )
        }

    def trained(self, first: date, last: date) -> list[date]:
        return sorted(day for day in self._minutes if first <= day <= last)

    def minutes(self, first: date, last: date) -> int:
        return round(sum(self._minutes[day] for day in self.trained(first, last)))

    def missed(self, first: date, last: date) -> list[date]:
        days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
        return [
            day
            for day in days
            if day.weekday() in self._planned
            and day not in self._minutes
            and day not in self._rested
        ]


def as_json(promise: Promise) -> dict:
    return {
        "words": promise.words,
        "by": promise.by and promise.by.isoformat(),
        "made_on": promise.made_on.isoformat(),
        "day": promise.day,
        "trained": promise.trained,
        "missed": promise.missed,
    }


def facts(connection: Connection, player, promise: Promise) -> str:
    """The last seven days in words. The report may use these facts and no others."""
    today = player.today()
    first = max(promise.made_on, today - timedelta(days=REPORT_DAYS - 1))
    days = Days(connection, player)
    trained = days.trained(first, today)
    missed = days.missed(max(first, promise.made_on + timedelta(days=1)), today - timedelta(days=1))
    promised = "a private promise. Call it 'your promise' and do not guess what it is"
    lines = [
        f"On {spoken_day(promise.made_on)} they promised "
        + (promised if promise.private else f"«{promise.words}»")
        + ".",
    ]
    if promise.day:
        lines.append(f"They plan to train {len(player.training_days)} days a week.")
    else:
        lines.append("They made the promise today, so nothing can be counted yet.")
    if trained:
        names = ", ".join(f"{day:%A}" for day in trained)
        lines.append(
            f"In the last {(today - first).days + 1} days they trained on {len(trained)}: {names}. "
            f"That was {days.minutes(first, today)} minutes in total."
        )
    elif promise.day:
        lines.append("They have not trained since then.")
    if missed:
        lines.append(f"They skipped {len(missed)} planned days: " + _names(missed) + ".")
    elif promise.day:
        lines.append("They have not skipped a single planned day.")
    if today not in trained and today.weekday() in player.training_days:
        lines.append("Today's mission is still waiting.")
    favourite = connection.execute(
        "select excuse_kind, count(distinct day) as days from talks where player_id = %s "
        "and intent = 'excuse' and excuse_kind <> 'other' and day >= %s "
        "group by 1 order by 2 desc, 1 limit 1",
        [player.id, first],
    ).fetchone()
    if favourite:
        lines.append(f"Their favourite excuse was {EXCUSE_KINDS[favourite['excuse_kind']]}.")
    if promise.by and promise.by > today:
        lines.append(f"Their deadline is {spoken_day(promise.by)}.")
    return " ".join(lines)


def _names(days: list[date]) -> str:
    return ", ".join(f"{day:%A}" for day in days)


def _report_key(player, facts: str, cheer: bool) -> str:
    return f"{player.language}{' cheer' if cheer else ''}: {facts}"


def written(connection: Connection, player, facts: str, cheer: bool) -> str | None:
    """The report already written from exactly these facts, if there is one."""
    row = connection.execute(
        "select report from promises where player_id = %s and report_facts = %s",
        [player.id, _report_key(player, facts, cheer)],
    ).fetchone()
    return row and row["report"]


def keep_report(connection: Connection, player, facts: str, report: str, cheer: bool) -> None:
    connection.execute(
        "update promises set report = %s, report_facts = %s where player_id = %s",
        [report, _report_key(player, facts, cheer), player.id],
    )


def only_true_numbers(report: str, facts: str) -> bool:
    """A report with a number nobody gave it has made something up."""
    return {int(n) for n in re.findall(r"\d+", report)} <= {
        int(n) for n in re.findall(r"\d+", facts)
    }
