from functools import lru_cache

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from levelup.settings import BACKEND_DIR, get_settings


def check(connection: Connection) -> None:
    """Refuse a dead connection, and replace all others that died with it.

    The pool waits longer after each dead one it finds, so with five a request would run out of time.
    """
    try:
        ConnectionPool.check_connection(connection)
    except Exception:
        get_pool().check()
        raise


@lru_cache
def get_pool() -> ConnectionPool:
    # Supabase's pooler does not support prepared statements, so they stay off.
    return ConnectionPool(
        get_settings().database_url,
        min_size=1,
        max_size=5,
        open=True,
        timeout=10,
        # The database can close connections that sit idle, so a dead one is replaced before use.
        check=check,
        kwargs={"row_factory": dict_row, "prepare_threshold": None},
    )


def migrate(connection: Connection) -> list[str]:
    """Apply each SQL file in migrations/ once, in order."""
    with connection.transaction():
        connection.execute("select pg_advisory_xact_lock(25122026)")
        connection.execute("create table if not exists schema_migrations (name text primary key)")
        done = {row["name"] for row in connection.execute("select name from schema_migrations")}
        new = [p for p in sorted((BACKEND_DIR / "migrations").glob("*.sql")) if p.name not in done]
        for path in new:
            connection.execute(path.read_text(encoding="utf-8"))
            connection.execute("insert into schema_migrations values (%s)", [path.name])
    return [path.name for path in new]
