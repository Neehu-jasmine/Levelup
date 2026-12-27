"""What players think of LEVELUP, for its maker to read.

It is private: a player sees only their own, and reading all of it needs the FEEDBACK_KEY from the
server's settings. No model ever sees it.
"""

import secrets
from datetime import timedelta
from typing import Literal
from uuid import UUID

from psycopg import Connection
from pydantic import BaseModel, ConfigDict, Field, field_validator

from levelup import players
from levelup.players import Player

A_DAY = 10
"""Messages from one player in 24 hours."""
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
        "insert into feedback (player_id, about, words, may_quote, sent_at) "
        "values (%s, %s, %s, %s, %s)",
        [player.id, new.about, new.words, may_quote, now],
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
        "select feedback.id, about, words, may_quote, sent_at, nickname, universe, language "
        "from feedback join players on players.id = player_id order by sent_at desc limit 500"
    ).fetchall()
