"""The Guild Hall: a private squad of friends, its shared goals and the enemy it fights together.

The fight is counted again each time from what members really did after they joined, so nothing can
land twice. Members see of each other only what each one chose to share. Rest, injuries, sleep,
recovery, age, dreams, talks and places are never part of it, whatever is chosen.
"""

import secrets
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import cached_property
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from psycopg import Connection, errors
from psycopg.types.json import Jsonb
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from levelup import bosses, progression, steps
from levelup.planned import EARLIER, Earlier, Planned

MOST_MEMBERS = 8
ENOUGH = 2
"""The enemy wakes up for two. One person alone has the weekly boss."""
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 8
HEALTH_PER_DAY = 80
"""Less than a workout takes, so a squad still wins when somebody needs a rest."""
MINUTES_A_WORKOUT = 15
STEP_DAYS = 4
XP = {"boss": 150, "workouts": 60, "minutes": 40, "steps": 40}
LAST_HITS = 12
BOSS = "The Kal Se Kraken"
STORY = "A sea monster with eight arms. Each arm holds a different “I’ll start tomorrow”."

NO_SUCH_CODE = "No squad has this code. Ask your friend to send it again."
FULL = "This squad is full. Eight is the most."
HAVE_ONE = "You’re already in a squad. Leave it first."
NO_SQUAD = "You’re not in a squad yet."
NOT_YOURS = "Only the squad’s leader can do that."
BAD_NAME = "Use 2 to 24 letters or numbers for the squad’s name."

Kind = Literal["boss", "workouts", "minutes", "steps"]


class Refused(Exception):
    pass


def tidy_name(text: str) -> str:
    text = " ".join(text.split())
    # Marks belong to the letters of many Indian scripts.
    fine = all(unicodedata.category(c)[0] in "LMN" or c in " -'’!&.\u200c\u200d" for c in text)
    if not (2 <= len(text) <= 24 and fine and any(c.isalnum() for c in text)):
        raise ValueError(BAD_NAME)
    return text


Name = Annotated[str, Field(max_length=80), AfterValidator(tidy_name)]


class Shares(BaseModel):
    """What the others in the squad may see. There is no default: the player always chooses."""

    model_config = ConfigDict(extra="forbid")
    training: bool
    level: bool
    steps: bool


class NewGuild(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    shares: Shares


class Joining(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(max_length=40)
    shares: Shares


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    pace: int = Field(ge=1, le=6)


@dataclass(frozen=True)
class Member(Planned):
    id: UUID
    member: UUID
    nickname: str
    avatar: str
    universe: str
    timezone: str
    training_days: set[int]
    earlier_days: list[Earlier]
    joined_at: datetime
    share_training: bool
    share_level: bool
    share_steps: bool

    @property
    def joined(self) -> date:
        return self.joined_at.astimezone(ZoneInfo(self.timezone)).date()


class Week:
    """What one squad did together in one week."""

    def __init__(self, connection: Connection, guild: dict, monday: date):
        self.connection, self.guild, self.monday = connection, guild, monday
        self.members = members_of(connection, guild["id"])
        self.won = {
            row["kind"]
            for row in connection.execute(
                "select kind from guild_wins where guild_id = %s and monday = %s",
                [guild["id"], monday],
            )
        }

    @property
    def awake(self) -> bool:
        return len(self.members) >= ENOUGH

    @cached_property
    def hits(self) -> dict[UUID, list[dict]]:
        return {
            one.id: bosses.landed(self.connection, one.id, self.monday, one.joined_at)
            for one in self.members
        }

    def damage_of(self, player_id: UUID) -> int:
        return sum(hit["damage"] for hit in self.hits[player_id])

    @property
    def damage(self) -> int:
        return sum(map(self.damage_of, self.hits))

    @property
    def health(self) -> int:
        """Follows everyone's training days. Rest never changes it, because the others would see
        that somebody is resting."""
        week = [self.monday + timedelta(days=n) for n in range(7)]
        return HEALTH_PER_DAY * sum(
            max(1, min(bosses.MOST_DAYS, sum(
                day >= one.joined and one.trains_on(day) for day in week
            )))
            for one in self.members
        )  # fmt: skip

    @property
    def beaten(self) -> bool:
        return "boss" in self.won or (self.awake and self.damage >= self.health)

    @property
    def left(self) -> int:
        return 0 if self.beaten else self.health - self.damage

    @cached_property
    def trained(self) -> dict[UUID, list[dict]]:
        """Days with a finished workout, one a day the same as for XP, and all active minutes."""
        rows = self.connection.execute(
            """
            select guild_members.player_id, for_date,
              bool_or(earned_point) as finished, sum(active_seconds) as seconds
            from training join guild_members using (player_id)
            where guild_id = %s and completed_at >= joined_at and for_date between %s and %s
            group by 1, 2
            """,
            [self.guild["id"], self.monday, self.monday + timedelta(days=6)],
        ).fetchall()
        return {one.id: [r for r in rows if r["player_id"] == one.id] for one in self.members}

    def days_of(self, player_id: UUID) -> set[date]:
        return {row["for_date"] for row in self.trained[player_id] if row["finished"]}

    @cached_property
    def walked(self) -> dict[UUID, tuple[int, int]]:
        """Counted steps and the daily goal, only of those who share their steps."""
        found = {}
        for one in self.members:
            if one.share_steps:
                week = steps.days(
                    self.connection, one, max(self.monday, one.joined),
                    self.monday + timedelta(days=6),
                )  # fmt: skip
                goal = max((day.goal or 0 for day in week), default=0)
                found[one.id] = sum(day.counted for day in week), goal
        return found

    def goals(self) -> list[dict]:
        many = len(self.members)
        workouts = sum(len(self.days_of(one.id)) for one in self.members)
        seconds = sum(row["seconds"] for rows in self.trained.values() for row in rows)
        asked = self.guild["pace"] * many
        found = [
            ("workouts", workouts, asked),
            ("minutes", int(seconds) // 60, asked * MINUTES_A_WORKOUT),
        ]
        walkers = [walk for walk in self.walked.values() if walk[1]]
        if len(walkers) >= ENOUGH:
            found.append(
                ("steps", sum(w[0] for w in walkers), sum(w[1] for w in walkers) * STEP_DAYS)
            )
        return [
            {
                "kind": kind,
                "done": target if kind in self.won else min(done, target),
                "target": target,
                "complete": kind in self.won or (self.awake and done >= target),
                "xp": XP[kind],
            }
            for kind, done, target in found
        ]


# Coming and going


def of(connection: Connection, player_id: UUID) -> dict | None:
    return connection.execute(
        "select guilds.*, joined_at, seen_at from guilds "
        "join guild_members on guild_id = guilds.id where player_id = %s",
        [player_id],
    ).fetchone()


def members_of(connection: Connection, guild_id: UUID) -> list[Member]:
    rows = connection.execute(
        f"""
        select players.id, member, nickname, avatar, universe, timezone, training_days, joined_at,
          share_training, share_level, share_steps, {EARLIER}
        from guild_members join players on players.id = player_id
        where guild_id = %s order by place
        """,
        [guild_id],
    )
    return [
        Member(**row | {"earlier_days": [Earlier(**one) for one in row["earlier_days"]]})
        for row in rows
    ]


def new_code() -> str:
    return "".join(secrets.choice(LETTERS) for _ in range(CODE_LENGTH))


def found(connection: Connection, player, new: NewGuild, moment: datetime) -> None:
    """Starts a squad with the player as its leader."""
    row = connection.execute(
        "insert into guilds (name, code) values (%s, %s) returning id", [new.name, new_code()]
    ).fetchone()
    enter(connection, player, row["id"], new.shares, moment)


def by_code(connection: Connection, code: str, lock: str = "") -> dict:
    """The squad behind an invite. Nobody can join one that everybody has left."""
    plain = "".join(c for c in code.upper() if c.isalnum())
    row = connection.execute(
        f"select * from guilds where code = %s and exists "
        f"(select 1 from guild_members where guild_id = guilds.id) {lock}",
        [plain],
    ).fetchone()
    if row is None:
        raise Refused(NO_SUCH_CODE)
    return row


def invite(connection: Connection, code: str) -> dict:
    """What somebody sees before they join: no names of members."""
    guild = by_code(connection, code)
    return {
        "name": guild["name"],
        "code": guild["code"],
        "members": len(members_of(connection, guild["id"])),
        "most": MOST_MEMBERS,
    }


def join(connection: Connection, player, new: Joining, moment: datetime) -> None:
    # Locked, so that two people cannot both take the last place.
    guild = by_code(connection, new.code, "for update")
    if len(members_of(connection, guild["id"])) >= MOST_MEMBERS:
        raise Refused(FULL)
    enter(connection, player, guild["id"], new.shares, moment)


def enter(connection: Connection, player, guild_id, shares: Shares, moment: datetime) -> None:
    try:
        with connection.transaction():
            connection.execute(
                "insert into guild_members (player_id, guild_id, joined_at, share_training, "
                "share_level, share_steps, seen_at) values (%s, %s, %s, %s, %s, %s, %s)",
                [player.id, guild_id, moment, shares.training, shares.level, shares.steps, moment],
            )
    except errors.UniqueViolation as reason:
        raise Refused(HAVE_ONE) from reason


def leave(connection: Connection, player) -> None:
    row = connection.execute(
        "delete from guild_members where player_id = %s returning guild_id", [player.id]
    ).fetchone()
    if row:
        connection.execute(
            "delete from guilds where id = %(id)s and not exists "
            "(select 1 from guild_members where guild_id = %(id)s)",
            {"id": row["guild_id"]},
        )


def share(connection: Connection, player, shares: Shares) -> None:
    changed = connection.execute(
        "update guild_members set share_training = %s, share_level = %s, share_steps = %s "
        "where player_id = %s",
        [shares.training, shares.level, shares.steps, player.id],
    )
    if not changed.rowcount:
        raise Refused(NO_SQUAD)


def led_by(connection: Connection, player) -> dict:
    guild = of(connection, player.id)
    if guild is None:
        raise Refused(NO_SQUAD)
    if members_of(connection, guild["id"])[0].id != player.id:
        raise Refused(NOT_YOURS)
    return guild


def change(connection: Connection, player, new: Settings) -> None:
    guild = led_by(connection, player)
    connection.execute(
        "update guilds set name = %s, pace = %s where id = %s", [new.name, new.pace, guild["id"]]
    )


def renew_code(connection: Connection, player) -> None:
    """The old invite stops working."""
    guild = led_by(connection, player)
    connection.execute("update guilds set code = %s where id = %s", [new_code(), guild["id"]])


def remove(connection: Connection, player, member: UUID) -> None:
    guild = led_by(connection, player)
    connection.execute(
        "delete from guild_members where member = %s and guild_id = %s and player_id <> %s",
        [member, guild["id"], player.id],
    )
    renew_code(connection, player)


# Winning


def settle(connection: Connection, player, moment: datetime) -> Week | None:
    """Writes down what the squad has won and pays the player for it. Safe to repeat."""
    guild = of(connection, player.id)
    if guild is None:
        return None
    monday = bosses.monday_of(player.today())
    week = Week(connection, guild, monday)
    done = [goal["kind"] for goal in week.goals() if goal["complete"]]
    for kind in (["boss"] if week.beaten else []) + done:
        connection.execute(
            "insert into guild_wins values (%s, %s, %s, %s) on conflict do nothing",
            [guild["id"], monday, kind, moment],
        )
    # Everybody who was in the squad when it won is paid, also those who come back days later.
    # The week and not the squad is in the reason, so changing squads cannot pay twice.
    connection.execute(
        """
        insert into bonus_xp (player_id, reason, amount)
        select %(player)s, 'squad-' || kind || '-' || monday::text, (%(xp)s ->> kind)::int
        from guild_wins where guild_id = %(guild)s and won_at >= %(joined)s
        on conflict do nothing
        """,
        {
            "player": player.id,
            "guild": guild["id"],
            "joined": guild["joined_at"],
            "xp": Jsonb(XP),
        },
    )
    return week


# Seeing


def overview(connection: Connection, player, rank_names: Callable[[str], list[str]]) -> dict | None:
    """The hall as this player may see it."""
    guild = of(connection, player.id)
    if guild is None:
        return None
    today = player.today()
    week = Week(connection, guild, bosses.monday_of(today))
    names = {one.id: one.nickname for one in week.members if one.share_training}
    names[player.id] = player.nickname
    hits = [
        {
            "day": hit["day"].isoformat(),
            "kind": hit["kind"],
            "damage": hit["damage"],
            "who": names.get(one),
            "you": one == player.id,
        }
        for one, landed in week.hits.items()
        for hit in landed
    ]
    hits.sort(key=lambda hit: hit["day"], reverse=True)
    wins = connection.execute(
        "select count(*) as n from guild_wins where guild_id = %s and kind = 'boss'",
        [guild["id"]],
    ).fetchone()["n"]
    mine = next(one for one in week.members if one.id == player.id)
    return {
        "name": guild["name"],
        "code": guild["code"],
        "pace": guild["pace"],
        "leader": week.members[0].id == player.id,
        "most": MOST_MEMBERS,
        "shares": {
            "training": mine.share_training,
            "level": mine.share_level,
            "steps": mine.share_steps,
        },
        "boss": boss(week, today) | {"hits": hits[:LAST_HITS], "wins": wins},
        "goals": week.goals(),
        "members": [
            shown(connection, week, one, one.id == player.id, rank_names(one.universe))
            for one in week.members
        ],
    }


def boss(week: Week, today: date) -> dict:
    return {
        "name": BOSS,
        "story": STORY,
        "awake": week.awake,
        "health": week.health,
        "left": week.left,
        "beaten": week.beaten,
        "days_left": 7 - today.weekday(),
        "xp": XP["boss"],
    }


def shown(connection: Connection, week: Week, one: Member, you: bool, ranks: list[str]) -> dict:
    """One member, with null for everything they keep to themselves."""
    training = level = walk = None
    if one.share_training or you:
        days = week.days_of(one.id)
        training = {
            "points": week.damage_of(one.id),
            "days": [week.monday + timedelta(days=n) in days for n in range(7)],
        }
    if one.share_level or you:
        now = progression.current(connection, one, ranks)
        level = {"level": now["level"], "rank": now["rank"]}
    if one.share_steps:
        walk = week.walked[one.id][0]
    return {
        "id": str(one.member),
        "nickname": one.nickname,
        "avatar": one.avatar,
        "universe": one.universe,
        "you": you,
        "leader": one is week.members[0],
        "training": training,
        "level": level,
        "steps": walk,
    }


def brief(connection: Connection, player, moment: datetime) -> dict | None:
    """For the home screen, with the wins that the player has not been shown yet."""
    week = settle(connection, player, moment)
    if week is None:
        return None
    guild = week.guild
    won = connection.execute(
        "select kind from guild_wins where guild_id = %s and won_at >= %s and won_at > %s "
        "order by won_at, kind",
        [guild["id"], guild["joined_at"], guild["seen_at"]],
    ).fetchall()
    return {
        "name": guild["name"],
        "members": len(week.members),
        "boss": boss(week, player.today()),
        "won": [{"kind": row["kind"], "xp": XP[row["kind"]]} for row in won],
    }


def seen(connection: Connection, player, moment: datetime) -> None:
    connection.execute(
        "update guild_members set seen_at = greatest(seen_at, %s) where player_id = %s",
        [moment, player.id],
    )


def opinion(connection: Connection, player) -> tuple[str, str]:
    """A mood and the facts for the mentor. Friends stay out of it: only the player is talked
    about, and names that other people typed never reach the model."""
    guild = of(connection, player.id)
    if guild is None:
        raise Refused(NO_SQUAD)
    today = player.today()
    week = Week(connection, guild, bosses.monday_of(today))
    if not week.awake:
        return "squad_alone", "The player's squad has one member: the player."
    mine, all_of_it = week.damage_of(player.id), week.damage
    facts = f"The player's own damage to the sea monster this week: {mine}."
    if mine:
        fair = all_of_it / len(week.members)
        facts += (
            " That is more than a fair share."
            if mine > fair
            else " That is less than a fair share, and friends did more."
            if mine < fair
            else " That is exactly a fair share."
        )
    if week.beaten:
        return "squad_won", f"{facts} The squad has beaten it this week."
    days = 7 - today.weekday()
    facts += f" The monster is still alive, and the days left are {days}."
    if not mine:
        return "squad_quiet", facts
    return ("squad_carried" if mine < fair else "squad_carrying"), facts
