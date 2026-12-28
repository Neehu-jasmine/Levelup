"""The portraits of the people who made LEVELUP, for the end of the main page.

Only the maker can add or remove one, with the key that also opens the inbox.
"""

from typing import Literal

from psycopg import Connection

Developer = Literal["neeha", "ranga"]
"""Their names and what they do are in frontend/lib/developers.ts."""
MAX_PICTURE_BYTES = 200_000


def with_photos(connection: Connection) -> list[dict]:
    """Who has a photo. The version changes with it, so a browser never shows the old one."""
    return connection.execute(
        "select developer, (extract(epoch from updated_at) * 1000)::bigint as version "
        "from developer_photos order by developer"
    ).fetchall()


def photo(connection: Connection, developer: Developer) -> bytes | None:
    row = connection.execute(
        "select picture from developer_photos where developer = %s", [developer]
    ).fetchone()
    return row["picture"] if row else None


def hang(connection: Connection, developer: Developer, picture: bytes) -> None:
    connection.execute(
        "insert into developer_photos (developer, picture) values (%s, %s) on conflict (developer) "
        "do update set picture = excluded.picture, updated_at = clock_timestamp()",
        [developer, picture],
    )


def take_down(connection: Connection, developer: Developer) -> None:
    connection.execute("delete from developer_photos where developer = %s", [developer])
