import json
import secrets
import time
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from levelup.companion import Companion, Reply, Student
from levelup.languages import LanguageCode
from levelup.packs import Pack, load_packs
from levelup.sarvam import Sarvam, SarvamError
from levelup.settings import get_settings

UniverseSlug = Literal["naruto", "avengers", "harry_potter"]
AUDIO_TYPES = {"audio/webm", "audio/mp4", "audio/ogg", "audio/wav", "audio/mpeg"}
MAX_AUDIO_BYTES = 2_000_000
AUDIO_LIFETIME_SECONDS = 120

app = FastAPI(title="LEVELUP")
waiting_audio: dict[str, tuple[Reply, str, float]] = {}


@lru_cache
def get_companion() -> Companion:
    key = get_settings().sarvam_api_key
    if not key:
        raise HTTPException(503, "SARVAM_API_KEY is missing. Add it to backend/.env and restart.")
    return Companion(Sarvam(key))


CompanionDep = Annotated[Companion, Depends(get_companion)]


class Turn(BaseModel):
    """Who is speaking and to whom. Read from this form until sign-in and profiles exist."""

    universe: UniverseSlug
    language: LanguageCode
    nickname: str = Field(min_length=1, max_length=24, pattern=r"^[\w .'-]+$")
    roast_level: int = Field(default=2, ge=1, le=4)
    broken_promise: str | None = Field(default=None, max_length=200)

    @property
    def pack(self) -> Pack:
        return load_packs()[self.universe]

    @property
    def student(self) -> Student:
        return Student(self.nickname, self.language, self.roast_level, self.broken_promise or None)


class TextTurn(Turn):
    text: str = Field(min_length=1, max_length=500)


class VoiceTurn(Turn):
    model_config = {"extra": "forbid"}

    clip: UploadFile


@app.get("/")
def page() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/universes")
def universes() -> list[dict[str, str]]:
    return [
        {"slug": pack.slug, "name": pack.universe, "mentor": pack.mentor.name}
        for pack in load_packs().values()
    ]


@app.post("/api/v1/companion/text")
def companion_text(turn: TextTurn, companion: CompanionDep) -> StreamingResponse:
    return stream(answer(companion, turn, turn.text))


@app.post("/api/v1/companion/voice")
def companion_voice(
    form: Annotated[VoiceTurn, Form(media_type="multipart/form-data")], companion: CompanionDep
) -> StreamingResponse:
    mime = (form.clip.content_type or "").split(";")[0]
    if mime not in AUDIO_TYPES:
        raise HTTPException(415, "Send a WebM, MP4, OGG, WAV or MP3 recording.")
    audio = form.clip.file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "That recording is too long. Keep it under 25 seconds.")
    return stream(answer_voice(companion, form, audio, mime))


@app.get("/api/v1/companion/audio/{audio_id}")
def companion_audio(audio_id: str, companion: CompanionDep) -> StreamingResponse:
    """Each id works once, so a link cannot be replayed to spend credits."""
    reply, language, expires = waiting_audio.pop(audio_id, (None, "", 0.0))
    if reply is None or expires < time.monotonic():
        raise HTTPException(404, "That audio has already been played or has expired.")
    try:
        chunks = companion.speak(reply, language)
    except SarvamError as error:
        raise HTTPException(502, "The voice is unavailable. Read the caption instead.") from error
    return StreamingResponse(chunks, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


Event = tuple[str, dict]


def answer_voice(companion: Companion, turn: Turn, audio: bytes, mime: str) -> Iterator[Event]:
    try:
        text = companion.hear(audio, mime, turn.language, turn.pack)
    except SarvamError as error:
        yield "error", {"message": problem(error, "I couldn't hear that. Try again, or type it.")}
        return
    if not text:
        yield "error", {"message": "I didn't catch any words. Hold the button and speak again."}
        return
    yield from answer(companion, turn, text)


def answer(companion: Companion, turn: Turn, text: str) -> Iterator[Event]:
    yield "transcript", {"text": text}
    reply = companion.reply(text, turn.student, turn.pack)
    # Audio goes out before the caption so the browser can start fetching speech straight away.
    yield "audio", {"url": f"/api/v1/companion/audio/{keep_for_playback(reply, turn.language)}"}
    yield (
        "reply",
        {
            "mode": reply.mode,
            "excuse": reply.excuse,
            "text": companion.caption(reply.spoken, turn.language),
            "stored": reply.stored,
        },
    )


def keep_for_playback(reply: Reply, language: str) -> str:
    now = time.monotonic()
    for old in [key for key, (_, _, expires) in list(waiting_audio.items()) if expires < now]:
        waiting_audio.pop(old, None)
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
