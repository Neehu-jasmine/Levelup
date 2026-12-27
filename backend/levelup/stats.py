"""The numbers on the statistics screen, all counted from finished missions and saved talks."""

from datetime import date, timedelta

from psycopg import Connection

from levelup.safety import EXCUSE_KINDS

WEEKS = 8


def overview(connection: Connection, player, joined: date, today: date) -> dict:
    done = connection.execute(
        "select for_date, category, active_seconds, effort, earned_point from training "
        "where player_id = %s order by completed_at",
        [player.id],
    ).fetchall()
    rested = {
        row["day"]
        for row in connection.execute("select day from rest_days where player_id = %s", [player.id])
    }
    trained = {row["for_date"] for row in done if row["earned_point"]}
    now, best = streaks(trained, rested, player.training_days, joined, today)

    monday = today - timedelta(days=today.weekday())
    weeks = []
    for back in reversed(range(WEEKS)):
        start = monday - timedelta(weeks=back)
        rows = [r for r in done if start <= r["for_date"] < start + timedelta(weeks=1)]
        weeks.append({"start": start.isoformat(), "minutes": minutes(rows)})

    talks = {
        row["what"]: row["n"]
        for row in connection.execute(
            "select coalesce(excuse_kind, intent) as what, count(distinct day) as n from talks "
            "where player_id = %s group by 1",
            [player.id],
        )
    }
    dares_kept = connection.execute(
        "select count(distinct for_date) as n from training join talks "
        "on talks.player_id = training.player_id and day = for_date and intent = 'accept' "
        "where training.player_id = %s and earned_point",
        [player.id],
    ).fetchone()["n"]
    return {
        "minutes": minutes(done),
        "missions": len(done),
        "streak": now,
        "best_streak": best,
        "longest": max((row["active_seconds"] for row in done), default=0) // 60,
        "weeks": weeks,
        "kinds": {
            kind: minutes([row for row in done if row["category"] == kind])
            for kind in ("strength", "stamina", "mobility", "gym")
        },
        "efforts": [
            {"date": row["for_date"].isoformat(), "effort": row["effort"]} for row in done[-10:]
        ],
        "excuses": {kind: talks.get(kind, 0) for kind in (*EXCUSE_KINDS, "tired", "other")},
        "dares": {"accepted": talks.get("accept", 0), "kept": dares_kept},
        "rest_days": len(rested),
    }


def best_streak(connection: Connection, player, joined: date, today: date) -> int:
    trained = connection.execute(
        "select distinct for_date as day from training where player_id = %s and earned_point",
        [player.id],
    )
    rested = connection.execute("select day from rest_days where player_id = %s", [player.id])
    days = {row["day"] for row in trained}, {row["day"] for row in rested}
    return streaks(*days, player.training_days, joined, today)[1]


def minutes(rows: list[dict]) -> int:
    return round(sum(row["active_seconds"] for row in rows) / 60)


def streaks(
    trained: set[date], rested: set[date], training_days, joined: date, today: date
) -> tuple[int, int]:
    """Planned days trained in a row, now and at best. Rest and days off never break one."""
    run = best = 0
    for n in range((today - joined).days + 1):
        day = joined + timedelta(days=n)
        if day in trained:
            run += 1
            best = max(best, run)
        elif day < today and day not in rested and day.weekday() in training_days:
            run = 0
    return run, best
