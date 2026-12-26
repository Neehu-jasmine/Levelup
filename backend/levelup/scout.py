"""The Scout: an agent on Sarvam's Managed Agents that finds real events and places to train.

It is made by scripts/make_scout.py. It searches the web by itself, which takes about half a
minute, so the app starts a search and then asks for the result. Code checks what comes back: a
link must be one of the pages the search really returned, and an event must still be ahead.
"""

import re
import unicodedata
from datetime import date, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID, uuid4

import httpx
from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from levelup.calls import Line
from levelup.sarvam import SarvamError
from levelup.settings import Settings
from levelup.student import one_plain_line

FRESH = timedelta(days=3)
PATIENCE = timedelta(minutes=2)
FURTHEST = timedelta(days=100)
LONGEST = 200
WEB = re.compile(r"https?://[^\s<>\"']{4,490}\Z")


def place_name(words: str) -> str:
    """Letters, spaces and a little punctuation, in any script."""
    words = " ".join(words.split())
    good = all(unicodedata.category(one)[0] in "LM" or one in " .'’-()" for one in words)
    if len(words) < 2 or not good:
        raise ValueError("Write just the name of your city or town.")
    return words


class Lost(SarvamError):
    """This search will never get an answer."""


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: Annotated[str, Field(max_length=60), AfterValidator(place_name)]


class Pick(BaseModel):
    model_config = ConfigDict(extra="forbid")
    search: UUID
    link: str = Field(max_length=500)


# Talking to Sarvam


def ask(settings: Settings, method: str, path: str, body: dict | None = None) -> dict[str, Any]:
    key = settings.sarvam_cowork_key or settings.sarvam_api_key
    if not key:
        raise SarvamError("reach the Scout (no key)")
    try:
        answer = httpx.request(
            method,
            settings.sarvam_cowork_url + path,
            json=body,
            headers={"Authorization": f"Bearer {key}", "X-Panja-Origin": "managed_agents"},
            timeout=20,
        )
        answer.raise_for_status()
        found = answer.json()
        if not isinstance(found, dict):
            raise TypeError
        return found
    except (httpx.HTTPError, ValueError, TypeError) as problem:
        status = getattr(getattr(problem, "response", None), "status_code", "")
        raise SarvamError(f"reach the Scout ({type(problem).__name__} {status})") from None


def reachable(settings: Settings) -> None:
    ask(settings, "GET", f"/v2/agents/{settings.sarvam_scout}")


line = Line(reachable)


def send(settings: Settings, city: str, language: str, today: date) -> tuple[str, str]:
    """Starts the agent. Where to look for its answer comes back at once."""
    agent = settings.sarvam_scout
    text = f"City: {city}\nToday: {today}\nLanguage: {language.capitalize()}"
    try:
        talk = ask(settings, "POST", "/v1/conversations", {"agentId": agent})["id"]
        message = {
            "id": str(uuid4()),
            "role": "user",
            "parts": [{"type": "text", "text": text}],
        }
        started = {"id": talk, "agentId": agent, "stream": False, "message": message}
        return talk, ask(settings, "POST", "/v1/responses", started)["responseId"]
    except KeyError:
        raise SarvamError("send the Scout (no address in the answer)") from None


def look(settings: Settings, talk: str, turn: str, today: date) -> dict | None:
    """What the Scout found, or None while it is still searching."""
    where = f"/v1/conversations/{talk}/responses/{turn}"
    status = ask(settings, "GET", f"{where}/status").get("status")
    if status == "in_progress":
        return None
    answer = ask(settings, "GET", where) if status == "completed" else {}
    if not isinstance(answer.get("structuredOutput"), dict):
        raise Lost(f"read the Scout's answer ({status})")
    return sift(answer, today)


# Checking what it says


def pages(answer: dict) -> set[str]:
    """The address of every page that Sarvam's web search returned for this answer."""
    found = set()
    for message in answer.get("output") or []:
        for part in message.get("parts") or []:
            if part.get("toolName") == "web_search" and isinstance(part.get("output"), dict):
                found |= {page.get("url") for page in part["output"].get("results") or []}
    return found


def sift(answer: dict, today: date) -> dict[str, list[dict[str, str]]]:
    seen = pages(answer)
    given = answer["structuredOutput"]

    def good(items: Any, fields: tuple[str, ...], once: str) -> list[dict[str, str]]:
        kept: dict[str, dict[str, str]] = {}
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            words = {field: one_plain_line(str(item.get(field, "")))[:LONGEST] for field in fields}
            link = str(item.get("link", ""))
            if all(words.values()) and link in seen and WEB.match(link):
                whole = words | {"link": link}
                kept.setdefault(whole[once], whole)
        return list(kept.values())

    return {
        "events": sorted(
            (
                event
                for event in good(given.get("events"), ("name", "day", "area", "about"), "link")
                if ahead(event["day"], today)
            ),
            key=lambda event: event["day"],
        ),
        "places": good(given.get("places"), ("name", "area", "about"), "name"),
    }


def ahead(day: str, today: date) -> bool:
    try:
        return today < date.fromisoformat(day) <= today + FURTHEST
    except ValueError:
        return False


# Searches


def left(connection: Connection, player, settings: Settings) -> int:
    """New searches this player can still start today."""
    row = connection.execute(
        "select count(*) as everyone, count(*) filter (where player_id = %s) as own "
        "from scouts where day = %s",
        [player.id, player.today()],
    ).fetchone()
    return max(
        0,
        min(
            settings.scouts_per_player_per_day - row["own"],
            settings.scouts_per_day - row["everyone"],
        ),
    )


def earlier(connection: Connection, player, city: str, now: datetime) -> UUID | None:
    """A search for the same city that found something lately, or is still going on."""
    row = connection.execute(
        """
        select id from scouts where city = %(city)s and language = %(language)s and (
          (found is null and turn is not null and started_at > %(running)s)
          or (started_at > %(fresh)s
            and (found->'events' <> '[]'::jsonb or found->'places' <> '[]'::jsonb))
        ) order by started_at desc limit 1
        """,
        {
            "city": city.casefold(),
            "language": player.language,
            "running": now - PATIENCE,
            "fresh": now - FRESH,
        },
    ).fetchone()
    return row and row["id"]


def begin(connection: Connection, player, city: str, now: datetime, settings: Settings):
    """Counts a search. None when today's are used up."""
    connection.execute("select pg_advisory_xact_lock(hashtext('scouts'))")
    if not left(connection, player, settings):
        return None
    return connection.execute(
        "insert into scouts (player_id, day, city, language, started_at) "
        "values (%s, %s, %s, %s, %s) returning id",
        [player.id, player.today(), city.casefold(), player.language, now],
    ).fetchone()["id"]


def sent(connection: Connection, search: UUID, talk: str, turn: str) -> None:
    connection.execute("update scouts set talk = %s, turn = %s where id = %s", [talk, turn, search])


def give_back(connection: Connection, search: UUID) -> None:
    """A search that failed costs the player nothing."""
    connection.execute("delete from scouts where id = %s and found is null", [search])


def find(connection: Connection, search: UUID) -> dict | None:
    return connection.execute("select * from scouts where id = %s", [search]).fetchone()


def keep(connection: Connection, search: UUID, found: dict) -> None:
    connection.execute("update scouts set found = %s where id = %s", [Jsonb(found), search])


# The event a player trains for


def choose(connection: Connection, player, pick: Pick) -> bool:
    row = find(connection, pick.search)
    events = (row and row["found"] or {}).get("events", [])
    event = next((one for one in events if one["link"] == pick.link), None)
    if event is None or not ahead(event["day"], player.today()):
        return False
    connection.execute(
        "insert into races values (%(player)s, %(name)s, %(day)s, %(area)s, %(link)s) "
        "on conflict (player_id) do update set name = excluded.name, day = excluded.day, "
        "area = excluded.area, link = excluded.link",
        event | {"player": player.id},
    )
    return True


def drop(connection: Connection, player) -> None:
    connection.execute("delete from races where player_id = %s", [player.id])


def race(connection: Connection, player) -> dict | None:
    """The event ahead of them. One that is over is no longer shown."""
    today = player.today()
    row = connection.execute(
        "select name, day, area, link from races where player_id = %s and day >= %s",
        [player.id, today],
    ).fetchone()
    return row and row | {"day": row["day"].isoformat(), "days": (row["day"] - today).days}


def facts(connection: Connection, player) -> str:
    chosen = race(connection, player)
    if not chosen:
        return ""
    return (
        f"They picked a real event to train for: «{chosen['name']}», on {chosen['day']}, "
        f"{chosen['days']} days from today. You don't know whether they have signed up."
    )
