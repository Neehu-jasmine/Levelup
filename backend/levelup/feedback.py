"""What players and visitors think of LEVELUP, for its maker to read.

It is private: a player sees only their own, and reading all of it needs the FEEDBACK_KEY from the
server's settings. No model ever sees it.
"""

import secrets
from collections import Counter
from datetime import UTC, datetime, time, timedelta
from typing import Literal
from uuid import UUID

from psycopg import Connection
from pydantic import BaseModel, ConfigDict, Field, field_validator

from levelup import players
from levelup.languages import LanguageCode
from levelup.players import Player

A_DAY = 10
"""Messages from one player in 24 hours."""
FROM_VISITORS = 300
"""Messages from all visitors together in a day, because one address can be faked."""
ON_THE_WALL = 20
"""The newest ones take turns on the main page."""
SHORTEST_KEY = 16
"""A key that is easy to guess opens nothing."""
ENOUGH = "That’s a lot of feedback for one day. Send more tomorrow."


class NewFeedback(BaseModel):
    model_config = ConfigDict(extra="forbid")
    about: Literal["like", "problem", "idea"]
    words: str = Field(max_length=1000)
    may_quote: bool = False

    @field_validator("words")
    @classmethod
    def something(cls, words: str) -> str:
        words = words.replace("\x00", "").strip()
        if not words:
            raise ValueError("Write something first.")
        return words


class Note(NewFeedback):
    """From a visitor. Saying that it may be quoted also says that they are 18 or over."""

    language: LanguageCode
    name: str = Field(default="", max_length=30)

    @field_validator("name")
    @classmethod
    def one_line(cls, name: str) -> str:
        return " ".join(name.replace("\x00", "").split())


visitors: Counter[tuple] = Counter()
"""Messages from each address today. Kept in memory only, so no address is ever saved."""


def save(connection: Connection, player: Player, new: NewFeedback) -> bool:
    """False when the player has sent enough for today."""
    now = players.now()
    # Waits for another message from the same player, so two at once are both counted.
    connection.execute("select 1 from players where id = %s for update", [player.id])
    sent = connection.execute(
        "select count(*) as n from feedback where player_id = %s and sent_at > %s",
        [player.id, now - timedelta(days=1)],
    ).fetchone()["n"]
    if sent >= A_DAY:
        return False
    # Nobody under 18 is quoted in public, whatever their browser sends.
    may_quote = new.may_quote and player.age_band == "adult"
    connection.execute(
        "insert into feedback (player_id, language, about, words, may_quote, sent_at) "
        "values (%s, %s, %s, %s, %s, %s)",
        [player.id, player.language, new.about, new.words, may_quote, now],
    )
    return True


def save_note(connection: Connection, address: str, note: Note) -> bool:
    """False when this visitor, or all of them together, have sent enough for today."""
    now = players.now()
    today = now.date()
    for old in [key for key in visitors if key[0] != today]:
        del visitors[old]
    sent = connection.execute(
        "select count(*) as n from feedback where player_id is null and sent_at >= %s",
        [datetime.combine(today, time(), UTC)],
    ).fetchone()["n"]
    if sent >= FROM_VISITORS or visitors[today, address] >= A_DAY:
        return False
    visitors[today, address] += 1
    connection.execute(
        "insert into feedback (visitor_name, language, about, words, may_quote, sent_at) "
        "values (%s, %s, %s, %s, %s, %s)",
        [note.name or None, note.language, note.about, note.words, note.may_quote, now],
    )
    return True


def mine(connection: Connection, player: Player) -> list[dict]:
    return connection.execute(
        "select id, about, words, may_quote, sent_at from feedback where player_id = %s "
        "order by sent_at desc",
        [player.id],
    ).fetchall()


def take_back(connection: Connection, player: Player, feedback_id: UUID) -> None:
    connection.execute(
        "delete from feedback where id = %s and player_id = %s", [feedback_id, player.id]
    )


def opens(key: str, given: str) -> bool:
    return len(key) >= SHORTEST_KEY and secrets.compare_digest(key.encode(), given.encode())


def everything(connection: Connection) -> list[dict]:
    """The newest 500, for the maker."""
    return connection.execute(
        "select feedback.id, about, words, may_quote, sent_at, feedback.language, "
        "shown_at is not null as shown, "
        "coalesce(nickname, visitor_name) as name, player_id is not null as plays "
        "from feedback left join players on players.id = player_id "
        "order by sent_at desc limit 500"
    ).fetchall()


class Showing(BaseModel):
    shown: bool


def show(connection: Connection, feedback_id: UUID, shown: bool) -> bool:
    """Puts a message on the main page or takes it off. False if its writer never agreed to that."""
    changed = connection.execute(
        "update feedback set shown_at = %s where id = %s and may_quote returning id",
        [players.now() if shown else None, feedback_id],
    ).fetchone()
    return changed is not None


def wall(connection: Connection) -> list[dict]:
    """What everybody may read: only what its writer allowed and the maker picked."""
    return connection.execute(
        "select feedback.id, about, words, feedback.language, "
        "coalesce(nickname, visitor_name) as name "
        "from feedback left join players on players.id = player_id "
        "where may_quote and shown_at is not null order by shown_at desc limit %s",
        [ON_THE_WALL],
    ).fetchall()
