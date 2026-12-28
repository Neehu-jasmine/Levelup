"""XP and ranks. Fixed rules: the mentor can talk about them but never change them."""

from collections import Counter
from datetime import date, timedelta

from psycopg import Connection

BASE_XP = 40
XP_PER_MINUTE = 2
DAYS_IN_A_STEADY_WEEK = 3
LEVEL_XP = 50

# (XP, steady weeks) needed for each of a universe's five ranks. Weeks stop anyone rushing.
RANKS = [(0, 0), (300, 0), (1200, 3), (3500, 8), (8000, 16)]


# What stands beside the player's avatar, and the XP that earns it. The first mission earns one.
GEAR = [
    ("shaker", "Shaker bottle", 50),
    ("mat", "Exercise mat", 250),
    ("dumbbell", "Dumbbell", 600),
    ("watch", "Fitness watch", 1200),
    ("pack", "Explorer's backpack", 2000),
]


def gear(xp: int) -> list[dict]:
    return [
        {"key": key, "name": name, "xp": need, "earned": xp >= need} for key, name, need in GEAR
    ]


def level(xp: int) -> dict:
    """A number beside the rank that grows more often. Each level takes 50 XP more than the last."""
    n = 1
    while xp >= LEVEL_XP * (n + 1) * n // 2:
        n += 1
    return {
        "level": n,
        "level_from": LEVEL_XP * n * (n - 1) // 2,
        "level_to": LEVEL_XP * (n + 1) * n // 2,
    }


def mission_xp(active_seconds: int, planned_seconds: int) -> int:
    """Finishing part of a mission earns that part of its XP."""
    full = BASE_XP + XP_PER_MINUTE * planned_seconds / 60
    return round(full * active_seconds / planned_seconds)


def rank(xp: int, steady_weeks: int, names: list[str]) -> dict:
    tier = max(
        i
        for i, (need_xp, need_weeks) in enumerate(RANKS)
        if xp >= need_xp and steady_weeks >= need_weeks
    )
    following = None
    if tier + 1 < len(RANKS):
        need_xp, need_weeks = RANKS[tier + 1]
        following = {"name": names[tier + 1], "xp": need_xp, "steady_weeks": need_weeks}
    return {"tier": tier + 1, "rank": names[tier], "next_rank": following}


def current(connection: Connection, player, names: list[str]) -> dict:
    row = connection.execute(
        """
        select
          (select coalesce(sum(amount), 0) from xp_ledger where player_id = %(id)s)
            + (select coalesce(sum(amount), 0) from journey_rewards where player_id = %(id)s)
            + (select coalesce(sum(amount), 0) from bonus_xp where player_id = %(id)s)
            as xp,
          (select count(*) from training where player_id = %(id)s)
            as missions_completed
        """,
        {"id": player.id},
    ).fetchone()
    weeks = steady_weeks(connection, player)
    return (
        row
        | {"steady_weeks": weeks}
        | level(row["xp"])
        | {"gear": gear(row["xp"])}
        | rank(row["xp"], weeks, names)
    )


def steady_weeks(connection: Connection, player) -> int:
    """Someone who planned two days a week is steady when they train on both. In a week with two
    plans the smaller one counts, so a new plan never takes a steady week away."""
    trained = Counter(
        row["for_date"] - timedelta(days=row["for_date"].weekday())
        for row in connection.execute(
            "select distinct for_date from training where player_id = %s and earned_point",
            [player.id],
        )
    )

    def needed(monday: date) -> int:
        week = [monday + timedelta(days=n) for n in range(7)]
        return min(DAYS_IN_A_STEADY_WEEK, *(len(player.days_on(day)) for day in week))

    return sum(days >= needed(monday) for monday, days in trained.items())
