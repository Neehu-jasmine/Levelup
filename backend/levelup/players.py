"""Players, their settings, missions and the score against their rival."""

import random
from datetime import UTC, date, datetime, timedelta
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, available_timezones

from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from levelup import (
    accounts,
    achievements,
    awards,
    challenges,
    coach,
    comeback,
    dreams,
    fit,
    guilds,
    habits,
    journey,
    memory,
    missions,
    progression,
    promises,
    recovery,
    scout,
    training,
    visits,
)
from levelup.languages import LanguageCode
from levelup.missions import FEWEST_TRAINING_DAYS, Weekday
from levelup.packs import load_packs
from levelup.student import FINAL_BOSS, Student, one_plain_line

ADULTS_ONLY = "Final Boss roasts are for players aged 18 and over."
UniverseSlug = Literal["naruto", "avengers", "harry_potter"]
Avatar = Literal["headband", "headphones"]
Buddy = Literal["kai", "hana", "aira", "ryo"]
"""Who shows the exercises."""
FIRST_BUDDY: dict[Avatar, Buddy] = {"headband": "kai", "headphones": "hana"}
BORED_AFTER = 3
"""The rival stops scoring after this many missed days in a row, so a return is never hopeless."""


Motivation = Literal["roast", "cheer", "surprise"]
"""How the mentor speaks to somebody who is well. Nobody is teased about pain or a hard time."""
CHEER_AFTER = 2
"""Days away after which Surprise Me stops teasing."""


class Preferences(BaseModel):
    """What a player can change at any time."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    language: LanguageCode
    roast_level: int = Field(ge=1, le=4)
    goal: missions.Goal
    dream: str = Field(default="", max_length=80)
    """The goal in the player's own words. The mentor quotes it back at them."""
    fitness_level: missions.Level
    session_minutes: Literal[10, 15, 20, 30]
    training_days: set[Weekday] = Field(
        default=set(range(7)), min_length=FEWEST_TRAINING_DAYS, validate_default=True
    )
    limits: set[missions.Area] = set()

    @field_validator("dream")
    @classmethod
    def plain_dream(cls, dream: str) -> str:
        return one_plain_line(dream)


class NewPlayer(Preferences):
    universe: UniverseSlug
    avatar: Avatar = "headband"
    nickname: str = Field(min_length=1, max_length=20)
    age_band: Literal["teen", "adult"]
    timezone: str = "Asia/Kolkata"

    @field_validator("nickname")
    @classmethod
    def plain_name(cls, name: str) -> str:
        # Letters of any script, their vowel signs, digits, spaces and a few marks. The name goes
        # into the mentor's instructions, so nothing that could pass for a new instruction line.
        if not all(c.isalnum() or c in " .'-_" or "\u0900" <= c <= "\u0d7f" for c in name):
            raise ValueError("Use only letters and numbers in your nickname.")
        return name

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, name: str) -> str:
        return name if name in available_timezones() else "Asia/Kolkata"

    @model_validator(mode="after")
    def gentler_for_teens(self) -> "NewPlayer":
        if self.age_band == "teen" and self.roast_level == FINAL_BOSS:
            raise ValueError(ADULTS_ONLY)
        return self


class Player(BaseModel):
    id: UUID
    nickname: str
    avatar: Avatar
    buddy: Buddy
    universe: UniverseSlug
    language: LanguageCode
    roast_level: int
    motivation: Motivation = "roast"
    goal: missions.Goal
    dream: str
    fitness_level: missions.Level
    session_minutes: int
    age_band: str
    timezone: str
    training_days: set[int]
    limits: set[missions.Area]
    created_at: datetime

    def today(self) -> date:
        return self.day_of(now())

    def joined(self) -> date:
        return self.day_of(self.created_at)

    def day_of(self, moment: datetime) -> date:
        # Worked out here because databases do not know every browser's zone names.
        return moment.astimezone(ZoneInfo(self.timezone)).date()


GOALS = {
    "strength": "get stronger",
    "stamina": "build stamina",
    "flexibility": "become more flexible",
    "habit": "exercise regularly",
}


def as_student(connection: Connection, player: Player) -> Student:
    today = player.today()
    mission = todays_mission(connection, player)
    row = connection.execute(
        """
        select
          (select max(for_date) from training where player_id = %(id)s) as last_trained,
          exists (select 1 from rest_days
            where player_id = %(id)s and day = %(today)s) as resting
        """,
        {"id": player.id, "today": today},
    ).fetchone()
    since = row["last_trained"]
    away = (today - since).days if since else 0
    advice = recovery.today(connection, player).advice
    return Student(
        nickname=player.nickname,
        language=player.language,
        roast_level=player.roast_level,
        goal=player.dream or GOALS[player.goal],
        cheer=cheers(player, away, advice, comeback.active(connection, player.id) is not None),
        days_since_training=away,
        unfinished_mission=None if mission["completed"] else mission["title"],
        mission_minutes=mission["minutes"],
        resting=row["resting"] or advice == "rest",
        memory=memory.recall(connection, player.id, today),
        report=report(connection, player, mission),
        promise=promises.find(connection, player),
        dream=random.choice(dreams.find_all(connection, player) or [None]),
    )


def cheers(player: Player, days_away: int, advice: str | None, returning: bool) -> bool:
    """True when the mentor should cheer instead of tease. Surprise Me cheers for somebody who has
    been away or is worn out, and otherwise nobody knows what comes next."""
    if player.motivation != "surprise":
        return player.motivation == "cheer"
    hard = days_away > CHEER_AFTER or returning or advice in ("easy", "rest")
    return hard or random.random() < 0.5


def report(connection: Connection, player: Player, mission: dict) -> str:
    """Today's plan and the player's record in words, for when they ask their mentor about it."""
    exercises = ", ".join(step["name"] for step in mission["steps"] if step["part"] == "main")
    state = "finished" if mission["completed"] else "not done yet"
    record = progress(connection, player)
    score = scoreboard(connection, player)
    facts = [
        f"Today's mission is {mission['title']}, {mission['minutes']} minutes, {state}. "
        f"Its exercises are {exercises}.",
        f"They have finished {record['missions_completed']} missions and hold the rank "
        f"{record['rank']}. In days won they have {score['you']} and you, their rival, have "
        f"{score['rival']}.",
    ]
    if record["next_rank"]:
        facts.append(f"The next rank is {record['next_rank']['name']}.")
    facts += recovery.facts(recovery.today(connection, player))
    facts += training.facts(connection, player)
    facts.append(visits.facts(connection, player, now()))
    facts.append(scout.facts(connection, player))
    facts.append(habits.facts(connection, player))
    return " ".join(filter(None, facts))


def now() -> datetime:
    return datetime.now(UTC)


def create(connection: Connection, new: NewPlayer) -> tuple[Player, str]:
    fields = new.model_dump(exclude={"limits"}) | {
        "training_days": sorted(new.training_days),
        "buddy": FIRST_BUDDY[new.avatar],
        "created_at": now(),
    }
    columns = ", ".join(fields)
    values = ", ".join(f"%({name})s" for name in fields)
    row = connection.execute(
        f"insert into players ({columns}) values ({values}) returning id", fields
    ).fetchone()
    set_limits(connection, row["id"], new.limits)
    player = Player(
        id=row["id"], **new.model_dump() | {name: fields[name] for name in ("buddy", "created_at")}
    )
    return player, accounts.open_session(connection, player.id)


def set_limits(connection: Connection, player_id: UUID, limits: set[missions.Area]) -> None:
    connection.execute("delete from player_limits where player_id = %s", [player_id])
    for area in sorted(limits):
        connection.execute("insert into player_limits values (%s, %s)", [player_id, area])


def find(connection: Connection, token: str) -> Player | None:
    row = connection.execute(
        """
        select players.*, array(select area from player_limits where player_id = players.id) limits
        from players join sessions on sessions.player_id = players.id where token_hash = %s
        """,
        [accounts.hash_token(token)],
    ).fetchone()
    return Player.model_validate(row) if row else None


def by_id(connection: Connection, player_id: UUID) -> Player | None:
    row = connection.execute(
        "select players.*, array(select area from player_limits where player_id = players.id) "
        "limits from players where id = %s",
        [player_id],
    ).fetchone()
    return Player.model_validate(row) if row else None


def change_preferences(connection: Connection, player: Player, new: Preferences) -> Player:
    if player.age_band == "teen" and new.roast_level == FINAL_BOSS:
        raise ValueError(ADULTS_ONLY)
    fields = new.model_dump(exclude={"limits"}) | {"training_days": sorted(new.training_days)}
    changes = ", ".join(f"{name} = %({name})s" for name in fields)
    connection.execute(
        f"update players set {changes} where id = %(id)s", fields | {"id": player.id}
    )
    set_limits(connection, player.id, new.limits)
    # A mission nobody has started yet is built again from the new answers.
    connection.execute(
        "delete from missions where player_id = %s and for_date = %s and started_at is null",
        [player.id, player.today()],
    )
    return player.model_copy(update=new.model_dump())


def change_training_days(connection: Connection, player: Player, days: set[int]) -> Player:
    connection.execute(
        "update players set training_days = %s where id = %s", [sorted(days), player.id]
    )
    return player.model_copy(update={"training_days": days})


def change_limits(connection: Connection, player: Player, limits: set[missions.Area]) -> Player:
    set_limits(connection, player.id, limits)
    return player.model_copy(update={"limits": limits})


def change_avatar(connection: Connection, player: Player, avatar: Avatar) -> Player:
    connection.execute("update players set avatar = %s where id = %s", [avatar, player.id])
    return player.model_copy(update={"avatar": avatar})


def change_motivation(connection: Connection, player: Player, motivation: Motivation) -> Player:
    connection.execute("update players set motivation = %s where id = %s", [motivation, player.id])
    return player.model_copy(update={"motivation": motivation})


def change_buddy(connection: Connection, player: Player, buddy: Buddy) -> Player:
    connection.execute("update players set buddy = %s where id = %s", [buddy, player.id])
    return player.model_copy(update={"buddy": buddy})


def delete(connection: Connection, player: Player) -> None:
    connection.execute("delete from players where id = %s", [player.id])


def todays_mission(connection: Connection, player: Player) -> dict:
    """Today's mission, created the first time anyone asks for it."""
    today = player.today()
    exists = connection.execute(
        "select 1 from missions where player_id = %s and for_date = %s", [player.id, today]
    ).fetchone()
    if not exists:
        plan_mission(connection, player, today)
        fit_mission(connection, player)
    row = connection.execute(
        """
        select missions.id, category, title, briefing, plan, twists, completed_at, amount, effort,
          for_date, journey_day, comeback_on, earned_point, rung, own_rung, hurt
        from missions left join xp_ledger on mission_id = missions.id
        where missions.player_id = %s and for_date = %s
        """,
        [player.id, today],
    ).fetchone()
    how = coach.instructions(player.language)
    plan = [
        {**step, "how": how[step["name"]], "line": coach.key(step["name"])} for step in row["plan"]
    ]
    return {
        "id": str(row["id"]),
        "category": row["category"],
        "title": row["title"],
        "briefing": row["briefing"],
        "minutes": round(sum(step["seconds"] + step["rest"] for step in row["plan"]) / 60),
        "twists": row["twists"],
        "steps": missions.summarise(plan),
        "timeline": plan,
        "completed": row["completed_at"] is not None,
        "xp_earned": row["amount"],
        "fit": fit.story(connection, player.id, row),
    }


def plan_mission(connection: Connection, player: Player, today: date) -> None:
    level, minutes = player.fitness_level, player.session_minutes
    comeback.begin_if_due(connection, player.id, player.joined(), today, player.training_days)
    returning = comeback.active(connection, player.id)
    if returning:
        level, minutes = comeback.easier(returning["done"], level, minutes)
    stage = journey.next_day(connection, player.id)
    if stage is not None:
        level = journey.level_on(stage, level)
    stretch = stage is None and missions.category_for(player.goal, today) == "mobility"
    rungs = fit.ladder(stretch)
    start, own = fit.usual(level, stretch), fit.usual(player.fitness_level, stretch)
    last = fit.last_mission(connection, player.id, today, stretch, own)
    rung = fit.next_rung(last, start, own, len(rungs) - 1, returning is not None)
    if stage is None:
        category, steps = missions.build_plan(
            player.goal, rungs[rung], minutes, player.limits, today
        )
    else:
        category, steps = journey.build_plan(stage, rungs[rung], minutes, player.limits)
    story = load_packs()[player.universe].missions[category]
    connection.execute(
        """
        insert into missions
          (player_id, for_date, category, title, briefing, plan, journey_day, comeback_on, rung,
           own_rung, eased)
        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        on conflict (player_id, for_date) do nothing
        """,
        [
            player.id,
            today,
            category,
            story.title,
            story.briefing,
            Jsonb(missions.as_json(steps)),
            stage,
            returning and returning["started_on"],
            rung,
            own,
            returning is not None or start < own,
        ],
    )


def reshape_mission(connection: Connection, player: Player, twist: missions.Twist) -> None:
    """Change today's mission so that an excuse stops being true. Each excuse works once."""
    row = connection.execute(
        "select id, plan, rung from missions where player_id = %s and for_date = %s "
        "and completed_at is null and not %s = any(twists) for update",
        [player.id, player.today(), twist],
    ).fetchone()
    if row is None:
        return
    # Stretches are the same for every level, so only the ladder for workouts matters here.
    level = player.fitness_level if row["rung"] is None else missions.LADDER[row["rung"]].level
    plan = missions.reshape(row["plan"], twist, level, player.limits)
    connection.execute(
        "update missions set full_plan = coalesce(full_plan, plan), plan = %s, "
        "twists = twists || %s::text, started_at = null where id = %s",
        [Jsonb(plan), twist, row["id"]],
    )


def lighten_mission(connection: Connection, player: Player) -> bool:
    """Half of today's mission, on a day when they are not fully recovered."""
    if recovery.today(connection, player).advice not in ("easy", "rest"):
        return False
    row = connection.execute(
        "select id, plan from missions where player_id = %s and for_date = %s "
        "and completed_at is null and not 'easy' = any(twists) for update",
        [player.id, player.today()],
    ).fetchone()
    if row:
        connection.execute(
            "update missions set full_plan = coalesce(full_plan, plan), plan = %s, "
            "twists = twists || 'easy'::text, started_at = null where id = %s",
            [Jsonb(missions.lighten(row["plan"])), row["id"]],
        )
    return True


def fit_mission(connection: Connection, player: Player) -> None:
    """Shortens today's mission by itself after a low check-in, and undoes that after a better one.
    Never one that was started, or that the player wanted back in full."""
    row = connection.execute(
        "select id, twists from missions where player_id = %s and for_date = %s "
        "and started_at is null and completed_at is null and not kept_full for update",
        [player.id, player.today()],
    ).fetchone()
    if row is None:
        return
    if lighten_mission(connection, player):
        return
    if row["twists"] == ["easy"]:
        connection.execute(
            "update missions set plan = full_plan, full_plan = null, twists = '{}' where id = %s",
            [row["id"]],
        )


def restore_mission(connection: Connection, player: Player, mission_id: UUID) -> None:
    connection.execute(
        "update missions set plan = full_plan, full_plan = null, twists = '{}', "
        "started_at = null, kept_full = kept_full or 'easy' = any(twists) "
        "where id = %s and player_id = %s and completed_at is null and full_plan is not null",
        [mission_id, player.id],
    )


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
    hurt: bool = False,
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
        "earned_point = %s, hurt = %s where id = %s",
        [now(), active, effort, active * 2 >= planned, hurt, mission_id],
    )
    connection.execute(
        "insert into xp_ledger (player_id, mission_id, amount) values (%s, %s, %s)",
        [player.id, mission_id, progression.mission_xp(active, planned)],
    )
    if mission["journey_day"] is not None:
        blocks = journey.finished_blocks(mission["plan"], finished_steps, active)
        journey.reward(connection, player.id, mission["journey_day"], blocks)
    settle(connection, player)
    return True


def settle(connection: Connection, player: Player) -> None:
    pack = load_packs()[player.universe]
    guilds.settle(connection, player, now())
    habits.settle(connection, player)
    awards.settle(connection, player, player.joined(), player.today(), pack)
    achievements.settle(connection, player, pack.ranks)


def celebrate(connection: Connection, player: Player) -> bool:
    """True once for each finished mission, when the mentor should react to it."""
    row = connection.execute(
        "update missions set celebrated_at = %s where player_id = %s and for_date = %s "
        "and earned_point and celebrated_at is null returning id",
        [now(), player.id, player.today()],
    ).fetchone()
    return row is not None


def current_challenges(connection: Connection, player: Player) -> list[dict]:
    titles = load_packs()[player.universe].challenges
    found = challenges.current(connection, player, player.joined(), player.today())
    return [item.as_json() | {"title": titles[item.kind]} for item in found]


def progress(connection: Connection, player: Player) -> dict:
    return progression.current(connection, player, load_packs()[player.universe].ranks)


def rest_today(connection: Connection, player: Player) -> None:
    connection.execute(
        "insert into rest_days values (%s, %s) on conflict do nothing", [player.id, player.today()]
    )


def feel_better(connection: Connection, player: Player) -> None:
    connection.execute(
        "delete from rest_days where player_id = %s and day = %s", [player.id, player.today()]
    )


def scoreboard(connection: Connection, player: Player) -> dict:
    """Finished missions score for the player. A planned day with no mission and no rest scores for
    the rival, up to three in a row. Stopping early is a draw. Today can only help the player."""
    today = player.today()
    trained = {
        row["for_date"]: row["earned_point"]
        for row in connection.execute(
            "select for_date, bool_or(earned_point) as earned_point from training "
            "where player_id = %s group by for_date",
            [player.id],
        )
    }
    rested = {
        row["day"]
        for row in connection.execute("select day from rest_days where player_id = %s", [player.id])
    }
    rival = missed = 0
    day = player.joined()
    while day < today:
        if day in trained:
            missed = 0
        elif day not in rested and day.weekday() in player.training_days:
            missed += 1
            rival += missed <= BORED_AFTER
        day += timedelta(days=1)
    return {
        "you": sum(trained.values()),
        "rival": rival,
        "won_today": trained.get(today, False),
        "resting_today": today in rested,
        "training_day": today.weekday() in player.training_days,
    }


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
