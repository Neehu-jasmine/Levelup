"""What a mentor remembers: excuses, promises and dares, checked against real missions."""

from dataclasses import dataclass, field
from datetime import date, timedelta

from psycopg import Connection

REMEMBERED_DAYS = 30
CONVERSATION_MINUTES = 20
CONVERSATION_TURNS = 3
TOPICS_TO_AVOID = 6
PROMISE = "their New Year promise"
DREAM = "their dream"
"""Kept with a roast's topics when it threw one of these back, so the next one takes a turn off."""


@dataclass(frozen=True)
class Dream:
    """Something they want to do, from their Dream Wall.

    Their reason is left out on purpose: it is often about someone they love, and the model made
    jokes about that person. The app shows the reason itself, word for word.
    """

    id: str
    words: str
    days: int
    """How many days it has been waiting."""


@dataclass(frozen=True)
class Promise:
    """The one New Year promise a player made to their mentor."""

    words: str
    private: bool
    """About weight or looks. The mentor may know there is one, never what it says."""
    by: date | None
    made_on: date
    day: int
    """How many days ago it was made."""
    trained: int
    missed: int
    """Planned days since then with no mission and no rest. The day it was made is never one."""


@dataclass(frozen=True)
class Memory:
    excuses: dict[str, int] = field(default_factory=dict)
    """How many earlier days each kind of excuse was used on."""
    last_excuse: str | None = None
    broken_promise: str | None = None
    due_promise: str | None = None
    """Yesterday they said they would start tomorrow. That is today."""
    failed_dare: bool = False
    """The last time they accepted a dare on an earlier day, they did not finish."""
    dare_today: bool = False
    excuse_today: str | None = None
    used: frozenset[str] = frozenset()
    """Comedy topics and titles from the last few roasts."""
    just_thrown: str | None = None
    """PROMISE or DREAM, when the last roast threw it at them."""
    conversation: tuple[tuple[str, str], ...] = ()
    """What was just said, oldest first: (player, mentor)."""


def save(connection: Connection, player_id, today: date, said: str, reply) -> None:
    connection.execute(
        "insert into talks (player_id, day, said, reply, intent, excuse_kind, used) "
        "values (%s, %s, %s, %s, %s, %s, %s)",
        [
            player_id,
            today,
            said[:300],
            reply.spoken,
            reply.intent,
            reply.excuse_kind,
            list(reply.used),
        ],
    )


def forget(connection: Connection, player_id) -> None:
    connection.execute("delete from talks where player_id = %s", [player_id])


def recall(connection: Connection, player_id, today: date) -> Memory:
    talks = connection.execute(
        """
        select day, said, reply, intent, excuse_kind, used,
          created_at > now() - make_interval(mins => %s) as just_now
        from talks where player_id = %s and day > %s order by id
        """,
        [CONVERSATION_MINUTES, player_id, today - timedelta(days=REMEMBERED_DAYS)],
    ).fetchall()
    trained = {
        row["for_date"]
        for row in connection.execute(
            "select for_date from missions where player_id = %s and earned_point", [player_id]
        )
    }
    rested = {
        row["day"]
        for row in connection.execute("select day from rest_days where player_id = %s", [player_id])
    }

    def kept(day: date) -> bool:
        """Trained or rested on that day."""
        return day in trained or day in rested

    earlier = [talk for talk in talks if talk["day"] < today]
    excuses = [talk for talk in earlier if talk["intent"] == "excuse"]
    days: dict[str, set[date]] = {}
    for talk in excuses:
        days.setdefault(talk["excuse_kind"] or "other", set()).add(talk["day"])

    promise = next((t for t in reversed(excuses) if t["excuse_kind"] == "later"), None)
    broken = due = None
    if promise:
        after = promise["day"] + timedelta(days=1)
        waited = [after + timedelta(days=n) for n in range((today - after).days)]
        if after == today:
            due = promise["said"]
        elif not any(kept(day) for day in waited):
            broken = promise["said"]

    dare = next((t for t in reversed(earlier) if t["intent"] == "accept"), None)
    now = [talk for talk in talks if talk["day"] == today]
    roasts = [talk["used"] for talk in talks if talk["used"]]
    last = roasts[-1] if roasts else []
    return Memory(
        excuses={kind: len(found) for kind, found in days.items()},
        last_excuse=excuses[-1]["said"] if excuses else None,
        broken_promise=broken,
        due_promise=due,
        failed_dare=dare is not None and not kept(dare["day"]),
        dare_today=any(talk["intent"] == "accept" for talk in now),
        excuse_today=next((t["said"] for t in reversed(now) if t["intent"] == "excuse"), None),
        used=frozenset(used for roast in roasts[-TOPICS_TO_AVOID:] for used in roast),
        just_thrown=next((what for what in (PROMISE, DREAM) if what in last), None),
        conversation=tuple((talk["said"], talk["reply"]) for talk in talks if talk["just_now"])[
            -CONVERSATION_TURNS:
        ],
    )
