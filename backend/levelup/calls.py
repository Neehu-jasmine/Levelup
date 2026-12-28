"""Live phone-style calls with the mentor, held by an agent on Sarvam's Voice Agents.

The agent's own rules live in Sarvam's dashboard and are kept in backend/voice_agent.md. Here code
decides who may call, which facts the mentor gets, and what happens when the player says that they
are hurt or in danger.
"""

import logging
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from uuid import UUID

import httpx
from psycopg import Connection
from pydantic import BaseModel, Field

from levelup.packs import Pack
from levelup.prompts import CHEER, ROAST_LEVELS
from levelup.sarvam import SarvamError
from levelup.settings import Settings
from levelup.student import Student, one_plain_line

log = logging.getLogger(__name__)

ADDRESS = "https://apps.sarvam.ai/api/app-runtime/orgs/{org}/workspaces/{workspace}/apps/{app}/url"
MINUTES = 3
"""The agent hangs up after this long too."""
CHECKS = 60
"""Sentences checked in one call. Nobody says more in three minutes."""
ASK_AGAIN = 600
"""Seconds before Sarvam is asked again whether calls work."""
RESTING = (
    "The user told the app today that they are hurt, ill or worn out, so there is no mission. "
    "Follow the Care section from the first word."
)


class Heard(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class Line:
    """Whether Sarvam lets us in, so nobody is shown a button that cannot work."""

    def __init__(self, ask: Callable[[Settings], object] | None = None):
        self._ask = ask
        self._works = False
        self._ask_again = 0.0

    def works(self, settings: Settings) -> bool:
        if not self._works and time.monotonic() >= self._ask_again:
            try:
                (self._ask or address)(settings)
                self._works = True
            except SarvamError as error:
                log.warning("A button is hidden: %s", error)
                self._ask_again = time.monotonic() + ASK_AGAIN
        return self._works


line = Line()


def left(connection: Connection, player, day, settings: Settings) -> int:
    """Calls this player can still make today."""
    row = connection.execute(
        "select count(*) as everyone, count(*) filter (where player_id = %s) as own "
        "from calls where day = %s",
        [player.id, day],
    ).fetchone()
    return max(
        0,
        min(
            settings.calls_per_player_per_day - row["own"], settings.calls_per_day - row["everyone"]
        ),
    )


def begin(connection: Connection, player, now: datetime, settings: Settings) -> UUID | None:
    """Counts a call. None when today's are used up."""
    # One at a time, so two taps at once cannot both take the last call.
    connection.execute("select pg_advisory_xact_lock(hashtext('calls'))")
    if not left(connection, player, now.date(), settings):
        return None
    return connection.execute(
        "insert into calls (player_id, day, started_at) values (%s, %s, %s) returning id",
        [player.id, now.date(), now],
    ).fetchone()["id"]


def take_address(connection: Connection, player, call_id: UUID, now: datetime) -> bool:
    """True once for each call, and only for a minute after it was started."""
    row = connection.execute(
        "update calls set connected_at = %s where id = %s and player_id = %s "
        "and connected_at is null and started_at > %s returning id",
        [now, call_id, player.id, now - timedelta(minutes=1)],
    ).fetchone()
    return row is not None


def give_back(connection: Connection, call_id: UUID) -> None:
    """A call that never reached the mentor costs the player nothing."""
    connection.execute("delete from calls where id = %s", [call_id])


def may_check(connection: Connection, player, call_id: UUID, now: datetime) -> bool:
    row = connection.execute(
        "update calls set checked = checked + 1 where id = %s and player_id = %s "
        "and checked < %s and started_at > %s returning id",
        [call_id, player.id, CHECKS, now - timedelta(minutes=MINUTES + 2)],
    ).fetchone()
    return row is not None


def facts(student: Student, pack: Pack, call_id: UUID) -> dict[str, str]:
    """What the agent is told. The names are the variables of the agent on Sarvam."""
    today = student.report
    if student.days_since_training:
        today += f" Days since they last trained: {student.days_since_training}."
    return {
        # Goes into the agent's requests for the record: see calltools.py. The model never sees it.
        "call_key": str(call_id),
        "player_name": student.nickname,
        "mentor_name": pack.mentor.name,
        "mentor_style": f"{pack.mentor.character} {pack.mentor.humour}",
        "goal": one_plain_line(student.goal),
        "today": RESTING if student.resting else today,
        "roast_style": "No teasing today."
        if student.resting
        else CHEER
        if student.cheer
        else ROAST_LEVELS[student.roast_level],
    }


def address(settings: Settings) -> dict[str, str]:
    """A private address for one call. Our key stays on this server."""
    key = settings.sarvam_agents_key or settings.sarvam_api_key
    if not key:
        raise SarvamError("start the call (no key)")
    try:
        answer = httpx.get(
            ADDRESS.format(
                org=settings.sarvam_agents_org,
                workspace=settings.sarvam_agents_space,
                app=settings.sarvam_agents_app,
            ),
            params={"interaction_type": "call"},
            headers={"X-API-Key": key},
            timeout=15,
        )
        answer.raise_for_status()
        found = answer.json()
        return {"url": found["url"], "reference_id": found["reference_id"]}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as problem:
        # The address and the key must not reach the log, so only the kind of problem does.
        status = getattr(getattr(problem, "response", None), "status_code", "")
        raise SarvamError(f"start the call ({type(problem).__name__} {status})") from None
