"""Achievement cards: collectible cards for days that were really kept.

Everything is counted again from finished workouts, counted steps and habits, so opening the app
earns nothing. A card is one row that can exist only once, and once unlocked it stays.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from psycopg import Connection
from pydantic import BaseModel, ConfigDict, Field

from levelup import awards, habits, progression, recovery, steps

Line = Literal["consistency", "fitness", "walking", "hydration", "recovery", "quests", "special"]
Rarity = Literal["common", "uncommon", "rare", "epic", "legendary"]


@dataclass(frozen=True)
class Card:
    line: Line
    milestone: int
    title: str
    rarity: Rarity
    xp: int = 0

    @property
    def key(self) -> str:
        return f"{self.line}-{self.milestone}"

    @property
    def number(self) -> int:
        """Printed on the card. Card 7 is the seven-day streak."""
        return SERIES[self.line] + self.milestone


SERIES: dict[Line, int] = {
    "consistency": 0,
    "fitness": 100,
    "walking": 200,
    "hydration": 300,
    "recovery": 400,
    "special": 500,
    "quests": 600,
}
CARDS = [
    Card("consistency", 1, "First Mission", "common"),
    Card("consistency", 3, "Consistency Activated", "common"),
    Card("consistency", 5, "Five-Day Warrior", "uncommon"),
    Card("consistency", 7, "Week One Conquered", "rare", 50),
    Card("consistency", 14, "Discipline Unlocked", "rare", 100),
    Card("consistency", 30, "Elite Discipline", "epic", 200),
    Card("consistency", 50, "Legendary", "legendary", 300),
    Card("consistency", 100, "Hall of Fame", "legendary", 500),
    Card("fitness", 3, "Iron Beginner", "uncommon"),
    Card("fitness", 10, "Strength Awakened", "rare"),
    Card("fitness", 30, "Unbreakable", "epic"),
    Card("walking", 3, "Trail Finder", "uncommon"),
    Card("walking", 10, "Road Runner", "rare"),
    Card("walking", 30, "World Walker", "epic"),
    Card("hydration", 3, "First Wave", "uncommon"),
    Card("hydration", 10, "Tide Turner", "rare"),
    Card("hydration", 30, "Ocean Heart", "epic"),
    Card("recovery", 3, "Quiet Power", "uncommon"),
    Card("recovery", 10, "Deep Recharge", "rare"),
    Card("recovery", 30, "Moon Guardian", "epic"),
    Card("quests", 3, "Quest Keeper", "uncommon"),
    Card("quests", 10, "Daybreaker", "rare"),
    Card("quests", 30, "Master of Days", "epic"),
    Card("special", 1, "Challenge Accepted", "rare"),
    Card("special", 5, "Challenge Hunter", "epic"),
    Card("special", 15, "Champion of Champions", "legendary"),
]
"""Only the streak pays XP. Workouts, steps and challenges have paid already, and nobody should
gain by a wrong answer on sleep or water."""

RECOVERING = ("sleep", "stretching", "meditation")
CHALLENGES = r"^(boss|comeback|week|month|stepweek|squad-boss)-"
"""The reasons in bonus_xp that stand for a challenge that was won."""


class Seen(BaseModel):
    model_config = ConfigDict(extra="forbid")
    keys: set[str] = Field(max_length=len(CARDS))


@dataclass(frozen=True)
class Count:
    now: int
    """How far they are today. Only a streak can go back down."""
    reached: list[date]
    """The day on which each number was first reached, so the first entry belongs to 1."""


# Counting


def count(connection: Connection, player) -> dict[Line, Count]:
    first, today = player.joined(), player.today()
    span = [first + timedelta(days=n) for n in range((today - first).days + 1)]
    found = habits.find_all(connection, player, first, today, removed=True)
    trained = {
        row["for_date"]
        for row in connection.execute(
            "select distinct for_date from training where player_id = %s and earned_point",
            [player.id],
        )
    }
    walked = {day.day for day in steps.days(connection, player, first, today) if day.met}

    def kept(*categories: habits.Category) -> set[date]:
        mine = [habit for habit in found if habit.category in categories]
        return {day for day in span if any(habit.done_on(day) for habit in mine)}

    walked |= kept("walking")
    done = trained | walked | kept(*habits.KINDS)
    missed = {
        day
        for day in span
        if day < today
        and (player.trains_on(day) or any(habit.missed_on(day, today) for habit in found))
    }
    return {
        "consistency": streak(span, done, missed - resting(connection, player, first)),
        "fitness": total(trained),
        "walking": total(walked),
        "hydration": total(kept("water")),
        "recovery": total(kept(*RECOVERING)),
        "quests": total(day for day in span if habits.full_day(found, day)),
        "special": total(challenges_won(connection, player)),
    }


def streak(span: list[date], done: set[date], missed: set[date]) -> Count:
    """Days in a row on which something planned was done. Like the training streak, it only ends
    on a planned day with nothing done: days off and rest neither add to it nor break it."""
    run, reached = 0, []
    for day in span:
        if day in done:
            run += 1
            if run > len(reached):
                reached.append(day)
        elif day in missed:
            run = 0
    return Count(run, reached)


def total(days: Iterable[date]) -> Count:
    reached = sorted(days)
    return Count(len(reached), reached)


def resting(connection: Connection, player, first: date) -> set[date]:
    """Days they rested, and days on which the Recovery Lab told them to."""
    before = recovery.WEEK - 1
    book = recovery.days(connection, player, (player.today() - first).days + 1 + before)
    return {
        book[n].day
        for n in range(before, len(book))
        if book[n].rested or recovery.advice_for(recovery.score(book[n - before : n + 1])) == "rest"
    }


def challenges_won(connection: Connection, player) -> list[date]:
    return [
        min(player.day_of(row["created_at"]), player.today())
        for row in connection.execute(
            "select created_at from bonus_xp where player_id = %s and reason ~ %s",
            [player.id, CHALLENGES],
        )
    ]


# Unlocking


def settle(connection: Connection, player, ranks: list[str]) -> None:
    """Unlocks every card that has been earned. Safe to repeat, also at the same moment."""
    have = {row["key"] for row in unlocked(connection, player.id)}
    waiting = [card for card in CARDS if card.key not in have]
    if not waiting:
        return
    counts = count(connection, player)
    earned = [card for card in waiting if len(counts[card.line].reached) >= card.milestone]
    if not earned:
        return
    for card in earned:
        if card.xp:
            awards.pay(connection, player.id, f"card-{card.key}", card.xp)
    xp = progression.current(connection, player, ranks)["xp"]
    for card in earned:
        reached_on = counts[card.line].reached[card.milestone - 1]
        connection.execute(
            "insert into achievements (player_id, line, milestone, reached_on, xp) "
            "values (%s, %s, %s, %s, %s) on conflict do nothing",
            [player.id, card.line, card.milestone, reached_on, xp],
        )


def seen(connection: Connection, player_id, keys: set[str]) -> None:
    connection.execute(
        "update achievements set seen_at = now() where player_id = %s and seen_at is null "
        "and line || '-' || milestone = any(%s)",
        [player_id, list(keys)],
    )


# Showing


def unlocked(connection: Connection, player_id) -> list[dict]:
    return connection.execute(
        "select line || '-' || milestone as key, reached_on, xp, seen_at from achievements "
        "where player_id = %s",
        [player_id],
    ).fetchall()


def as_json(card: Card, row: dict | None) -> dict:
    level = row and progression.level(row["xp"])
    return {
        "key": card.key,
        "line": card.line,
        "milestone": card.milestone,
        "number": card.number,
        "title": card.title,
        "rarity": card.rarity,
        "xp": card.xp,
        "unlocked": level
        and {
            "on": row["reached_on"].isoformat(),
            "level": level["level"],
            "part": (row["xp"] - level["level_from"]) / (level["level_to"] - level["level_from"]),
        },
    }


def fresh(connection: Connection, player_id) -> list[dict]:
    """Cards the player has not watched yet, for every screen."""
    rows = {row["key"]: row for row in unlocked(connection, player_id) if row["seen_at"] is None}
    return [as_json(card, rows[card.key]) for card in CARDS if card.key in rows]


def collection(connection: Connection, player) -> dict:
    rows = {row["key"]: row for row in unlocked(connection, player.id)}
    return {
        "cards": [as_json(card, rows.get(card.key)) for card in CARDS],
        "counts": {line: found.now for line, found in count(connection, player).items()},
    }
