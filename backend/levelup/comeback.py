"""A gentle way back after time away: three short missions, each a little longer than the last."""

from datetime import date, datetime, timedelta

from psycopg import Connection

from levelup.missions import Level

DAYS_AWAY = 4
MISSED = 3
"""Planned days without training that make it a break, or fewer for somebody who plans fewer."""
DAYS = 3
BONUS_XP = 60


def is_break(last: date, today: date, planned: set[int]) -> bool:
    """Four quiet days are a break only if training was planned on enough of them."""
    quiet = [last + timedelta(days=n) for n in range(1, (today - last).days)]
    missed = sum(day.weekday() in planned for day in quiet)
    return len(quiet) >= DAYS_AWAY - 1 and missed >= min(MISSED, max(1, len(planned)))


def begin_if_due(
    connection: Connection, player_id, joined: date, today: date, planned: set[int]
) -> None:
    """Starts a comeback when several planned days went by with nothing finished."""
    last = connection.execute(
        "select max(for_date) as day from training where player_id = %s and earned_point",
        [player_id],
    ).fetchone()["day"]
    if not is_break(last or joined, today, planned):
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
        select started_on, seen_at, (
          select count(distinct for_date) from training
          where training.player_id = comebacks.player_id and for_date >= started_on and earned_point
        ) as done
        from comebacks where player_id = %s and finished_on is null
        """,
        [player_id],
    ).fetchone()


def under_way(connection: Connection, player_id) -> bool:
    current = active(connection, player_id)
    return current is not None and current["done"] < DAYS


def seen(connection: Connection, player_id, at: datetime) -> None:
    connection.execute(
        "update comebacks set seen_at = coalesce(seen_at, %s) "
        "where player_id = %s and finished_on is null",
        [at, player_id],
    )


def welcome(connection: Connection, player, minutes: int) -> dict:
    """Everything somebody already has when they come back, and the three days that lead back in."""
    one = connection.execute(
        """
        select
          (select max(for_date) from training where player_id = %(id)s) as last_day,
          (select count(*) from training where player_id = %(id)s and category <> 'gym')
            as missions,
          (select count(*) from training where player_id = %(id)s and category = 'gym')
            as workouts,
          (select coalesce(sum(active_seconds), 0) / 60 from training where player_id = %(id)s)
            as minutes,
          (select coalesce(sum(cardinality(records)), 0) from workouts where player_id = %(id)s)
            as records,
          (select count(*) from badges where player_id = %(id)s) as badges
        """,
        {"id": player.id},
    ).fetchone()
    usual = player.session_minutes
    return {
        **one,
        "last_day": one["last_day"] and one["last_day"].isoformat(),
        "minutes": int(one["minutes"]),
        # Today's mission is planned already. The other two follow the same rule.
        "plan": [minutes, min(usual, 15), usual],
    }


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
        return {
            "done": row["done"],
            "of": DAYS,
            "after_rest": rested is not None,
            "welcome": row["seen_at"] is None and row["done"] == 0,
        }
    finished = connection.execute(
        "select 1 from comebacks where player_id = %s and finished_on = %s", [player_id, today]
    ).fetchone()
    return {"done": DAYS, "of": DAYS, "after_rest": False, "welcome": False} if finished else None
