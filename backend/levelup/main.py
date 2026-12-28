import asyncio
import json
import logging
import secrets
import time
from collections.abc import Callable, Generator, Iterator
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date
from functools import lru_cache
from typing import Annotated, Literal
from urllib.request import urlopen
from uuid import UUID

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    Form,
    Header,
    HTTPException,
    Path,
    Request,
    Response,
    UploadFile,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg import Connection
from pydantic import BaseModel, Field, ValidationError

from levelup import (
    accounts,
    achievements,
    awards,
    bosses,
    calls,
    calltools,
    coach,
    comeback,
    developers,
    dreams,
    feedback,
    guests,
    guilds,
    gym,
    habits,
    handsfree,
    journey,
    live,
    memory,
    patterns,
    players,
    promises,
    quests,
    recovery,
    reminders,
    scout,
    stats,
    steps,
    tools,
    training,
    visits,
)
from levelup.accounts import Login, TooManyTries
from levelup.companion import Companion, Reply, step
from levelup.db import get_pool, migrate
from levelup.languages import LANGUAGES, LanguageCode, spoken
from levelup.packs import Pack, load_packs
from levelup.players import Avatar, Buddy, Motivation, NewPlayer, Player, Preferences, UniverseSlug
from levelup.protection import Protected
from levelup.safety import FIXED_MODES, Mode, Reading, read_words, stored_reply
from levelup.sarvam import DICTATE, HEAR_MODEL, READ_PAGES, Sarvam, SarvamError
from levelup.settings import BACKEND_DIR, get_settings
from levelup.student import Student
from levelup.website import Website

log = logging.getLogger(__name__)

SESSION_COOKIE = "levelup_session"
SESSION_SECONDS = 60 * 60 * 24 * 90
AUDIO_TYPES = {"audio/webm", "audio/mp4", "audio/ogg", "audio/wav", "audio/mpeg"}
MAX_AUDIO_BYTES = 2_000_000
PICTURE_TYPES = {"image/jpeg", "image/png"}
MAX_PICTURE_BYTES = 4_000_000
AUDIO_LIFETIME_SECONDS = 120
AWAKE_SECONDS = 600
"""Render's free server sleeps after 15 minutes without a visit, and takes a minute to wake."""
REMIND_SECONDS = 60
HOME = "https://github.com/Neehu-jasmine/Levelup"
"""Push services want to know who is sending. Used where the app has no address."""
WEBSITE = BACKEND_DIR.parent / "frontend" / "out"


async def stay_awake(address: str) -> None:
    while True:
        await asyncio.sleep(AWAKE_SECONDS)
        try:
            await asyncio.to_thread(visit, f"{address}/api/v1/health")
        except OSError as error:
            log.warning("Could not visit %s: %s", address, error)


def visit(address: str) -> None:
    with urlopen(address, timeout=30):
        pass


async def keep_reminding() -> None:
    while True:
        await asyncio.sleep(REMIND_SECONDS)
        try:
            await asyncio.to_thread(reminders.send_due, get_pool(), sender())
        except Exception:  # One bad minute must not silence every later one.
            log.exception("The reminders of this minute were not sent")


def sender() -> str:
    return get_settings().render_external_url or HOME


@asynccontextmanager
async def lifespan(_: FastAPI):
    # The free database can be slow to answer when the server wakes up, so wait longer than usual.
    with get_pool().connection(timeout=60) as connection:
        for name in migrate(connection):
            log.info("Applied %s", name)
    settings = get_settings()
    running = [asyncio.create_task(keep_reminding())]
    if settings.keep_awake and settings.render_external_url:
        running.append(asyncio.create_task(stay_awake(settings.render_external_url)))
    yield
    for task in running:
        task.cancel()


app = FastAPI(title="LEVELUP", lifespan=lifespan)
app.add_middleware(Protected)
waiting_audio: dict[str, tuple[Reply, str, float]] = {}


@app.exception_handler(RequestValidationError)
def explain_bad_input(_: Request, error: RequestValidationError) -> JSONResponse:
    message = error.errors()[0]["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": message}, status_code=422)


def get_connection() -> Iterator[Connection]:
    with get_pool().connection() as connection:
        yield connection


# "function" saves everything before the answer leaves. Otherwise a quick next request, such as the
# promise straight after a new character, can arrive before the player exists.
ConnectionDep = Annotated[Connection, Depends(get_connection, scope="function")]


def current_player(
    session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> Player:
    # Uses its own short connection, because streamed replies don't hold one while they are sent.
    player = None
    if session:
        with get_pool().connection() as connection:
            player = players.find(connection, session)
    if player is None:
        raise HTTPException(401, "Create your character first.")
    return player


PlayerDep = Annotated[Player, Depends(current_player)]


def remember_session(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_SECONDS,
        httponly=True,
        samesite="lax",
        secure=get_settings().secure_cookies,
    )


@lru_cache
def get_companion() -> Companion:
    key = get_settings().sarvam_api_key
    if not key:
        raise HTTPException(503, "SARVAM_API_KEY is missing. Add it to backend/.env and restart.")
    return Companion(Sarvam(key))


CompanionDep = Annotated[Companion, Depends(get_companion)]


def spend_turn(player: PlayerDep) -> None:
    settings = get_settings()
    with get_pool().connection() as connection:
        allowed = players.take_turn(
            connection, player, settings.turns_per_player_per_day, settings.turns_per_day
        )
    if not allowed:
        raise HTTPException(429, "Your mentor has lost their voice for today. Come back tomorrow.")


class Guest(BaseModel):
    universe: UniverseSlug
    language: LanguageCode


class GuestTurn(Guest):
    text: str = Field(min_length=1, max_length=500)


def address_of(request: Request) -> str:
    """Hosts put the visitor's address first in this header. It can be faked, so every limit that
    uses it has another one for all visitors together."""
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "")


AddressDep = Annotated[str, Depends(address_of)]


def spend_guest_turn(address: AddressDep) -> None:
    settings = get_settings()
    with get_pool().connection() as connection:
        allowed = guests.take_turn(
            connection, address, settings.turns_per_guest_per_day, settings.guest_turns_per_day
        )
    if not allowed:
        raise HTTPException(429, "No more free roasts today. Create a character for more.")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/players", status_code=201)
def create_player(
    new: NewPlayer, address: AddressDep, response: Response, connection: ConnectionDep
) -> dict:
    settings = get_settings()
    if not guests.may_join(
        connection,
        address,
        settings.characters_per_address_per_day,
        settings.characters_per_day,
    ):
        raise HTTPException(429, "Too many new characters today. Come back tomorrow.")
    player, token = players.create(connection, new)
    remember_session(response, token)
    return dashboard(player, connection)


@app.get("/api/v1/dashboard")
def dashboard(player: PlayerDep, connection: ConnectionDep) -> dict:
    pack = load_packs()[player.universe]
    reminders.came_back(connection, player)
    guild = guilds.brief(connection, player, players.now())  # First, because it can pay XP.
    mission = players.todays_mission(connection, player)
    today = player.today()
    returning = comeback.overview(connection, player.id, today)
    promise = promises.find(connection, player)
    offer = patterns.notice(connection, player, mission)
    greeting = pack.greeting
    if returning and returning["done"] == 0 and not returning["after_rest"]:
        greeting = pack.comeback.greeting
    if player.motivation == "cheer" and not mission["completed"]:
        greeting = {player.language: reminders.friendly_call(player.language)}
    return {
        "player": player.model_dump(
            exclude={"id", "timezone", "created_at", "training_days", "earlier_days", "limits"},
            mode="json",
        )
        | {
            "training_days": sorted(player.training_days),
            "limits": sorted(player.limits),
            "login": accounts.login_name(connection, player.id),
            "joined": player.joined().isoformat(),
        },
        "progress": players.progress(connection, player),
        "score": players.scoreboard(connection, player),
        "mentor": {
            "name": pack.mentor.name,
            "greeting": greeting[player.language].format(
                name=player.nickname, minutes=mission["minutes"]
            ),
            "offer": offer and {"key": offer.key, "text": offer.said(player.language)},
        },
        "promise": promise and promises.as_json(promise),
        "dreams": dreams.wall(connection, player),
        "mission": mission,
        "journey": journey.overview(connection, player.id, today, player.training_days),
        "gym": training.brief(connection, player),
        "visit": visits.brief(connection, player, players.now()),
        "steps": steps.brief(connection, player),
        "recovery": recovery.brief(connection, player),
        "habits": habits.brief(connection, player),
        "comeback": returning and {**returning, "title": pack.comeback.title},
        "boss": bosses.overview(connection, player, player.joined(), today, pack.boss),
        "challenges": players.current_challenges(connection, player),
        "quests": quests.collection(connection, player, pack.challenges),
        "guild": guild,
        "race": scout.race(connection, player),
        "badges": awards.trophy_room(connection, player.id, pack),
        "cards": achievements.fresh(connection, player.id),
        "ranks": pack.ranks,
    }


@app.post("/api/v1/missions/{mission_id}/start", status_code=204)
def start_mission(mission_id: UUID, player: PlayerDep, connection: ConnectionDep) -> None:
    if not players.start_mission(connection, player, mission_id):
        raise HTTPException(404, "That mission isn't yours.")


class Finish(BaseModel):
    active_seconds: int = Field(ge=0)
    effort: int = Field(ge=1, le=5)
    finished_steps: set[int] = Field(default=set(), max_length=60)
    """Places in the timeline of steps the player worked through for half their time or more."""
    hurt: bool = False
    """Whether they said that something hurt."""


@app.post("/api/v1/missions/{mission_id}/complete")
def complete_mission(
    mission_id: UUID, finish: Finish, player: PlayerDep, connection: ConnectionDep
) -> dict:
    if not players.complete_mission(
        connection,
        player,
        mission_id,
        finish.active_seconds,
        finish.effort,
        finish.finished_steps,
        finish.hurt,
    ):
        raise HTTPException(409, "Start the mission before you finish it.")
    return dashboard(player, connection)


@app.post("/api/v1/missions/{mission_id}/restore")
def restore_mission(mission_id: UUID, player: PlayerDep, connection: ConnectionDep) -> dict:
    """The mission as it was before today's excuses changed it."""
    players.restore_mission(connection, player, mission_id)
    return dashboard(player, connection)


@app.post("/api/v1/journey/review")
def review_journey(player: PlayerDep, connection: ConnectionDep) -> dict:
    if not journey.review(connection, player.id):
        raise HTTPException(409, "Finish the Day 3 workout first.")
    return dashboard(player, connection)


@app.post("/api/v1/rest")
def rest_today(player: PlayerDep, connection: ConnectionDep) -> dict:
    """For somebody who says that something hurts. Nobody may joke or score until tomorrow."""
    players.rest_today(connection, player)
    players.settle(connection, player)
    return dashboard(player, connection)


@app.delete("/api/v1/rest")
def feel_better(player: PlayerDep, connection: ConnectionDep) -> dict:
    players.feel_better(connection, player)
    return dashboard(player, connection)


@app.get("/api/v1/quests")
def quest_board(player: PlayerDep, connection: ConnectionDep) -> dict:
    players.settle(connection, player)
    return quests.board(connection, player, pack_of(player).challenges)


@app.post("/api/v1/quests/seen")
def quests_seen(player: PlayerDep, connection: ConnectionDep) -> dict:
    """The player has watched what they won, so it is not shown again."""
    quests.seen(connection, player.id)
    return dashboard(player, connection)


@app.put("/api/v1/quests/effect")
def wear_effect(new: quests.NewEffect, player: PlayerDep, connection: ConnectionDep) -> dict:
    if not quests.wear(connection, player.id, new.effect):
        raise HTTPException(409, quests.LOCKED)
    return dashboard(player, connection)


@app.get("/api/v1/achievements")
def card_collection(player: PlayerDep, connection: ConnectionDep) -> dict:
    players.settle(connection, player)
    return achievements.collection(connection, player)


@app.post("/api/v1/achievements/seen")
def cards_seen(new: achievements.Seen, player: PlayerDep, connection: ConnectionDep) -> dict:
    """The player has watched these cards being unlocked, so that is not shown again."""
    achievements.seen(connection, player.id, new.keys)
    return dashboard(player, connection)


@app.get("/api/v1/recovery")
def see_recovery(player: PlayerDep, connection: ConnectionDep) -> dict:
    return recovery.overview(connection, player)


@app.put("/api/v1/recovery")
def check_in_with_recovery(
    new: recovery.CheckIn, player: PlayerDep, connection: ConnectionDep
) -> dict:
    """How they slept and feel today. Saying it again replaces it."""
    recovery.save(connection, player, new, players.now())
    players.todays_mission(connection, player)
    players.fit_mission(connection, player)
    players.settle(connection, player)  # Enough sleep keeps a habit.
    return recovery.overview(connection, player)


@app.delete("/api/v1/recovery")
def forget_recovery(player: PlayerDep, connection: ConnectionDep) -> dict:
    recovery.forget(connection, player.id)
    return recovery.overview(connection, player)


@app.post("/api/v1/recovery/mission")
def lighten_mission(player: PlayerDep, connection: ConnectionDep) -> dict:
    if not players.lighten_mission(connection, player):
        raise HTTPException(409, recovery.CHECK_IN_FIRST)
    return dashboard(player, connection)


@app.exception_handler(habits.Refused)
def explain_habit(_: Request, error: habits.Refused) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.status)


@app.get("/api/v1/habits")
def see_habits(player: PlayerDep, connection: ConnectionDep) -> dict:
    return habits.overview(connection, player)


@app.post("/api/v1/habits", status_code=201)
def add_habit(new: habits.NewHabit, player: PlayerDep, connection: ConnectionDep) -> dict:
    habits.add(connection, player, new, players.now())
    return dashboard(player, connection)


@app.get("/api/v1/habits/calendar/{month}")
def habit_calendar(
    month: Annotated[str, Path(pattern=r"^20\d\d-(0[1-9]|1[0-2])$")],
    player: PlayerDep,
    connection: ConnectionDep,
) -> dict:
    return habits.calendar(connection, player, date.fromisoformat(f"{month}-01"))


@app.get("/api/v1/habits/{habit_id}")
def habit_detail(habit_id: UUID, player: PlayerDep, connection: ConnectionDep) -> dict:
    return habits.detail(connection, player, habit_id)


@app.put("/api/v1/habits/{habit_id}")
def change_habit(
    habit_id: UUID, new: habits.Plan, player: PlayerDep, connection: ConnectionDep
) -> dict:
    """The new plan counts from today on."""
    habits.change(connection, player, habit_id, new, players.now())
    players.settle(connection, player)
    return dashboard(player, connection)


@app.delete("/api/v1/habits/{habit_id}")
def remove_habit(habit_id: UUID, player: PlayerDep, connection: ConnectionDep) -> dict:
    habits.remove(connection, player, habit_id)
    return dashboard(player, connection)


@app.put("/api/v1/habits/{habit_id}/log")
def tick_habit(
    habit_id: UUID, new: habits.Tick, player: PlayerDep, connection: ConnectionDep
) -> dict:
    habits.tick(connection, player, habit_id, new, players.now())
    players.settle(connection, player)
    return dashboard(player, connection)


@app.get("/api/v1/comeback")
def welcome_back(player: PlayerDep, connection: ConnectionDep) -> dict:
    mission = players.todays_mission(connection, player)
    return comeback.welcome(connection, player, mission["minutes"])


@app.post("/api/v1/comeback/seen")
def comeback_seen(player: PlayerDep, connection: ConnectionDep) -> dict:
    comeback.seen(connection, player.id, players.now())
    return dashboard(player, connection)


@app.get("/api/v1/gym")
def gym_overview(player: PlayerDep, connection: ConnectionDep) -> dict:
    return training.overview(connection, player, players.now())


@app.put("/api/v1/gym/profile")
def save_fitness_profile(
    new: training.Profile, player: PlayerDep, connection: ConnectionDep
) -> dict:
    """Saves the interview and builds a new plan from it."""
    try:
        training.save_profile(connection, player, new)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    changed = players.change_training_days(connection, player, new.training_days)
    changed = players.change_limits(connection, changed, new.limits)
    training.rebuild_plan(connection, changed)
    return training.overview(connection, changed, players.now())


NO_PLAN = "Answer the fitness questions first."


def with_a_plan(player: PlayerDep, connection: ConnectionDep) -> Player:
    if training.find_plan(connection, player) is None:
        raise HTTPException(409, NO_PLAN)
    return player


LifterDep = Annotated[Player, Depends(with_a_plan)]


@app.put("/api/v1/gym/plan")
def change_plan(new: training.NewPlan, player: LifterDep, connection: ConnectionDep) -> dict:
    try:
        training.change_plan(connection, player, new)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return training.overview(connection, player, players.now())


@app.delete("/api/v1/gym/plan")
def reset_plan(player: LifterDep, connection: ConnectionDep) -> dict:
    """Back to the plan the answers give."""
    training.rebuild_plan(connection, player)
    return training.overview(connection, player, players.now())


@app.get("/api/v1/gym/exercises")
def other_exercises(
    player: LifterDep, connection: ConnectionDep, instead_of: str = "", free: bool = False
) -> list:
    """`free` leaves out whatever needs equipment that is busy now, and unfair swaps."""
    return training.swaps(connection, player, instead_of, players.now() if free else None)


class Stations(BaseModel):
    stations: set[gym.Station]


@app.put("/api/v1/gym/stations")
def save_stations(new: Stations, player: LifterDep, connection: ConnectionDep) -> dict:
    """The equipment at the player's gym. The plan then uses nothing else."""
    training.save_stations(connection, player, new.stations)
    return training.overview(connection, player, players.now())


class Busy(BaseModel):
    busy: bool


@app.put("/api/v1/gym/stations/{station}/busy")
def mark_busy(
    station: gym.Station, new: Busy, player: LifterDep, connection: ConnectionDep
) -> dict:
    training.mark_busy(connection, player, station, new.busy, players.now())
    return training.overview(connection, player, players.now())


class NewWorkout(BaseModel):
    day: str = Field(max_length=20)


@app.post("/api/v1/workouts")
def start_workout(new: NewWorkout, player: LifterDep, connection: ConnectionDep) -> dict:
    if refused := training.start(connection, player, new.day, players.now()):
        raise HTTPException(409, refused)
    return training.overview(connection, player, players.now())


NOT_OPEN = "That workout isn’t open any more."
NOT_UNDER_WAY = "Start the mission first."
SetNumber = Annotated[int, Path(ge=1, le=12)]


@app.put("/api/v1/workouts/{workout_id}/sets/{exercise}/{number}", status_code=204)
def log_set(
    workout_id: UUID,
    exercise: str,
    number: SetNumber,
    done: training.LoggedSet,
    player: PlayerDep,
    connection: ConnectionDep,
) -> None:
    if not training.log_set(connection, player, workout_id, exercise, number, done, players.now()):
        raise HTTPException(409, NOT_OPEN)


@app.delete("/api/v1/workouts/{workout_id}/sets/{exercise}/{number}", status_code=204)
def drop_set(
    workout_id: UUID, exercise: str, number: SetNumber, player: PlayerDep, connection: ConnectionDep
) -> None:
    training.drop_set(connection, player, workout_id, exercise, number)


class Swap(BaseModel):
    old: str
    new: str


@app.post("/api/v1/workouts/{workout_id}/swap")
def swap_exercise(
    workout_id: UUID, change: Swap, player: LifterDep, connection: ConnectionDep
) -> dict:
    try:
        swapped = training.swap(connection, player, workout_id, change.old, change.new)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if not swapped:
        raise HTTPException(409, NOT_OPEN)
    return training.overview(connection, player, players.now())


class WorkoutEnd(BaseModel):
    effort: training.Effort
    hurt: bool = False
    """They stopped because something hurts, so today becomes a rest day."""


@app.post("/api/v1/workouts/{workout_id}/finish")
def finish_workout(
    workout_id: UUID, end: WorkoutEnd, player: PlayerDep, connection: ConnectionDep
) -> dict:
    summary = training.finish(connection, player, workout_id, end.effort, players.now())
    if summary is None:
        if not end.hurt:
            raise HTTPException(409, training.NO_SETS)
        training.abandon(connection, player, workout_id)
    if end.hurt:
        players.rest_today(connection, player)
    players.settle(connection, player)
    return {"summary": summary, "dashboard": dashboard(player, connection)}


@app.delete("/api/v1/workouts/{workout_id}", status_code=204)
def abandon_workout(workout_id: UUID, player: PlayerDep, connection: ConnectionDep) -> None:
    training.abandon(connection, player, workout_id)


def spend_live_turn(player: PlayerDep) -> None:
    settings = get_settings()
    with get_pool().connection() as connection:
        allowed = live.take_turn(
            connection,
            player,
            players.now().date(),
            settings.live_turns_per_player_per_day,
            settings.live_turns_per_day,
        )
    if not allowed:
        raise HTTPException(
            429, "Your mentor has lost their voice for today. Tap your sets instead."
        )


@app.post("/api/v1/workouts/{workout_id}/say", dependencies=[Depends(spend_live_turn)])
def say_in_workout(
    workout_id: UUID, turn: live.LiveTurn, player: PlayerDep, companion: CompanionDep
) -> StreamingResponse:
    """A typed or tapped order for the mentor beside the player."""
    return stream(beside(companion, player, workout_id, turn.exercise, turn.text))


@app.post("/api/v1/workouts/{workout_id}/hear", dependencies=[Depends(spend_live_turn)])
def hear_in_workout(
    workout_id: UUID,
    clip: UploadFile,
    exercise: Annotated[str, Form(max_length=60)],
    player: PlayerDep,
    companion: CompanionDep,
) -> StreamingResponse:
    """A spoken order. Saaras is told the names of today's exercises, so it hears them right."""
    audio, mime = recording(clip)
    with get_pool().connection() as connection:
        now = players.now()
        scene = live.scene_of(connection, player, workout_id, exercise, now)
    names = [one["name"] for one in scene.exercises] if scene else []
    pack = pack_of(player).model_copy(update={"keyterms": names})
    return stream(
        after_hearing(
            companion,
            (audio, mime, player.language, pack),
            lambda text, heard: beside(companion, player, workout_id, exercise, text, heard),
            quietly=True,
        )
    )


def place_of(
    at: Annotated[int, Form(ge=0, le=200)],
    phase: Annotated[Literal["work", "rest", "over"], Form()],
    left: Annotated[int, Form(ge=0, le=3600)],
    running: Annotated[bool, Form()],
) -> handsfree.Place:
    return handsfree.Place(at=at, phase=phase, left=left, running=running)


@app.post("/api/v1/missions/{mission_id}/say", dependencies=[Depends(spend_live_turn)])
def say_in_mission(
    mission_id: UUID, turn: handsfree.Turn, player: PlayerDep, companion: CompanionDep
) -> StreamingResponse:
    """A typed or tapped order during a mission."""
    return stream(leading(companion, player, mission_id, turn, turn.text))


@app.post("/api/v1/missions/{mission_id}/hear", dependencies=[Depends(spend_live_turn)])
def hear_in_mission(
    mission_id: UUID,
    clip: UploadFile,
    place: Annotated[handsfree.Place, Depends(place_of)],
    player: PlayerDep,
    companion: CompanionDep,
) -> StreamingResponse:
    """A spoken order from somebody whose phone is out of reach."""
    audio, mime = recording(clip)
    with get_pool().connection() as connection:
        scene = handsfree.scene_of(connection, player, mission_id, place)
    names = list(dict.fromkeys(one["name"] for one in scene.steps)) if scene else []
    pack = pack_of(player).model_copy(update={"keyterms": names})
    return stream(
        after_hearing(
            companion,
            (audio, mime, player.language, pack),
            lambda text, heard: leading(companion, player, mission_id, place, text, heard),
            quietly=True,
        )
    )


class Answer(BaseModel):
    yes: bool


@app.post("/api/v1/workouts/{workout_id}/answer")
def answer_in_workout(
    workout_id: UUID, answer: Answer, player: PlayerDep, connection: ConnectionDep
) -> dict:
    """The yes and no buttons, for a gym that is too loud."""
    now = players.now()
    scene = live.scene_of(connection, player, workout_id, "", now)
    if scene is None:
        raise HTTPException(409, NOT_OPEN)
    order = live.Order(do="yes" if answer.yes else "no")
    outcome = live.carry_out(connection, player, workout_id, scene, order, now)
    return {
        "action": outcome.action,
        "text": live.spoken(outcome, player, player.language),
        "open": opened(connection, player),
    }


def opened(connection: Connection, player: Player) -> dict | None:
    return training.open_workout(connection, player, coach.instructions(player.language))


@app.get("/api/v1/visits")
def gym_visits(player: PlayerDep, connection: ConnectionDep) -> dict:
    return visits.overview(connection, player, players.now())


@app.post("/api/v1/visits/ticket")
def visit_ticket(player: PlayerDep, connection: ConnectionDep) -> dict:
    """Asked for when the camera opens. The photo has to come back with it, once and soon."""
    return {"ticket": visits.ticket(connection, player, players.now())}


def where(
    latitude: Annotated[float | None, Form()] = None,
    longitude: Annotated[float | None, Form()] = None,
    accuracy: Annotated[float | None, Form()] = None,
) -> visits.Place | None:
    if latitude is None or longitude is None or accuracy is None:
        return None
    try:
        return visits.Place(latitude=latitude, longitude=longitude, accuracy=accuracy)
    except ValidationError as error:
        raise HTTPException(422, "That isn’t a place on Earth.") from error


def photo_of(photo: UploadFile) -> bytes:
    data = photo.file.read(visits.MAX_PHOTO_BYTES + 1)
    if len(data) > visits.MAX_PHOTO_BYTES:
        raise HTTPException(413, "That picture is too big.")
    return data


PlaceDep = Annotated[visits.Place | None, Depends(where)]
PhotoDep = Annotated[bytes, Depends(photo_of)]
TicketForm = Annotated[UUID, Form()]


@app.post("/api/v1/visits", status_code=201)
def check_in(
    photo: PhotoDep,
    ticket: TicketForm,
    place: PlaceDep,
    player: PlayerDep,
    connection: ConnectionDep,
    remember: Annotated[bool, Form()] = False,
) -> dict:
    if training.resting(connection, player):
        raise HTTPException(409, visits.RESTING)
    moment = players.now()
    try:
        visits.check_in(connection, player, ticket, photo, place, remember, moment)
    except visits.Refused as refused:
        raise HTTPException(422, str(refused)) from refused
    return visits.overview(connection, player, moment)


@app.post("/api/v1/visits/{visit_id}/leave")
def check_out(
    visit_id: UUID,
    photo: PhotoDep,
    ticket: TicketForm,
    place: PlaceDep,
    player: PlayerDep,
    connection: ConnectionDep,
) -> dict:
    """Allowed on a rest day too: somebody who got hurt still has to get out."""
    try:
        visit = visits.check_out(connection, player, visit_id, ticket, photo, place, players.now())
    except visits.Refused as refused:
        raise HTTPException(422, str(refused)) from refused
    players.settle(connection, player)
    return {"visit": visit, "dashboard": dashboard(player, connection)}


@app.get("/api/v1/visits/{visit_id}/{end}")
def visit_photo(
    visit_id: UUID, end: Literal["entry", "exit"], player: PlayerDep, connection: ConnectionDep
) -> Response:
    picture = visits.photo(connection, player.id, visit_id, end)
    if picture is None:
        raise HTTPException(404, "That picture isn't yours.")
    headers = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
    return Response(picture, media_type="image/jpeg", headers=headers)


@app.delete("/api/v1/visits/photos")
def forget_visit_photos(player: PlayerDep, connection: ConnectionDep) -> dict:
    visits.forget_photos(connection, player.id)
    return visits.overview(connection, player, players.now())


@app.delete("/api/v1/visits/gym")
def forget_gym_place(player: PlayerDep, connection: ConnectionDep) -> dict:
    visits.forget_gym(connection, player.id)
    return visits.overview(connection, player, players.now())


@app.get("/api/v1/steps")
def step_overview(player: PlayerDep, connection: ConnectionDep) -> dict:
    return steps.overview(connection, player)


@app.put("/api/v1/steps/goal")
def set_step_goal(new: steps.NewGoal, player: PlayerDep, connection: ConnectionDep) -> dict:
    steps.set_goal(connection, player, new.goal)
    return pay_for_steps(connection, player)


@app.put("/api/v1/steps/typed")
def type_steps(new: steps.Count, player: PlayerDep, connection: ConnectionDep) -> dict:
    try:
        steps.type_in(connection, player, new.count, players.now())
    except steps.Refused as reason:
        raise HTTPException(422, str(reason)) from reason
    return steps.overview(connection, player)


@app.post("/api/v1/steps/walk", status_code=201)
def start_walk(player: PlayerDep, connection: ConnectionDep) -> dict:
    return {"id": steps.start_walk(connection, player, players.now())}


@app.post("/api/v1/steps/walk/{walk_id}")
def end_walk(walk_id: UUID, new: steps.Count, player: PlayerDep, connection: ConnectionDep) -> dict:
    try:
        steps.end_walk(connection, player, walk_id, new.count, players.now())
    except steps.Refused as reason:
        raise HTTPException(409, str(reason)) from reason
    return pay_for_steps(connection, player)


@app.delete("/api/v1/steps")
def forget_steps(player: PlayerDep, connection: ConnectionDep) -> dict:
    steps.forget(connection, player.id)
    return steps.overview(connection, player)


def pay_for_steps(connection: Connection, player: Player) -> dict:
    steps.reward(connection, player)
    players.settle(connection, player)
    return steps.overview(connection, player)


@app.post("/api/v1/steps/code", status_code=201)
def phone_code(player: PlayerDep, connection: ConnectionDep) -> dict:
    """A short code that links the Android app to this player."""
    return {"code": steps.new_code(connection, player.id, players.now())}


@app.delete("/api/v1/steps/phone")
def unlink_phone(player: PlayerDep, connection: ConnectionDep) -> dict:
    steps.unlink(connection, player.id)
    return steps.overview(connection, player)


class PhoneCode(BaseModel):
    code: str = Field(min_length=8, max_length=12)


@app.post("/api/v1/phone/link")
def link_phone(new: PhoneCode, connection: ConnectionDep) -> dict:
    """For the Android app: swaps the code for a token that can only send steps."""
    try:
        return {"token": steps.use_code(connection, new.code, players.now())}
    except steps.Refused as reason:
        raise HTTPException(404, str(reason)) from reason


@app.post("/api/v1/phone/steps")
def sync_steps(
    new: steps.Sync,
    key: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    connection: ConnectionDep,
) -> dict:
    """For the Android app: the steps of the last days."""
    player_id = steps.owner(connection, key.credentials)
    player = player_id and players.by_id(connection, player_id)
    if not player:
        raise HTTPException(401, "This phone is no longer linked. Get a new code in LEVELUP.")
    refused = steps.sync(connection, player, new, players.now())
    recovery.sync(connection, player, new.nights, players.now())
    seen = pay_for_steps(connection, player)
    return {key: seen[key] for key in ("count", "goal", "met", "streak")} | {"refused": refused}


@app.get("/api/v1/reminders")
def my_reminders(player: PlayerDep, connection: ConnectionDep) -> dict:
    return reminders.settings_of(connection, player)


@app.put("/api/v1/reminders")
def choose_reminders(new: reminders.Choice, player: PlayerDep, connection: ConnectionDep) -> dict:
    reminders.choose(connection, player, new)
    return reminders.settings_of(connection, player)


@app.put("/api/v1/reminders/device", status_code=204)
def remind_here(device: reminders.Device, player: PlayerDep, connection: ConnectionDep) -> None:
    reminders.add_device(connection, player, device)


@app.post("/api/v1/reminders/device/forget", status_code=204)
def stop_reminding_here(
    device: reminders.Address, player: PlayerDep, connection: ConnectionDep
) -> None:
    reminders.drop_device(connection, player, device.endpoint)


@app.post("/api/v1/reminders/test", status_code=204)
def try_a_reminder(player: PlayerDep) -> None:
    with get_pool().connection() as connection:
        message = reminders.test_message(connection, player)
    if message is None:
        raise HTTPException(429, reminders.ENOUGH_TRIES)
    if not message.devices:
        raise HTTPException(409, reminders.NO_DEVICE)
    if not reminders.send(get_pool(), [message], sender()):
        raise HTTPException(502, "The reminder didn't get through. Try again in a minute.")


@app.get("/api/v1/feedback")
def my_feedback(player: PlayerDep, connection: ConnectionDep) -> list[dict]:
    return feedback.mine(connection, player)


@app.post("/api/v1/feedback", status_code=201)
def send_feedback(
    new: feedback.NewFeedback, player: PlayerDep, connection: ConnectionDep
) -> dict[str, str | None]:
    if not feedback.save(connection, player, new):
        raise HTTPException(429, feedback.ENOUGH)
    return help_for(new.words, player.language)


@app.post("/api/v1/feedback/visitor", status_code=201)
def send_note(
    note: feedback.Note, address: AddressDep, connection: ConnectionDep
) -> dict[str, str | None]:
    """From the end of the main page, where nobody needs a character."""
    if not feedback.save_note(connection, address, note):
        raise HTTPException(429, feedback.ENOUGH)
    return help_for(note.words, note.language)


def help_for(words: str, language: str) -> dict[str, str | None]:
    """Nobody may read feedback for hours, so someone in danger gets the help lines at once."""
    danger = read_words(words)
    return {"help": stored_reply(danger, language) if danger in FIXED_MODES else None}


@app.delete("/api/v1/feedback/{feedback_id}", status_code=204)
def take_feedback_back(feedback_id: UUID, player: PlayerDep, connection: ConnectionDep) -> None:
    feedback.take_back(connection, player, feedback_id)


@app.get("/api/v1/feedback/wall")
def feedback_wall(connection: ConnectionDep) -> list[dict]:
    return feedback.wall(connection)


def only_the_maker(
    given: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
) -> None:
    if not given or not feedback.opens(get_settings().feedback_key, given.credentials):
        raise HTTPException(403, "That key does not open the inbox.")


@app.get("/api/v1/inbox", dependencies=[Depends(only_the_maker)])
def feedback_inbox(response: Response, connection: ConnectionDep) -> list[dict]:
    """Everybody's feedback, for the maker of LEVELUP alone."""
    response.headers["Cache-Control"] = "no-store"
    return feedback.everything(connection)


@app.put("/api/v1/inbox/{feedback_id}", status_code=204, dependencies=[Depends(only_the_maker)])
def show_feedback(feedback_id: UUID, new: feedback.Showing, connection: ConnectionDep) -> None:
    if not feedback.show(connection, feedback_id, new.shown):
        raise HTTPException(409, "Its writer did not agree to show this.")


@app.get("/api/v1/developers")
def developer_photos(response: Response, connection: ConnectionDep) -> list[dict]:
    response.headers["Cache-Control"] = "no-store"
    return developers.with_photos(connection)


@app.get("/api/v1/developers/{developer}/photo")
def developer_photo(
    developer: developers.Developer,
    connection: ConnectionDep,
    sec_fetch_site: Annotated[str, Header()] = "same-origin",
) -> Response:
    """For the main page alone: opened by itself or from another website, there is no photo."""
    picture = developers.photo(connection, developer)
    if picture is None or sec_fetch_site != "same-origin":
        raise HTTPException(404)
    headers = {
        "Cache-Control": "private, no-store",
        "Cross-Origin-Resource-Policy": "same-origin",
        "X-Content-Type-Options": "nosniff",
        "X-Robots-Tag": "noindex, noimageindex",
    }
    return Response(picture, media_type="image/jpeg", headers=headers)


@app.put(
    "/api/v1/developers/{developer}/photo",
    status_code=204,
    dependencies=[Depends(only_the_maker)],
)
def hang_developer_photo(
    developer: developers.Developer, picture: UploadFile, connection: ConnectionDep
) -> None:
    data = picture.file.read(developers.MAX_PICTURE_BYTES + 1)
    if len(data) > developers.MAX_PICTURE_BYTES:
        raise HTTPException(413, "That picture is too big.")
    if not data.startswith(dreams.JPEG_START):
        raise HTTPException(415, "Send a JPEG picture.")
    developers.hang(connection, developer, data)


@app.delete(
    "/api/v1/developers/{developer}/photo",
    status_code=204,
    dependencies=[Depends(only_the_maker)],
)
def take_developer_photo_down(developer: developers.Developer, connection: ConnectionDep) -> None:
    developers.take_down(connection, developer)


@app.get("/api/v1/stats")
def statistics(player: PlayerDep, connection: ConnectionDep) -> dict:
    return stats.overview(connection, player, player.joined(), player.today())


@app.put("/api/v1/players/me")
def change_preferences(new: Preferences, player: PlayerDep, connection: ConnectionDep) -> dict:
    try:
        changed = players.change_preferences(connection, player, new)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return dashboard(changed, connection)


@app.delete("/api/v1/memory", status_code=204)
def forget_everything(player: PlayerDep, connection: ConnectionDep) -> None:
    memory.forget(connection, player.id)
    promises.forget(connection, player.id)
    dreams.forget(connection, player.id)


@app.put("/api/v1/login")
def save_login(login: Login, player: PlayerDep, connection: ConnectionDep) -> dict:
    if not accounts.save_login(connection, player.id, login):
        raise HTTPException(409, "Someone already has that login name. Try another.")
    return dashboard(player, connection)


@app.post("/api/v1/session", status_code=204)
def sign_in(login: Login, response: Response) -> None:
    # Commits a wrong try before refusing it, so tries are really counted.
    try:
        with get_pool().connection() as connection:
            token = accounts.sign_in(connection, login)
    except TooManyTries:
        raise HTTPException(429, "Too many wrong tries. Wait 15 minutes and try again.") from None
    if token is None:
        raise HTTPException(401, "That login name and password don't match.")
    remember_session(response, token)


@app.delete("/api/v1/session", status_code=204)
def sign_out(
    response: Response,
    connection: ConnectionDep,
    session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> None:
    if session:
        accounts.close_session(connection, session)
    response.delete_cookie(SESSION_COOKIE)


class NewAvatar(BaseModel):
    avatar: Avatar


@app.put("/api/v1/players/me/avatar")
def change_avatar(new: NewAvatar, player: PlayerDep, connection: ConnectionDep) -> dict:
    return dashboard(players.change_avatar(connection, player, new.avatar), connection)


class NewBuddy(BaseModel):
    buddy: Buddy


@app.put("/api/v1/players/me/buddy")
def change_buddy(new: NewBuddy, player: PlayerDep, connection: ConnectionDep) -> dict:
    return dashboard(players.change_buddy(connection, player, new.buddy), connection)


class NewMotivation(BaseModel):
    motivation: Motivation


@app.put("/api/v1/players/me/motivation")
def change_motivation(new: NewMotivation, player: PlayerDep, connection: ConnectionDep) -> dict:
    return dashboard(players.change_motivation(connection, player, new.motivation), connection)


@app.delete("/api/v1/players/me", status_code=204)
def delete_player(player: PlayerDep, connection: ConnectionDep, response: Response) -> None:
    players.delete(connection, player)
    response.delete_cookie(SESSION_COOKIE)


@app.get("/api/v1/calls")
def calls_today(player: PlayerDep, connection: ConnectionDep) -> dict:
    """Whether the mentor can be called now, and how often still today."""
    settings = get_settings()
    return {
        "ready": calls.line.works(settings),
        "left": calls.left(connection, player, players.now().date(), settings),
        "minutes": calls.MINUTES,
    }


@app.post("/api/v1/calls", status_code=201)
def start_call(player: PlayerDep, connection: ConnectionDep) -> dict:
    """Counts a call and gives the app what the mentor should know about the player."""
    call_id = calls.begin(connection, player, players.now(), get_settings())
    if call_id is None:
        raise HTTPException(429, "Your mentor has taken enough calls for today. Talk here instead.")
    student = players.as_student(connection, player)
    return {
        "id": call_id,
        "facts": calls.facts(student, pack_of(player), call_id),
        "resting": student.resting,
    }


@app.get("/api/v1/calls/{call_id}/orgs/{org}/workspaces/{workspace}/apps/{app_id}/url")
def call_address(call_id: UUID, org: str, workspace: str, app_id: str, player: PlayerDep) -> dict:
    """Stands where Sarvam's browser kit expects Sarvam, so that no key ever reaches a browser."""
    with get_pool().connection() as connection:
        if not calls.take_address(connection, player, call_id, players.now()):
            raise HTTPException(404, "This call is over. Start a new one.")
    try:
        return calls.address(get_settings())
    except SarvamError as error:
        log.warning("%s", error)
        with get_pool().connection() as connection:
            calls.give_back(connection, call_id)
        raise HTTPException(
            502, "Your mentor didn't pick up. This call wasn't counted, so try again."
        ) from None


@app.post("/api/v1/calls/{call_id}/heard")
def heard_in_call(
    call_id: UUID, heard: calls.Heard, player: PlayerDep, companion: CompanionDep
) -> dict:
    """A second pair of ears: the same check as in every other talk, with help put on the screen."""
    with get_pool().connection() as connection:
        if not calls.may_check(connection, player, call_id, players.now()):
            raise HTTPException(404, "This call is over. Start a new one.")
    reading = companion.read(heard.text)
    if reading.mode is not Mode.COACH and reading.checked:
        with get_pool().connection() as connection:
            players.rest_today(connection, player)
    shown = reading.mode in FIXED_MODES
    return {
        "mode": reading.mode if reading.checked else Mode.COACH,
        "help": stored_reply(reading.mode, player.language) if shown else None,
    }


@app.get("/api/v1/calls/{call_id}/changes")
def changed_in_call(call_id: UUID, player: PlayerDep, connection: ConnectionDep) -> list[dict]:
    """What the mentor changed for the player during this call."""
    changes = calltools.changes(connection, player, call_id)
    if changes is None:
        raise HTTPException(404, "This call is over. Start a new one.")
    return changes


@app.post("/api/v1/call-tools/{name}")
def asked_by_the_agent(
    name: Literal[
        "look_up",
        "start_workout",
        "log_habit",
        "shorten_mission",
        "change_tone",
        "answer_offer",
        "undo",
    ],
    request: calltools.Request,
    connection: ConnectionDep,
) -> dict:
    """For Sarvam's agent, during a live call. The id of the call says whose record it may see."""
    result = calltools.run(connection, name, request, players.now())
    if result is None:
        raise HTTPException(404, "This call is over.")
    return {"result": result}


@app.get("/api/v1/scout")
def scouting(player: PlayerDep, connection: ConnectionDep) -> dict:
    """Whether the Scout can be sent now, and how often still today."""
    settings = get_settings()
    return {
        "ready": scout.line.works(settings),
        "left": scout.left(connection, player, settings),
    }


@app.post("/api/v1/scout", status_code=201)
def send_scout(request: scout.Request, player: PlayerDep) -> dict:
    """Starts a search for a city, or joins one that somebody already started."""
    settings, now = get_settings(), players.now()
    with get_pool().connection() as connection:
        if known := scout.earlier(connection, player, request.city, now):
            return {"id": known}
        search = scout.begin(connection, player, request.city, now, settings)
    if search is None:
        raise HTTPException(429, "The Scout has walked enough for today. Send them again tomorrow.")
    try:
        talk, turn = scout.send(settings, request.city, player.language, player.today())
    except SarvamError as error:
        log.warning("%s", error)
        with get_pool().connection() as connection:
            scout.give_back(connection, search)
        raise HTTPException(502, SCOUT_LOST) from None
    with get_pool().connection() as connection:
        scout.sent(connection, search, talk, turn)
    return {"id": search}


SCOUT_LOST = "The Scout got lost on the way. This search wasn't counted, so try again."


@app.get("/api/v1/scout/{search}")
def scouted(search: UUID, player: PlayerDep) -> dict:
    """What the Scout found, or `found: null` while it is still searching."""
    with get_pool().connection() as connection:
        row = scout.find(connection, search)
    if row is None or row["turn"] is None:
        raise HTTPException(404, "This search is over. Send the Scout again.")
    found = row["found"]
    if found is None:
        try:
            found = scout.look(get_settings(), row["talk"], row["turn"], player.today())
        except SarvamError as error:
            log.warning("%s", error)
            late = players.now() - row["started_at"] > scout.PATIENCE
            if not late and not isinstance(error, scout.Lost):
                return {"found": None}  # A hiccup on the line. The Scout is still out there.
            with get_pool().connection() as connection:
                scout.give_back(connection, search)
            raise HTTPException(502, SCOUT_LOST) from None
        if found is None and players.now() - row["started_at"] > scout.PATIENCE:
            with get_pool().connection() as connection:
                scout.give_back(connection, search)
            raise HTTPException(502, SCOUT_LOST)
        if found is not None:
            with get_pool().connection() as connection:
                scout.keep(connection, search, found)
    return {"found": found}


@app.put("/api/v1/race")
def choose_race(pick: scout.Pick, player: PlayerDep, connection: ConnectionDep) -> dict:
    if not scout.choose(connection, player, pick):
        raise HTTPException(404, "That event isn't on the Scout's list any more.")
    return dashboard(player, connection)


@app.delete("/api/v1/race")
def drop_race(player: PlayerDep, connection: ConnectionDep) -> dict:
    scout.drop(connection, player)
    return dashboard(player, connection)


class TextTurn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class OfferAnswer(BaseModel):
    key: str = Field(max_length=80)
    yes: bool


@app.post("/api/v1/offer")
def answer_offer(new: OfferAnswer, player: PlayerDep, connection: ConnectionDep) -> dict:
    """The yes and no buttons under what the mentor has noticed."""
    box = tools.Toolbox(player, players.now()).open(connection)
    if box.offer and box.offer.key == new.key:
        box.answer_offer(connection, tools.AnswerOffer(yes=new.yes), "", tools.Found())
        players.settle(connection, player)
    return dashboard(player, connection)


class CardWon(BaseModel):
    key: str = Field(max_length=60)


@app.post("/api/v1/companion/achievement", dependencies=[Depends(spend_turn)])
def companion_achievement(
    won: CardWon, player: PlayerDep, companion: CompanionDep
) -> StreamingResponse:
    """The mentor hands over a card that was unlocked and not seen yet."""
    with get_pool().connection() as connection:
        card = tools.card_facts(connection, player, won.key)
        if card is None:
            raise HTTPException(409, "You have seen this card already.")
        student = players.as_student(connection, player)
    return stream(hand_over(companion, player, student, *card))


@app.post("/api/v1/companion/text", dependencies=[Depends(spend_turn)])
def companion_text(turn: TextTurn, player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    return stream(answer(companion, player, turn.text))


@app.post("/api/v1/companion/voice", dependencies=[Depends(spend_turn)])
def companion_voice(
    clip: UploadFile, player: PlayerDep, companion: CompanionDep
) -> StreamingResponse:
    return stream(any_language(companion, player, *recording(clip)))


@app.post("/api/v1/try/text", dependencies=[Depends(spend_guest_turn)])
def try_text(turn: GuestTurn, companion: CompanionDep) -> StreamingResponse:
    """A roast for somebody who has not made a character. Nothing they say is kept."""
    return stream(answer_guest(companion, turn, turn.text))


@app.post("/api/v1/try/voice", dependencies=[Depends(spend_guest_turn)])
def try_voice(
    clip: UploadFile,
    universe: Annotated[UniverseSlug, Form()],
    language: Annotated[LanguageCode, Form()],
    companion: CompanionDep,
) -> StreamingResponse:
    audio, mime = recording(clip)
    guest = Guest(universe=universe, language=language)
    return stream(
        after_hearing(
            companion,
            (audio, mime, language, load_packs()[universe]),
            lambda text, heard: answer_guest(companion, guest, text, heard),
        )
    )


@app.post("/api/v1/try/victory", dependencies=[Depends(spend_guest_turn)])
def try_victory(guest: Guest, companion: CompanionDep) -> StreamingResponse:
    """The mentor admits defeat after the short dare on the front page. It earns nothing, so
    nobody checks that the visitor really marched."""
    return stream(guest_victory(companion, guest))


@app.post("/api/v1/card", dependencies=[Depends(spend_turn)])
def roast_card(turn: TextTurn, player: PlayerDep, companion: CompanionDep) -> dict:
    """The words for a picture the player may share. Nothing is saved or posted here."""
    return card(companion, turn.text, player.language, pack_of(player))


class Translation(TextTurn):
    text: str = Field(min_length=1, max_length=1000)
    to: LanguageCode
    said_in: LanguageCode | None = None
    """The language of that reply, if it isn't the one in the settings."""


@app.post("/api/v1/companion/translate", dependencies=[Depends(spend_turn)])
def translate_reply(ask: Translation, player: PlayerDep, companion: CompanionDep) -> dict:
    """What the mentor just said, for a friend who reads another language. Nothing is saved."""
    said_in = ask.said_in or player.language
    if LANGUAGES[ask.to].code == LANGUAGES[said_in].code:
        raise HTTPException(422, "Your mentor said it in that language already.")
    try:
        line, done = companion.for_a_friend(ask.text, said_in, ask.to)
    except SarvamError as error:
        raise HTTPException(
            502, problem(error, "Your mentor couldn't translate that. Try again.")
        ) from error
    if line is None:
        raise HTTPException(422, "That one doesn't survive translation. Try another language.")
    return {"line": line, "step": done}


@app.post("/api/v1/try/card", dependencies=[Depends(spend_guest_turn)])
def try_card(turn: GuestTurn, companion: CompanionDep) -> dict:
    return card(companion, turn.text, turn.language, load_packs()[turn.universe])


def card(companion: Companion, excuse: str, language: str, pack: Pack) -> dict:
    try:
        line = companion.card(excuse, language, pack)
    except SarvamError as error:
        raise HTTPException(
            502, problem(error, "Your mentor couldn't fit that on a card. Try again.")
        ) from error
    if line is None:
        raise HTTPException(422, "That one stays between you and your mentor.")
    return {"line": line}


@app.post("/api/v1/promise/voice", dependencies=[Depends(spend_turn)])
def hear_promise(clip: UploadFile, player: PlayerDep, companion: CompanionDep) -> dict:
    """What the player said, tidied up for them to confirm. Nothing is saved yet."""
    audio, mime = recording(clip)
    began = time.perf_counter()
    try:
        idea = companion.listen_for_promise(audio, mime, player.language, player.today())
    except SarvamError as error:
        raise HTTPException(
            502, problem(error, "I couldn't hear that. Try again, or type it.")
        ) from error
    if idea is None:
        raise HTTPException(422, "I didn't catch any words. Try again, or type it.")
    return ideas([idea], step("dictated", DICTATE, time.perf_counter() - began))


@app.post("/api/v1/promise/photo", dependencies=[Depends(spend_turn)])
def read_promise(picture: UploadFile, player: PlayerDep, companion: CompanionDep) -> dict:
    """The resolutions on a photographed page. The picture is only held while it is being read."""
    if picture.content_type not in PICTURE_TYPES:
        raise HTTPException(415, "Send a JPEG or PNG picture.")
    page = picture.file.read(MAX_PICTURE_BYTES + 1)
    if len(page) > MAX_PICTURE_BYTES:
        raise HTTPException(413, "That picture is too big. Keep it under 4 MB.")
    began = time.perf_counter()
    try:
        found = companion.read_promises(page, picture.content_type, player.today())
    except SarvamError as error:
        raise HTTPException(
            502, problem(error, "I couldn't read that picture. Try again, or type it.")
        ) from error
    if not found:
        raise HTTPException(422, "I couldn't find a resolution in that picture. Try a closer one.")
    return ideas(found, step("read", READ_PAGES, time.perf_counter() - began))


def ideas(found: list[promises.Idea], work: dict) -> dict:
    return {"ideas": [idea.model_dump(mode="json") for idea in found], "steps": [work]}


@app.put("/api/v1/promise")
def make_promise(
    new: promises.NewPromise, player: PlayerDep, companion: CompanionDep, connection: ConnectionDep
) -> dict:
    if new.by and not player.today() < new.by <= player.today() + promises.FURTHEST:
        raise HTTPException(422, "Pick a date in the next twelve months.")
    try:
        reading, scores = companion.check_promise(new.words)
    except SarvamError as error:
        raise HTTPException(
            502, problem(error, "Your mentor couldn't check that promise. Try again.")
        ) from error
    if reading.mode in FIXED_MODES:
        raise HTTPException(422, stored_reply(reading.mode, player.language))
    if refused := promises.refusal(reading, scores):
        raise HTTPException(422, refused)
    private = scores["about_body"] >= promises.PRIVATE_THRESHOLD
    promises.save(connection, player, new, private)
    return dashboard(
        players.change_training_days(connection, player, new.training_days), connection
    )


@app.delete("/api/v1/promise")
def drop_promise(player: PlayerDep, connection: ConnectionDep) -> dict:
    promises.forget(connection, player.id)
    return dashboard(player, connection)


@app.post("/api/v1/promise/report", dependencies=[Depends(spend_turn)])
def promise_report(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The last seven days beside the promise, in the mentor's voice."""
    with get_pool().connection() as connection:
        student = players.as_student(connection, player)
        if student.promise is None:
            raise HTTPException(409, "Make a promise first.")
        if student.resting:
            raise HTTPException(409, "You're resting today. The report can wait.")
        facts = promises.facts(connection, player, student.promise)
        written = promises.written(connection, player, facts, student.cheer)
    return stream(report(companion, player, student, facts, written))


@app.post("/api/v1/dreams", status_code=201, dependencies=[Depends(spend_turn)])
def pin_dream(
    picture: UploadFile,
    words: Annotated[str, Form()],
    player: PlayerDep,
    companion: CompanionDep,
    connection: ConnectionDep,
    why: Annotated[str, Form()] = "",
) -> dict:
    """Only the words are checked and remembered. No model is ever shown the picture."""
    try:
        new = dreams.NewDream(words=words, why=why)
    except ValidationError as error:
        raise HTTPException(422, "Name your dream in 3 to 80 letters.") from error
    data = picture.file.read(dreams.MAX_PICTURE_BYTES + 1)
    if len(data) > dreams.MAX_PICTURE_BYTES:
        raise HTTPException(413, "That picture is too big.")
    if not data.startswith(dreams.JPEG_START):
        raise HTTPException(415, "Send a JPEG picture.")
    try:
        scores = companion.check_dream(new)
    except SarvamError as error:
        raise HTTPException(
            502, problem(error, "Your mentor couldn't check those words. Try again.")
        ) from error
    if refused := dreams.refusal(new, scores, player.language):
        raise HTTPException(422, refused)
    if full := dreams.room(connection, player.id):
        raise HTTPException(409, full)
    dreams.pin(connection, player, new, data)
    return dashboard(player, connection)


@app.get("/api/v1/dreams/{dream_id}/picture")
def dream_picture(dream_id: UUID, player: PlayerDep, connection: ConnectionDep) -> Response:
    picture = dreams.picture(connection, player.id, dream_id)
    if picture is None:
        raise HTTPException(404, "That picture isn't yours.")
    headers = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
    return Response(picture, media_type="image/jpeg", headers=headers)


@app.delete("/api/v1/dreams/{dream_id}")
def take_dream_down(dream_id: UUID, player: PlayerDep, connection: ConnectionDep) -> dict:
    dreams.take_down(connection, player.id, dream_id)
    return dashboard(player, connection)


@app.get("/api/v1/coach/{line}")
def coach_line(
    line: str, player: PlayerDep, companion: CompanionDep, connection: ConnectionDep
) -> Response:
    """One spoken workout instruction, in the player's language and their mentor's voice."""
    text = coach.words(line, player.universe, player.language) or handsfree.words(
        line, player.language
    )
    if text is None:
        raise HTTPException(404, "There is no such instruction.")
    try:
        audio = companion.coach(connection, pack_of(player), player.language, text)
    except SarvamError as error:
        raise HTTPException(502, "The voice is unavailable.") from error
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/v1/companion/victory", dependencies=[Depends(spend_turn)])
def companion_victory(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The mentor speaks first, once, after a mission was really finished."""
    with get_pool().connection() as connection:
        if not players.celebrate(connection, player):
            raise HTTPException(409, "There is no newly finished mission today.")
        student = players.as_student(connection, player)
        mission = players.todays_mission(connection, player)
    return stream(victory(companion, player, student, mission))


@app.post("/api/v1/companion/gym", dependencies=[Depends(spend_turn)])
def companion_gym(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The mentor's opinion of what the player did, left out or skipped at the gym."""
    with get_pool().connection() as connection:
        verdict = gym_verdict(connection, player)
        student = players.as_student(connection, player)
    return stream(gym_talk(companion, player, student, verdict))


def gym_verdict(connection: Connection, player: Player) -> training.Verdict:
    """A workout done today has the last word. Then today's visit, then the plan."""
    if training.resting(connection, player):
        raise HTTPException(409, training.RESTING)
    plan = training.verdict(connection, player)
    mood, seen = visits.opinion(connection, player, players.now())
    if plan and (mood is None or plan.mood in ("won", "short", "tough")):
        return replace(plan, facts=f"{plan.facts} {seen}".strip())
    if mood is None:
        raise HTTPException(409, NO_PLAN)
    return training.Verdict(mood, seen)


@app.post("/api/v1/companion/boss", dependencies=[Depends(spend_turn)])
def companion_boss(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The mentor comments on this week's fight."""
    with get_pool().connection() as connection:
        if training.resting(connection, player):
            raise HTTPException(409, training.RESTING)
        student = players.as_student(connection, player)
        boss = pack_of(player).boss
        verdict = bosses.opinion(connection, player, player.joined(), player.today(), boss)
    return stream(gym_talk(companion, player, student, training.Verdict(*verdict)))


@app.post("/api/v1/companion/steps", dependencies=[Depends(spend_turn)])
def companion_steps(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The mentor's opinion of today's steps."""
    with get_pool().connection() as connection:
        if training.resting(connection, player):
            raise HTTPException(409, training.RESTING)
        student = players.as_student(connection, player)
        try:
            verdict = steps.opinion(connection, player, players.now())
        except steps.Refused as reason:
            raise HTTPException(409, str(reason)) from reason
    return stream(gym_talk(companion, player, student, training.Verdict(*verdict)))


@app.post("/api/v1/companion/quests", dependencies=[Depends(spend_turn)])
def companion_quests(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The mentor in front of the Quest Board."""
    with get_pool().connection() as connection:
        if training.resting(connection, player):
            raise HTTPException(409, training.RESTING)
        student = players.as_student(connection, player)
        verdict = quests.opinion(connection, player, pack_of(player).challenges)
    return stream(gym_talk(companion, player, student, training.Verdict(*verdict)))


@app.post("/api/v1/companion/recovery", dependencies=[Depends(spend_turn)])
def companion_recovery(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The mentor on how recovered they are. Low recovery is never roasted."""
    with get_pool().connection() as connection:
        if training.resting(connection, player):
            raise HTTPException(409, training.RESTING)
        student = players.as_student(connection, player)
        verdict = recovery.opinion(recovery.today(connection, player))
    if verdict is None:
        raise HTTPException(409, recovery.CHECK_IN_FIRST)
    return stream(gym_talk(companion, player, student, training.Verdict(*verdict)))


@app.get("/api/v1/board")
def leaderboard(player: PlayerDep, connection: ConnectionDep) -> dict:
    return bosses.board(connection, player, player.today())


@app.put("/api/v1/board")
def join_leaderboard(player: PlayerDep, connection: ConnectionDep) -> dict:
    bosses.join(connection, player.id)
    bosses.record(connection, player, player.joined(), player.today())
    return bosses.board(connection, player, player.today())


@app.delete("/api/v1/board")
def leave_leaderboard(player: PlayerDep, connection: ConnectionDep) -> dict:
    bosses.leave(connection, player.id)
    return bosses.board(connection, player, player.today())


def hall(connection: Connection, player: Player) -> dict:
    guilds.settle(connection, player, players.now())
    found = guilds.overview(connection, player, lambda slug: load_packs()[slug].ranks)
    return {"guild": found}


@app.exception_handler(guilds.Refused)
def squad_says_no(_: Request, reason: guilds.Refused) -> JSONResponse:
    return JSONResponse({"detail": str(reason)}, status_code=409)


@app.get("/api/v1/guild")
def guild_hall(player: PlayerDep, connection: ConnectionDep) -> dict:
    return hall(connection, player)


@app.post("/api/v1/guild")
def start_guild(new: guilds.NewGuild, player: PlayerDep, connection: ConnectionDep) -> dict:
    guilds.found(connection, player, new, players.now())
    return hall(connection, player)


@app.put("/api/v1/guild")
def change_guild(new: guilds.Settings, player: PlayerDep, connection: ConnectionDep) -> dict:
    guilds.change(connection, player, new)
    return hall(connection, player)


@app.delete("/api/v1/guild")
def leave_guild(player: PlayerDep, connection: ConnectionDep) -> dict:
    guilds.leave(connection, player)
    return hall(connection, player)


@app.get("/api/v1/guild/invite/{code}")
def see_invite(code: str, _: PlayerDep, connection: ConnectionDep) -> dict:
    return guilds.invite(connection, code)


@app.post("/api/v1/guild/join")
def join_guild(new: guilds.Joining, player: PlayerDep, connection: ConnectionDep) -> dict:
    guilds.join(connection, player, new, players.now())
    return hall(connection, player)


@app.put("/api/v1/guild/shares")
def choose_shares(new: guilds.Shares, player: PlayerDep, connection: ConnectionDep) -> dict:
    """What the other members may see. It counts from this moment, also for the past."""
    guilds.share(connection, player, new)
    return hall(connection, player)


@app.post("/api/v1/guild/code")
def renew_guild_code(player: PlayerDep, connection: ConnectionDep) -> dict:
    guilds.renew_code(connection, player)
    return hall(connection, player)


@app.delete("/api/v1/guild/members/{member}")
def remove_member(member: UUID, player: PlayerDep, connection: ConnectionDep) -> dict:
    guilds.remove(connection, player, member)
    return hall(connection, player)


@app.post("/api/v1/guild/seen")
def guild_wins_seen(player: PlayerDep, connection: ConnectionDep) -> dict:
    guilds.seen(connection, player, players.now())
    return dashboard(player, connection)


@app.post("/api/v1/companion/guild", dependencies=[Depends(spend_turn)])
def companion_guild(player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    """The mentor on how the player pulls their weight. The friends are left alone."""
    with get_pool().connection() as connection:
        if training.resting(connection, player):
            raise HTTPException(409, training.RESTING)
        student = players.as_student(connection, player)
        verdict = guilds.opinion(connection, player)
    return stream(gym_talk(companion, player, student, training.Verdict(*verdict)))


@app.get("/api/v1/companion/audio/{audio_id}")
def companion_audio(audio_id: str, companion: CompanionDep) -> StreamingResponse:
    """Each id works once, so a link cannot be replayed to spend credits."""
    reply, language, expires = waiting_audio.pop(audio_id, (None, None, 0.0))
    if reply is None or expires < time.monotonic():
        raise HTTPException(404, "That audio has already been played or has expired.")
    try:
        chunks = companion.speak(reply, language)
    except SarvamError as error:
        raise HTTPException(502, "The voice is unavailable. Read the caption instead.") from error
    return StreamingResponse(chunks, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


Event = tuple[str, dict]


def pack_of(player: Player) -> Pack:
    return load_packs()[player.universe]


def recording(clip: UploadFile) -> tuple[bytes, str]:
    mime = (clip.content_type or "").split(";")[0]
    if mime not in AUDIO_TYPES:
        raise HTTPException(415, "Send a WebM, MP4, OGG, WAV or MP3 recording.")
    audio = clip.file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "That recording is too long. Keep it under 25 seconds.")
    return audio, mime


def after_hearing(
    companion: Companion,
    clip: tuple[bytes, str, str, Pack],
    then: Callable[[str, dict], Iterator[Event]],
    quietly: bool = False,
) -> Iterator[Event]:
    """`quietly` is for a microphone that stays open: noise without words is not a mistake."""
    began = time.perf_counter()
    try:
        text = companion.hear(*clip)
    except SarvamError as error:
        yield "error", {"message": problem(error, "I couldn't hear that. Try again, or type it.")}
        return
    if not text and quietly:
        yield "action", {"do": "none"}
        return
    if not text:
        yield "error", {"message": "I didn't catch any words. Hold the button and speak again."}
        return
    yield from then(text, step("heard", HEAR_MODEL, time.perf_counter() - began))


def any_language(companion: Companion, player: Player, audio: bytes, mime: str) -> Iterator[Event]:
    """Whoever switches language in the middle of a talk is answered in the new one."""
    began = time.perf_counter()
    try:
        heard = companion.catch(audio, mime, pack_of(player))
    except SarvamError as error:
        yield "error", {"message": problem(error, "I couldn't hear that. Try again, or type it.")}
        return
    if not heard.text:
        yield "error", {"message": "I didn't catch any words. Hold the button and speak again."}
        return
    language = spoken(heard.text, player.language, heard.code, heard.probability)
    done = step("heard", HEAR_MODEL, time.perf_counter() - began, language=language)
    yield from answer(companion, player, heard.text, done, language)


def answer(
    companion: Companion,
    player: Player,
    text: str,
    heard: dict | None = None,
    language: str | None = None,
) -> Iterator[Event]:
    yield "transcript", {"text": text}
    # For this one reply. What they chose in the settings stays.
    language = language or spoken(text, player.language)
    player = player.model_copy(update={"language": language})
    with get_pool().connection() as connection:
        # Also makes today's mission, so the talk has a day to count for.
        student = players.as_student(connection, player)
        box = tools.Toolbox(player, players.now()).open(connection)

    def run(picks: list[tuple[str, str]]) -> tools.Found:
        with get_pool().connection() as connection:
            return box.run(connection, picks, text)

    reply = companion.reply(text, student, pack_of(player), box, run)
    if reply.found and reply.found.action:
        yield "action", reply.found.action
    today = player.today()
    with get_pool().connection() as connection:
        journey.talked(connection, player.id, today)
        if reply.mode is Mode.COACH:
            memory.save(connection, player.id, today, text, reply)
            if reply.twist:
                players.reshape_mission(connection, player, reply.twist)
        elif reply.checked:
            players.rest_today(connection, player)
        players.settle(connection, player)
    yield from deliver(companion, player.language, reply, heard)


def beside(
    companion: Companion,
    player: Player,
    workout_id: UUID,
    exercise: str,
    text: str,
    heard: dict | None = None,
) -> Iterator[Event]:
    """One turn with the mentor during a workout. Safety first, then the order, then the words."""
    now = players.now()
    with get_pool().connection() as connection:
        scene = live.scene_of(connection, player, workout_id, exercise, now)
    if scene is None:
        yield "error", {"message": NOT_OPEN}
        return
    understood: tuple[dict, ...] = ()
    if order := live.plain(text, scene):
        reading = Reading(Mode.COACH)
    else:
        try:
            reading, order, understood = companion.understand(
                text, live.orders(scene, player.language)
            )
        except SarvamError as error:
            yield "error", {"message": problem(error, "Your mentor is lost for words. Try again.")}
            return
    steps = [*([heard] if heard else []), *understood]
    unwell = reading.checked and reading.mode is not Mode.COACH
    if order.do == "noise" and not unwell:
        yield "action", {"do": "none"}
        return
    yield "transcript", {"text": text}
    if unwell or order.do == "chat":
        facts = live.facts(scene, coach.instructions("english"))
        reply = yield from talk_back(companion, player, text, reading, facts, scene.talk, steps)
        if reply and reply.mode is Mode.COACH:
            talk = [*scene.talk, (text, reply.spoken)][-live.REMEMBERED :]
            with get_pool().connection() as connection:
                live.remember(connection, workout_id, talk=talk)
        return
    with get_pool().connection() as connection:
        # Read again and locked: a button may have answered while Sarvam was thinking.
        scene = live.scene_of(connection, player, workout_id, exercise, now)
        if scene is None:
            yield "error", {"message": NOT_OPEN}
            return
        outcome = live.carry_out(connection, player, workout_id, scene, order, now, text)
        workout = opened(connection, player)
    yield "action", {**outcome.action, "open_workout": workout}
    yield from say_fixed(companion, player, outcome, steps)


def leading(
    companion: Companion,
    player: Player,
    mission_id: UUID,
    place: handsfree.Place,
    text: str,
    heard: dict | None = None,
) -> Iterator[Event]:
    """One turn with the mentor during a mission that is done hands-free. Safety first here too."""
    with get_pool().connection() as connection:
        scene = handsfree.scene_of(connection, player, mission_id, place)
    if scene is None:
        yield "error", {"message": NOT_UNDER_WAY}
        return
    understood: tuple[dict, ...] = ()
    if order := handsfree.plain(text, scene):
        reading = Reading(Mode.COACH)
    else:
        try:
            reading, order, understood = companion.understand(
                text, handsfree.orders(scene, player.language)
            )
        except SarvamError as error:
            yield "error", {"message": problem(error, "Your mentor is lost for words. Try again.")}
            return
    if reading.excuse and order.do == "finish":
        # An excuse gets its answer first. Whoever plainly asks to end the workout is let go.
        order = live.NOT_CLEAR
    steps = [*([heard] if heard else []), *understood]
    unwell = reading.checked and reading.mode is not Mode.COACH
    if order.do == "noise" and not unwell:
        yield "action", {"do": "none"}
        return
    yield "transcript", {"text": text}
    if unwell or order.do == "chat":
        facts = handsfree.facts(scene, coach.instructions("english"))
        yield from talk_back(companion, player, text, reading, facts, (), steps)
        return
    outcome = handsfree.carry_out(scene, order)
    yield "action", outcome.action
    yield from say_fixed(companion, player, outcome, steps)


def talk_back(
    companion: Companion,
    player: Player,
    text: str,
    reading: Reading,
    facts: str,
    talk: tuple[tuple[str, str], ...],
    steps: list[dict],
) -> Generator[Event, None, Reply | None]:
    """The mentor's own words, for somebody who gave no order or isn't well."""
    unwell = reading.checked and reading.mode is not Mode.COACH
    if reading.mode in FIXED_MODES:
        line = stored_reply(reading.mode, player.language)
        voice = pack_of(player).voices[player.language].softened()
        reply = Reply(reading.mode, False, line, voice, stored=True)
    else:
        with get_pool().connection() as connection:
            student = players.as_student(connection, player)
        try:
            if not reading.checked:
                raise SarvamError("check that")
            reply = companion.beside(text, student, pack_of(player), reading, facts, talk)
        except SarvamError as error:
            yield "error", {"message": problem(error, "Your mentor is lost for words. Try again.")}
            return None
    yield "action", {"do": "hurt" if unwell else "none"}
    reply = replace(reply, steps=(*steps, *reply.steps))
    yield from deliver(companion, player.language, reply, None)
    return reply


def say_fixed(
    companion: Companion,
    player: Player,
    outcome: live.Outcome,
    steps: list[dict],
) -> Iterator[Event]:
    """The fixed words for an order that was carried out, if there are any."""
    line = live.spoken(outcome, player, player.language)
    if not line:
        return
    voice = pack_of(player).voices[player.language]
    reply = Reply(Mode.COACH, False, line, voice, stored=True)
    yield "audio", {"url": f"/api/v1/companion/audio/{keep_for_playback(reply, player.language)}"}
    yield (
        "reply",
        {"mode": Mode.COACH, "intent": "order", "text": companion.caption(line, player.language)},
    )
    yield "steps", {"steps": [*steps, step("spoke", voice.model, 0)]}
    if player.language != "english":
        yield "english", {"text": live.spoken(outcome, player, "english")}


def answer_guest(
    companion: Companion, guest: Guest, text: str, heard: dict | None = None
) -> Iterator[Event]:
    yield "transcript", {"text": text}
    reply = companion.reply(text, guests.as_student(guest.language), load_packs()[guest.universe])
    yield from deliver(companion, guest.language, reply, heard)


def guest_victory(companion: Companion, guest: Guest) -> Iterator[Event]:
    student = guests.as_student(guest.language)
    reply = companion.celebrate(student, load_packs()[guest.universe], guests.DARE_DONE)
    yield from deliver(companion, guest.language, reply)


def victory(
    companion: Companion, player: Player, student: Student, mission: dict
) -> Iterator[Event]:
    done = f"today's mission, {mission['title']}: {mission['minutes']} minutes of real training"
    reply = companion.celebrate(student, pack_of(player), done)
    yield from deliver(companion, player.language, reply)


def hand_over(
    companion: Companion, player: Player, student: Student, title: str, facts: str
) -> Iterator[Event]:
    yield from deliver(
        companion, player.language, companion.hand_over(student, pack_of(player), title, facts)
    )


def report(
    companion: Companion, player: Player, student: Student, facts: str, written: str | None
) -> Iterator[Event]:
    try:
        reply = companion.report(student, pack_of(player), facts, written)
    except SarvamError as error:
        yield "error", {"message": problem(error, "The report couldn't be written. Try again.")}
        return
    if not written:
        with get_pool().connection() as connection:
            promises.keep_report(connection, player, facts, reply.spoken, student.cheer)
    yield from deliver(companion, player.language, reply)


def gym_talk(
    companion: Companion, player: Player, student: Student, verdict: training.Verdict
) -> Iterator[Event]:
    try:
        reply = companion.on_the_gym(student, pack_of(player), verdict.mood, verdict.facts)
    except SarvamError as error:
        yield "error", {"message": problem(error, "Your mentor is lost for words. Try again.")}
        return
    yield from deliver(companion, player.language, reply)


def deliver(
    companion: Companion, language: str, reply: Reply, heard: dict | None = None
) -> Iterator[Event]:
    # Audio goes out before the caption so the browser can start fetching speech straight away.
    yield "audio", {"url": f"/api/v1/companion/audio/{keep_for_playback(reply, language)}"}
    yield (
        "reply",
        {
            "mode": reply.mode,
            "intent": reply.intent,
            "excuse": reply.excuse,
            "text": companion.caption(reply.spoken, language),
            "stored": reply.stored,
            "twist": reply.twist,
            "dream": reply.dream.id if reply.dream else None,
            "cheer": reply.cheer,
            "language": language,
            "offer": bool(reply.found and reply.found.offer),
        },
    )
    spoke = step("spoke", reply.voice.model, 0)  # The browser times this one.
    yield "steps", {"steps": [*([heard] if heard else []), *reply.steps, spoke]}
    if language != "english" and (meaning := companion.in_english(reply.spoken)):
        yield "english", {"text": meaning}


def keep_for_playback(reply: Reply, language: str) -> str:
    now = time.monotonic()
    for old in [key for key, (_, _, expires) in list(waiting_audio.items()) if expires < now]:
        if unheard := waiting_audio.pop(old, None):
            unheard[0].unheard()
    audio_id = secrets.token_urlsafe(16)
    waiting_audio[audio_id] = (reply, language, now + AUDIO_LIFETIME_SECONDS)
    return audio_id


def problem(error: SarvamError, otherwise: str) -> str:
    return "The voice credits have run out." if error.out_of_credits else otherwise


def stream(events: Iterator[Event]) -> StreamingResponse:
    lines = (
        f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n" for name, data in events
    )
    return StreamingResponse(
        lines, media_type="text/event-stream", headers={"Cache-Control": "no-store"}
    )


# The built website, so one server hosts everything. Added last: routes above win.
if WEBSITE.is_dir():
    app.mount("/", Website(directory=WEBSITE, html=True))
