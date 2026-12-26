"""One boss each week. Real training is the only thing that hurts it, and rest makes it weaker.

Nothing about a fight is stored except the reward: health and damage are counted again each time
from what the player really did, so no hit can land twice.
"""

import secrets
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from psycopg import Connection, errors

HEALTH_PER_DAY = 100
"""For each planned day of the week, so somebody who keeps to the plan always wins."""
MOST_DAYS = 5
MOST_PER_DAY = 200
"""Skipping all week and rescuing it on Sunday does not work."""
HITS = {
    "mission": 100,
    "part": 40,
    "workout": 100,
    "visit": 30,
    "record": 30,
    "steps": 40,
    "walk": 20,
}
XP = 100
BOARD_SIZE = 10

FIRST = "Amber Brave Copper Crimson Daring Electric Golden Hidden Iron Jade Lucky Midnight "
FIRST += "Neon Quiet Rapid Silver Solar Stormy Velvet Wild"
SECOND = "Badger Bison Cheetah Cobra Eagle Falcon Fox Gecko Heron Jaguar Lynx Mongoose Otter "
SECOND += "Panther Peacock Rhino Sparrow Tiger Turtle Yak"


@dataclass(frozen=True)
class Fight:
    monday: date
    health: int
    hits: list[dict]
    """Each has a day, a kind and its damage, in the order they landed."""
    paid: bool

    @property
    def damage(self) -> int:
        return sum(hit["damage"] for hit in self.hits)

    @property
    def beaten(self) -> bool:
        # A win stays a win, whatever changes later in the week.
        return self.paid or self.damage >= self.health

    @property
    def left(self) -> int:
        return 0 if self.beaten else self.health - self.damage


def fight(connection: Connection, player, joined: date, monday: date) -> Fight:
    sunday = monday + timedelta(days=6)
    about = {"id": player.id, "monday": monday, "sunday": sunday}
    rested = {
        row["day"]
        for row in connection.execute("select day from rest_days where player_id = %(id)s", about)
    }
    week = [monday + timedelta(days=n) for n in range(7)]
    planned = sum(
        day >= joined and day.weekday() in player.training_days and day not in rested
        for day in week
    )
    hits = landed(connection, player.id, monday)
    paid = connection.execute(
        "select 1 from bonus_xp where player_id = %s and reason = %s",
        [player.id, reward(monday)],
    ).fetchone()
    health = HEALTH_PER_DAY * max(1, min(MOST_DAYS, planned))
    return Fight(monday, health, hits, paid is not None)


def landed(connection: Connection, player_id, monday: date, since: datetime | None = None) -> list:
    """What the player did that week, as hits, in the order they landed."""
    found = connection.execute(
        """
        select for_date as day, completed_at as at,
          case when not earned_point then 'part' when category = 'gym' then 'workout'
            else 'mission' end as kind
          from training
          where player_id = %(id)s and for_date between %(monday)s and %(sunday)s
        union all
        select for_date, left_at, 'visit' from visits
          where player_id = %(id)s and xp > 0 and for_date between %(monday)s and %(sunday)s
        union all
        select substr(reason, 8, 10)::date, created_at, 'record' from bonus_xp
          where player_id = %(id)s and reason ~ '^record-\\d{4}-\\d\\d-\\d\\d-'
            and substr(reason, 8, 10)::date between %(monday)s and %(sunday)s
        union all
        select right(reason, 10)::date, created_at, split_part(reason, '-', 1) from bonus_xp
          where player_id = %(id)s and reason ~ '^(steps|walk)-\\d{4}-\\d\\d-\\d\\d$'
            and right(reason, 10)::date between %(monday)s and %(sunday)s
        order by day, at, kind
        """,
        {"id": player_id, "monday": monday, "sunday": monday + timedelta(days=6)},
    ).fetchall()
    hits, today = [], {}
    for hit in found:
        if since and hit["at"] < since:
            continue
        day = hit["day"]
        damage = min(HITS[hit["kind"]], MOST_PER_DAY - today.get(day, 0))
        today[day] = today.get(day, 0) + damage
        if damage:
            hits.append({"day": day, "kind": hit["kind"], "damage": damage})
    return hits


def reward(monday: date) -> str:
    return f"boss-{monday}"


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def overview(connection: Connection, player, joined: date, today: date, boss) -> dict:
    monday = monday_of(today)
    now = fight(connection, player, joined, monday)
    before = monday - timedelta(days=7)
    last = None
    if joined < monday:
        last = "beaten" if fight(connection, player, joined, before).beaten else "escaped"
    wins = connection.execute(
        "select count(*) as n from bonus_xp where player_id = %s and reason like 'boss-%%'",
        [player.id],
    ).fetchone()["n"]
    return {
        "name": boss.name,
        "story": boss.story,
        "health": now.health,
        "left": now.left,
        "beaten": now.beaten,
        "hits": [hit | {"day": hit["day"].isoformat()} for hit in now.hits],
        "days_left": 7 - today.weekday(),
        "xp": XP,
        "last_week": last,
        "wins": wins,
    }


def opinion(connection: Connection, player, joined: date, today: date, boss) -> tuple[str, str]:
    """What the mentor says about the fight: a mood and the facts behind it."""
    now = fight(connection, player, joined, monday_of(today))
    facts = (
        f"This week's enemy is {boss.name}: {boss.story} It is made of the player's own excuses."
    )
    if now.beaten:
        return "boss_beaten", f"{facts} They have beaten it this week."
    left = max(1, round(now.left * 100 / now.health))
    days = 7 - today.weekday()
    facts += (
        f" It has {left} percent of its health left. The week ends in {days} day"
        f"{'' if days == 1 else 's'}."
    )
    if not now.hits:
        return "boss_untouched", f"{facts} They have not landed one hit on it."
    return "boss_hurt", f"{facts} They have trained this week and hurt it, but not beaten it."


# The leaderboard


def join(connection: Connection, player_id) -> None:
    """Under a made-up name, because nicknames can say who somebody is."""
    for _ in range(20):
        name = f"{secrets.choice(FIRST.split())} {secrets.choice(SECOND.split())}"
        name += f" {secrets.randbelow(90) + 10}"
        try:
            with connection.transaction():
                connection.execute(
                    "insert into board values (%s, %s) on conflict (player_id) do nothing",
                    [player_id, name],
                )
            return
        except errors.UniqueViolation:
            continue
    raise RuntimeError("no free callsign")


def leave(connection: Connection, player_id) -> None:
    connection.execute("delete from board where player_id = %s", [player_id])


def record(connection: Connection, player, joined: date, today: date) -> None:
    """Keeps this week's damage on the board, for players who are on it."""
    monday = monday_of(today)
    on_it = connection.execute("select 1 from board where player_id = %s", [player.id]).fetchone()
    if on_it:
        connection.execute(
            "insert into board_weeks values (%s, %s, %s) "
            "on conflict (player_id, monday) do update set damage = excluded.damage",
            [player.id, monday, fight(connection, player, joined, monday).damage],
        )


def board(connection: Connection, player, today: date) -> dict:
    """The strongest ten in the player's universe, and the player's own place."""
    rows = connection.execute(
        """
        select board.player_id, callsign, damage, avatar,
          rank() over (order by damage desc) as place
        from board_weeks join board using (player_id) join players on players.id = board.player_id
        where monday = %s and universe = %s and damage > 0
        order by damage desc, callsign
        """,
        [monday_of(today), player.universe],
    ).fetchall()
    mine = connection.execute(
        "select callsign from board where player_id = %s", [player.id]
    ).fetchone()
    shown = [
        {key: row[key] for key in ("callsign", "damage", "avatar", "place")}
        | {"you": row["player_id"] == player.id}
        for row in rows
    ]
    return {
        "callsign": mine and mine["callsign"],
        "top": shown[:BOARD_SIZE],
        "you": next((row for row in shown[BOARD_SIZE:] if row["you"]), None),
    }
