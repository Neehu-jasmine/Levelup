"""Badges and bonus XP. Everything here follows from missions a player really finished."""

from datetime import date

from psycopg import Connection

from levelup import bosses, comeback, journey, progression, quests, stats
from levelup.packs import Pack

# Every universe gives these its own name, story and artwork. The order is the Trophy Room's.
BADGES: dict[str, tuple[str, str]] = {
    "first": ("common", "Finish at least half of your first mission"),
    "dare": ("uncommon", "Accept your mentor’s dare, then finish that day’s mission"),
    "journey": ("uncommon", "Finish all four days of the Workout Journey"),
    "comeback": ("uncommon", "Finish the three-day comeback after time away"),
    "gym_first": ("common", "Check in and out of a gym"),
    "record": ("uncommon", "Beat your own best at any gym exercise"),
    "steps": ("rare", "Reach your step goal on seven days"),
    "five_days": ("rare", "Train on five planned days in a row"),
    "workouts_10": ("rare", "Finish ten missions or workouts, each at least halfway"),
    "boss": ("epic", "Beat a weekly boss"),
    "quests": ("rare", "Win 25 quests"),
    "week": ("rare", "Complete a weekly training challenge of two days or more"),
    "month": ("epic", "Complete a monthly training challenge of six days or more"),
    "rank_2": ("uncommon", "Reach the second rank"),
    "rank_3": ("rare", "Reach the third rank"),
    "rank_4": ("epic", "Reach the fourth rank"),
    "rank_5": ("legendary", "Reach the highest rank"),
}
MANY_WORKOUTS = 10
LONG_STREAK = 5
MANY_WALKS = 7
MEANINGFUL_WEEK = 2
MEANINGFUL_MONTH = 6


def settle(connection: Connection, player, joined: date, today: date, pack: Pack) -> None:
    """Pays every challenge and gives every badge that has been earned. Safe to repeat."""
    earned: set[str] = set()
    for challenge in quests.current(connection, player, today):
        # Steps and walks pay under the same names in steps.py.
        if not challenge.complete or not challenge.key.startswith(("day-", "week-", "month-")):
            continue
        pay(connection, player.id, challenge.key, challenge.xp)
        if challenge.kind == "week_days" and challenge.target >= MEANINGFUL_WEEK:
            earned.add("week")
        if challenge.kind == "month_days" and challenge.target >= MEANINGFUL_MONTH:
            earned.add("month")
    if comeback.finish_if_done(connection, player.id, today):
        pay(connection, player.id, f"comeback-{today}", comeback.BONUS_XP)
        earned.add("comeback")

    monday = bosses.monday_of(today)
    if bosses.fight(connection, player, joined, monday).beaten:
        pay(connection, player.id, bosses.reward(monday), bosses.XP)
    bosses.record(connection, player, joined, today)

    facts = connection.execute(
        """
        select
          (select count(*) from visits where player_id = %(id)s and xp > 0) as visits,
          (select count(*) from bonus_xp where player_id = %(id)s and reason like 'record-%%')
            as records,
          (select count(*) from bonus_xp where player_id = %(id)s and reason like 'boss-%%')
            as wins,
          (select count(*) from bonus_xp where player_id = %(id)s and reason like 'steps-%%')
            as step_days,
          count(*) filter (where earned_point) as finished,
          count(*) filter (where earned_point and exists (
            select 1 from talks where talks.player_id = training.player_id
              and day = for_date and intent = 'accept'
          )) as dared
        from training where player_id = %(id)s
        """,
        {"id": player.id},
    ).fetchone()
    if facts["finished"]:
        earned.add("first")
    if facts["dared"]:
        earned.add("dare")
    if facts["finished"] >= MANY_WORKOUTS:
        earned.add("workouts_10")
    if facts["visits"]:
        earned.add("gym_first")
    if facts["records"]:
        earned.add("record")
    if facts["step_days"] >= MANY_WALKS:
        earned.add("steps")
    if facts["wins"]:
        earned.add("boss")
    if stats.best_streak(connection, player, joined, today) >= LONG_STREAK:
        earned.add("five_days")
    if journey.next_day(connection, player.id) is None:
        earned.add("journey")
    if quests.stars(connection, player.id) >= quests.MANY_QUESTS:
        earned.add("quests")
    tier = progression.current(connection, player, pack.ranks)["tier"]
    earned |= {f"rank_{n}" for n in range(2, tier + 1)}

    for badge in earned:
        connection.execute(
            "insert into badges values (%s, %s, %s) on conflict do nothing",
            [player.id, badge, today],
        )


def pay(connection: Connection, player_id, reason: str, amount: int) -> None:
    connection.execute(
        "insert into bonus_xp (player_id, reason, amount) values (%s, %s, %s) "
        "on conflict do nothing",
        [player_id, reason, amount],
    )


def trophy_room(connection: Connection, player_id, pack: Pack) -> list[dict]:
    earned = {
        row["badge"]: row["earned_on"].isoformat()
        for row in connection.execute(
            "select badge, earned_on from badges where player_id = %s", [player_id]
        )
    }
    return [
        {
            "key": key,
            "name": pack.badges[key].name,
            "story": pack.badges[key].story,
            "rarity": rarity,
            "condition": condition,
            "earned_on": earned.get(key),
        }
        for key, (rarity, condition) in BADGES.items()
    ]
