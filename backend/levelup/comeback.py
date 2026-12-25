"""A gentle way back after time away: three short missions, each a little longer than the last."""

from datetime import date

from psycopg import Connection

from levelup.missions import Level

DAYS_AWAY = 4
DAYS = 3
BONUS_XP = 60


def begin_if_due(connection: Connection, player_id, joined: date, today: date) -> None:
    """Starts a comeback when nothing was finished in the last four days."""
    last = connection.execute(
        "select max(for_date) as day from training where player_id = %s and earned_point",
        [player_id],
    ).fetchone()["day"]
    if (today - (last or joined)).days < DAYS_AWAY:
        return
    current = active(connection, player_id)
    if current and current["done"] == 0:
        return  # already waiting for them
    connection.execute(
        "delete from comebacks where player_id = %s and finished_on is null", [player_id]
    )
    connection.execute(
        "insert into comebacks (player_id, started_on) values (%s, %s) on conflict do nothing",
        [player_id, today],
    )


def active(connection: Connection, player_id) -> dict | None:
    return connection.execute(
        """
        select started_on, (
          select count(*) from missions where missions.player_id = comebacks.player_id
            and comeback_on = started_on and earned_point
        ) as done
        from comebacks where player_id = %s and finished_on is null
        """,
        [player_id],
    ).fetchone()


def easier(done: int, level: Level, minutes: int) -> tuple[Level, int]:
    """Day 1 is at most 10 minutes and day 2 at most 15. Harder exercises wait until it is over."""
    if done < DAYS - 1:
        return "beginner", min(minutes, (10, 15)[done])
    return "regular" if level == "advanced" else level, minutes


def finish_if_done(connection: Connection, player_id, today: date) -> bool:
    current = active(connection, player_id)
    if current is None or current["done"] < DAYS:
        return False
    connection.execute(
        "update comebacks set finished_on = %s where player_id = %s and started_on = %s",
        [today, player_id, current["started_on"]],
    )
    return True


def overview(connection: Connection, player_id, today: date) -> dict | None:
    """What the home screen shows: during a comeback, and on the day it is finished."""
    row = active(connection, player_id)
    if row:
        rested = connection.execute(
            "select 1 from rest_days where player_id = %s and day >= %s - 14 and day < %s limit 1",
            [player_id, row["started_on"], row["started_on"]],
        ).fetchone()
        return {"done": row["done"], "of": DAYS, "after_rest": rested is not None}
    finished = connection.execute(
        "select 1 from comebacks where player_id = %s and finished_on = %s", [player_id, today]
    ).fetchone()
    return {"done": DAYS, "of": DAYS, "after_rest": False} if finished else None
