import json
import logging
import secrets
import time
from collections.abc import Iterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from psycopg import Connection
from pydantic import BaseModel, Field

from levelup import journey, players
from levelup.companion import Companion, Reply
from levelup.db import get_pool, migrate
from levelup.packs import Pack, load_packs
from levelup.players import Avatar, NewPlayer, Player
from levelup.safety import Mode
from levelup.sarvam import Sarvam, SarvamError
from levelup.settings import BACKEND_DIR, get_settings

log = logging.getLogger(__name__)

SESSION_COOKIE = "levelup_session"
SESSION_SECONDS = 60 * 60 * 24 * 90
AUDIO_TYPES = {"audio/webm", "audio/mp4", "audio/ogg", "audio/wav", "audio/mpeg"}
MAX_AUDIO_BYTES = 2_000_000
AUDIO_LIFETIME_SECONDS = 120
WEBSITE = BACKEND_DIR.parent / "frontend" / "out"


@asynccontextmanager
async def lifespan(_: FastAPI):
    with get_pool().connection() as connection:
        for name in migrate(connection):
            log.info("Applied %s", name)
    yield


app = FastAPI(title="LEVELUP", lifespan=lifespan)
waiting_audio: dict[str, tuple[Reply, Player, float]] = {}


@app.exception_handler(RequestValidationError)
def explain_bad_input(_: Request, error: RequestValidationError) -> JSONResponse:
    message = error.errors()[0]["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": message}, status_code=422)


def get_connection() -> Iterator[Connection]:
    with get_pool().connection() as connection:
        yield connection


ConnectionDep = Annotated[Connection, Depends(get_connection)]


def current_player(
    session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> Player:
    # Uses its own short connection: ConnectionDep stays open until a streamed reply has finished.
    player = None
    if session:
        with get_pool().connection() as connection:
            player = players.find(connection, session)
    if player is None:
        raise HTTPException(401, "Create your character first.")
    return player


PlayerDep = Annotated[Player, Depends(current_player)]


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


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/players", status_code=201)
def create_player(new: NewPlayer, response: Response, connection: ConnectionDep) -> dict:
    player, token = players.create(connection, new)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_SECONDS,
        httponly=True,
        samesite="lax",
        secure=get_settings().secure_cookies,
    )
    return dashboard(player, connection)


@app.get("/api/v1/dashboard")
def dashboard(player: PlayerDep, connection: ConnectionDep) -> dict:
    pack = load_packs()[player.universe]
    mission = players.todays_mission(connection, player)
    return {
        "player": player.model_dump(
            include={"nickname", "avatar", "universe", "language", "roast_level"}, mode="json"
        ),
        "progress": players.progress(connection, player),
        "score": players.scoreboard(connection, player),
        "mentor": {
            "name": pack.mentor.name,
            "greeting": pack.greeting[player.language].format(name=player.nickname),
        },
        "mission": mission,
        "journey": journey.overview(connection, player.id, player.today()),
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


@app.post("/api/v1/missions/{mission_id}/complete")
def complete_mission(
    mission_id: UUID, finish: Finish, player: PlayerDep, connection: ConnectionDep
) -> dict:
    if not players.complete_mission(
        connection, player, mission_id, finish.active_seconds, finish.effort, finish.finished_steps
    ):
        raise HTTPException(409, "Start the mission before you finish it.")
    return dashboard(player, connection)


@app.post("/api/v1/journey/review")
def review_journey(player: PlayerDep, connection: ConnectionDep) -> dict:
    if not journey.review(connection, player.id):
        raise HTTPException(409, "Finish the Day 3 workout first.")
    return dashboard(player, connection)


@app.delete("/api/v1/rest")
def feel_better(player: PlayerDep, connection: ConnectionDep) -> dict:
    players.feel_better(connection, player)
    return dashboard(player, connection)


class NewAvatar(BaseModel):
    avatar: Avatar


@app.put("/api/v1/players/me/avatar")
def change_avatar(new: NewAvatar, player: PlayerDep, connection: ConnectionDep) -> dict:
    return dashboard(players.change_avatar(connection, player, new.avatar), connection)


@app.delete("/api/v1/players/me", status_code=204)
def delete_player(player: PlayerDep, connection: ConnectionDep, response: Response) -> None:
    players.delete(connection, player)
    response.delete_cookie(SESSION_COOKIE)


class TextTurn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@app.post("/api/v1/companion/text", dependencies=[Depends(spend_turn)])
def companion_text(turn: TextTurn, player: PlayerDep, companion: CompanionDep) -> StreamingResponse:
    return stream(answer(companion, player, turn.text))


@app.post("/api/v1/companion/voice", dependencies=[Depends(spend_turn)])
def companion_voice(
    clip: UploadFile, player: PlayerDep, companion: CompanionDep
) -> StreamingResponse:
    mime = (clip.content_type or "").split(";")[0]
    if mime not in AUDIO_TYPES:
        raise HTTPException(415, "Send a WebM, MP4, OGG, WAV or MP3 recording.")
    audio = clip.file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "That recording is too long. Keep it under 25 seconds.")
    return stream(answer_voice(companion, player, audio, mime))


@app.get("/api/v1/companion/audio/{audio_id}")
def companion_audio(audio_id: str, companion: CompanionDep) -> StreamingResponse:
    """Each id works once, so a link cannot be replayed to spend credits."""
    reply, player, expires = waiting_audio.pop(audio_id, (None, None, 0.0))
    if reply is None or expires < time.monotonic():
        raise HTTPException(404, "That audio has already been played or has expired.")
    try:
        chunks = companion.speak(reply, player.language)
    except SarvamError as error:
        raise HTTPException(502, "The voice is unavailable. Read the caption instead.") from error
    return StreamingResponse(chunks, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


Event = tuple[str, dict]


def pack_of(player: Player) -> Pack:
    return load_packs()[player.universe]


def answer_voice(companion: Companion, player: Player, audio: bytes, mime: str) -> Iterator[Event]:
    try:
        text = companion.hear(audio, mime, player.language, pack_of(player))
    except SarvamError as error:
        yield "error", {"message": problem(error, "I couldn't hear that. Try again, or type it.")}
        return
    if not text:
        yield "error", {"message": "I didn't catch any words. Hold the button and speak again."}
        return
    yield from answer(companion, player, text)


def answer(companion: Companion, player: Player, text: str) -> Iterator[Event]:
    yield "transcript", {"text": text}
    with get_pool().connection() as connection:
        student = players.as_student(connection, player)
    reply = companion.reply(text, student, pack_of(player))
    with get_pool().connection() as connection:
        players.todays_mission(connection, player)  # so the talk has a day to count for
        journey.talked(connection, player.id, player.today())
        if reply.mode is not Mode.COACH:
            players.rest_today(connection, player)
    # Audio goes out before the caption so the browser can start fetching speech straight away.
    yield "audio", {"url": f"/api/v1/companion/audio/{keep_for_playback(reply, player)}"}
    yield (
        "reply",
        {
            "mode": reply.mode,
            "excuse": reply.excuse,
            "text": companion.caption(reply.spoken, player.language),
            "stored": reply.stored,
        },
    )


def keep_for_playback(reply: Reply, player: Player) -> str:
    now = time.monotonic()
    for old in [key for key, (_, _, expires) in list(waiting_audio.items()) if expires < now]:
        waiting_audio.pop(old, None)
    audio_id = secrets.token_urlsafe(16)
    waiting_audio[audio_id] = (reply, player, now + AUDIO_LIFETIME_SECONDS)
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
    app.mount("/", StaticFiles(directory=WEBSITE, html=True))
