"""A taste of the game for visitors who have not made a character."""

import hashlib
import secrets
from collections import Counter
from datetime import UTC, datetime, time

from psycopg import Connection

from levelup import players
from levelup.student import Student

SALT = secrets.token_bytes(16)
"""New at every start and never saved, so a stored visitor cannot be traced to an address."""
ROAST_LEVEL = 3
"""Final Boss is for adults, and nobody has told us their age yet."""
DARE = "march on the spot for thirty seconds"
"""The front page shows this dare on a button under every roast and counts its seconds down."""
DARE_DONE = "your dare, thirty seconds of marching on the spot, right after making an excuse"


def as_student(language: str) -> Student:
    return Student(
        nickname="Challenger",
        language=language,
        roast_level=ROAST_LEVEL,
        goal="exercise regularly",
        first_step=DARE,
        report="This is their first visit, so there is no record yet. Their first mission is ready "
        "as soon as they create a character.",
    )


def take_turn(connection: Connection, address: str, per_visitor: int, everyone: int) -> bool:
    day = players.now().date()
    connection.execute("delete from guest_turns where day < %s", [day])
    total = connection.execute(
        "select coalesce(sum(turns), 0) as turns from guest_turns"
    ).fetchone()
    if total["turns"] >= everyone:
        return False
    visitor = hashlib.sha256(SALT + address.encode()).hexdigest()
    row = connection.execute(
        """
        insert into guest_turns values (%s, %s, 1)
        on conflict (day, visitor) do update set turns = guest_turns.turns + 1
        where guest_turns.turns < %s
        returning turns
        """,
        [day, visitor, per_visitor],
    ).fetchone()
    return row is not None


newcomers: Counter[tuple] = Counter()
"""Characters made from each address today. Kept in memory only, so no address is ever saved."""


def may_join(connection: Connection, address: str, per_address: int, everyone: int) -> bool:
    """Stops one script from filling the database with characters."""
    day = players.now().date()
    for old in [key for key in newcomers if key[0] != day]:
        del newcomers[old]
    made = connection.execute(
        "select count(*) as n from players where created_at >= %s",
        [datetime.combine(day, time(), UTC)],
    ).fetchone()["n"]
    if made >= everyone or newcomers[day, address] >= per_address:
        return False
    newcomers[day, address] += 1
    return True
