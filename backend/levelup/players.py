"""Guest players. A random session token lives in a cookie; the database keeps only its hash."""

import hashlib
import secrets
from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, available_timezones

from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from levelup import journey, missions, progression
from levelup.languages import LanguageCode
from levelup.packs import load_packs
from levelup.student import Student

UniverseSlug = Literal["naruto", "avengers", "harry_potter"]
Avatar = Literal["headband", "headphones"]


class NewPlayer(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    universe: UniverseSlug
    avatar: Avatar = "headband"
    nickname: str = Field(min_length=1, max_length=20)
    language: LanguageCode
    roast_level: int = Field(ge=1, le=4)
    goal: missions.Goal
    dream: str = Field(default="", max_length=80)
    """The goal in the player's own words. The mentor quotes it back at them."""
    fitness_level: missions.Level
    session_minutes: Literal[10, 15, 20, 30]
    age_band: Literal["teen", "adult"]
    limits: set[missions.Area] = set()
    timezone: str = "Asia/Kolkata"

    @field_validator("nickname")
    @classmethod
    def plain_name(cls, name: str) -> str:
        # Letters of any script, their vowel signs, digits, spaces and a few marks. The name goes
        # into the mentor's instructions, so nothing that could pass for a new instruction line.
        if not all(c.isalnum() or c in " .'-_" or "\u0900" <= c <= "\u0d7f" for c in name):
            raise ValueError("Use only letters and numbers in your nickname.")
        return name

    @field_validator("dream")
    @classmethod
    def one_plain_line(cls, dream: str) -> str:
        return " ".join(dream.replace("«", " ").replace("»", " ").split())

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, name: str) -> str:
        return name if name in available_timezones() else "Asia/Kolkata"

    @model_validator(mode="after")
    def gentler_for_teens(self) -> "NewPlayer":
        if self.age_band == "teen" and self.roast_level == 4:
            raise ValueError("Final Boss roasts are for players aged 18 and over.")
        return self


class Player(BaseModel):
    id: UUID
    nickname: str
    avatar: Avatar
    universe: UniverseSlug
    language: LanguageCode
    roast_level: int
    goal: missions.Goal
    dream: str
    fitness_level: missions.Level
    session_minutes: int
    age_band: str
    timezone: str
    limits: set[missions.Area]

    def today(self) -> date:
        return now().astimezone(ZoneInfo(self.timezone)).date()


GOALS = {
    "strength": "get stronger",
    "stamina": "build stamina",
    "flexibility": "become more flexible",
    "habit": "exercise regularly",
}


def as_student(connection: Connection, player: Player) -> Student:
    today = player.today()
    row = connection.execute(
        """
        select
          (select max(for_date) from missions
            where player_id = %(id)s and completed_at is not null) as last_trained,
          (select title from missions
            where player_id = %(id)s and for_date = %(today)s and completed_at is null) as waiting,
          exists (select 1 from rest_days
            where player_id = %(id)s and day = %(today)s) as resting
        """,
        {"id": player.id, "today": today},
    ).fetchone()
    since = row["last_trained"]
    return Student(
        nickname=player.nickname,
        language=player.language,
        roast_level=player.roast_level,
        goal=player.dream or GOALS[player.goal],
        days_since_training=(today - since).days if since else 0,
        unfinished_mission=row["waiting"],
        mission_minutes=player.session_minutes,
        resting=row["resting"],
    )


def now() -> datetime:
    return datetime.now(UTC)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create(connection: Connection, new: NewPlayer) -> tuple[Player, str]:
    token = secrets.token_urlsafe(32)
    fields = new.model_dump(exclude={"limits"})
    columns = ", ".join(fields)
    values = ", ".join(f"%({name})s" for name in fields)
    row = connection.execute(
        f"insert into players (session_hash, {columns}) values (%(hash)s, {values}) returning id",
        {**fields, "hash": hash_token(token)},
    ).fetchone()
    for area in sorted(new.limits):
        connection.execute("insert into player_limits values (%s, %s)", [row["id"], area])
    return Player(id=row["id"], **new.model_dump()), token


def find(connection: Connection, token: str) -> Player | None:
    row = connection.execute(
        """
        select players.*, array(select area from player_limits where player_id = players.id) limits
        from players where session_hash = %s
        """,
        [hash_token(token)],
    ).fetchone()
    return Player.model_validate(row) if row else None


def change_avatar(connection: Connection, player: Player, avatar: Avatar) -> Player:
    connection.execute("update players set avatar = %s where id = %s", [avatar, player.id])
    return player.model_copy(update={"avatar": avatar})


def delete(connection: Connection, player: Player) -> None:
    connection.execute("delete from players where id = %s", [player.id])


def todays_mission(connection: Connection, player: Player) -> dict:
    """Today's mission, created the first time anyone asks for it."""
    today = player.today()
    stage = journey.next_day(connection, player.id)
    if stage is None:
        category, steps = missions.build_plan(
            player.goal, player.fitness_level, player.session_minutes, player.limits, today
        )
    else:
        category, steps = journey.build_plan(
            stage, player.fitness_level, player.session_minutes, player.limits
        )
    story = load_packs()[player.universe].missions[category]
    connection.execute(
        """
        insert into missions (player_id, for_date, category, title, briefing, plan, journey_day)
        values (%s, %s, %s, %s, %s, %s, %s) on conflict (player_id, for_date) do nothing
        """,
        [
            player.id,
            today,
            category,
            story.title,
            story.briefing,
            Jsonb(missions.as_json(steps)),
            stage,
        ],
    )
    row = connection.execute(
        """
        select missions.id, category, title, briefing, plan, completed_at, amount
        from missions left join xp_ledger on mission_id = missions.id
        where missions.player_id = %s and for_date = %s
        """,
        [player.id, today],
    ).fetchone()
    return {
        "id": str(row["id"]),
        "category": row["category"],
        "title": row["title"],
        "briefing": row["briefing"],
        "minutes": round(sum(step["seconds"] + step["rest"] for step in row["plan"]) / 60),
        "steps": missions.summarise(row["plan"]),
        "timeline": row["plan"],
        "completed": row["completed_at"] is not None,
        "xp_earned": row["amount"],
    }


def start_mission(connection: Connection, player: Player, mission_id: UUID) -> bool:
    row = connection.execute(
        """
        update missions set started_at = coalesce(started_at, %s)
        where id = %s and player_id = %s returning id
        """,
        [now(), mission_id, player.id],
    ).fetchone()
    return row is not None


def complete_mission(
    connection: Connection,
    player: Player,
    mission_id: UUID,
    active_seconds: int,
    effort: int,
    finished_steps: set[int],
) -> bool:
    """Save a finished mission and pay its XP once. False if it was never started."""
    mission = connection.execute(
        "select plan, started_at, completed_at, journey_day from missions "
        "where id = %s and player_id = %s for update",
        [mission_id, player.id],
    ).fetchone()
    if mission is None or mission["started_at"] is None:
        return False
    if mission["completed_at"]:
        return True

    planned = sum(step["seconds"] + step["rest"] for step in mission["plan"])
    # Nobody can have trained for longer than the time since they pressed start.
    elapsed = int((now() - mission["started_at"]).total_seconds())
    active = max(0, min(active_seconds, elapsed, planned))
    connection.execute(
        "update missions set completed_at = %s, active_seconds = %s, effort = %s, "
        "earned_point = %s where id = %s",
        [now(), active, effort, active * 2 >= planned, mission_id],
    )
    connection.execute(
        "insert into xp_ledger (player_id, mission_id, amount) values (%s, %s, %s)",
        [player.id, mission_id, progression.mission_xp(active, planned)],
    )
    if mission["journey_day"] is not None:
        blocks = journey.finished_blocks(mission["plan"], finished_steps, active)
        journey.reward(connection, player.id, mission["journey_day"], blocks)
    return True


def progress(connection: Connection, player: Player) -> dict:
    row = connection.execute(
        """
        select
          (select coalesce(sum(amount), 0) from xp_ledger where player_id = %(id)s)
            + (select coalesce(sum(amount), 0) from journey_rewards where player_id = %(id)s)
            as xp,
          (select count(*) from missions where player_id = %(id)s and completed_at is not null)
            as missions_completed,
          (select count(*) from (
            select 1 from missions where player_id = %(id)s and earned_point
            group by date_trunc('week', for_date) having count(*) >= %(days)s
          ) as steady) as steady_weeks
        """,
        {"id": player.id, "days": progression.DAYS_IN_A_STEADY_WEEK},
    ).fetchone()
    return row | progression.rank(
        row["xp"], row["steady_weeks"], load_packs()[player.universe].ranks
    )


def rest_today(connection: Connection, player: Player) -> None:
    connection.execute(
        "insert into rest_days values (%s, %s) on conflict do nothing", [player.id, player.today()]
    )


def feel_better(connection: Connection, player: Player) -> None:
    connection.execute(
        "delete from rest_days where player_id = %s and day = %s", [player.id, player.today()]
    )


def scoreboard(connection: Connection, player: Player) -> dict:
    """Finished missions score for the player. Earlier days with no mission and no rest score for
    the rival. Stopping early is a draw. Today is still open, so it only scores for the player."""
    # The first day is worked out here because databases do not know every browser's zone names.
    joined = connection.execute(
        "select created_at from players where id = %s", [player.id]
    ).fetchone()["created_at"]
    row = connection.execute(
        """
        with days as (
          select day::date from generate_series(
            %(first)s::date,
            %(today)s::date, interval '1 day'
          ) as day
        ), judged as (
          select day,
            exists (select 1 from missions where player_id = %(id)s and for_date = day
              and completed_at is not null) as done,
            exists (select 1 from missions where player_id = %(id)s and for_date = day
              and earned_point) as won,
            exists (select 1 from rest_days r where r.player_id = %(id)s and r.day = days.day)
              as rested
          from days
        )
        select
          count(*) filter (where won) as you,
          count(*) filter (where not done and not rested and day < %(today)s) as rival,
          coalesce(bool_or(won) filter (where day = %(today)s), false) as won_today,
          coalesce(bool_or(rested) filter (where day = %(today)s), false) as resting_today
        from judged
        """,
        {
            "id": player.id,
            "first": joined.astimezone(ZoneInfo(player.timezone)).date(),
            "today": player.today(),
        },
    ).fetchone()
    return dict(row)


def take_turn(connection: Connection, player: Player, per_player: int, everyone: int) -> bool:
    """Count one conversation. False when this player, or the app, has used up today."""
    day = now().date()
    total = connection.execute(
        "select coalesce(sum(turns), 0) as turns from daily_turns where day = %s", [day]
    ).fetchone()
    if total["turns"] >= everyone:
        return False
    row = connection.execute(
        """
        insert into daily_turns values (%s, %s, 1)
        on conflict (player_id, day) do update set turns = daily_turns.turns + 1
        where daily_turns.turns < %s
        returning turns
        """,
        [player.id, day, per_player],
    ).fetchone()
    return row is not None
