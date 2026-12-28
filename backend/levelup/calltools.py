"""What the mentor can look up and do during a live call.

The agent at Sarvam picks a tool by itself and asks this server to run it. It proves which call it
is in with the id of the call. That is random, known only to that player and to Sarvam, and works
only while the call lasts. The tools and their checks are those of the Mentor screen: tools.py.
"""

import json
import re
from datetime import datetime, timedelta
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from levelup import players
from levelup.calls import MINUTES
from levelup.live import numbers_in
from levelup.tools import PICKS, Found, Toolbox

MOST_ASKED = 40
"""Requests in one call. Nobody asks for more in three minutes."""

NOT_CLEAR = (
    "Nothing was looked up or changed, because the request was not clear. Ask the user to say it "
    "again in other words."
)
WHICH_NUMBER = (
    "Nothing was marked, because the number was not clear. Ask the user how many it was. If you "
    "have asked already, say that a tap on the Habits page marks it too."
)
NO_OFFER = "There is no open offer, so nothing was changed. Do not talk about an offer."
NOTHING_TO_UNDO = "There is nothing to take back, so nothing was changed."
CANT_SHORTEN = "Today's mission is short or finished already, so nothing was changed."
NO_HABITS = (
    "Nothing was marked. The user has no habits in the app yet. The Habits page is where they add "
    "some."
)
REFUSED = {
    "answer_offer": NO_OFFER,
    "undo": NOTHING_TO_UNDO,
    "shorten_mission": CANT_SHORTEN,
    "log_habit": NO_HABITS,
}
AFTER_THE_CALL = "It opens by itself when this call ends, so say goodbye now and end the call."


class Request(BaseModel):
    """Sent by Sarvam. The tool's own arguments stand beside these."""

    model_config = ConfigDict(extra="allow")

    call_key: UUID
    said: str = Field(default="", max_length=2000)
    """The player's own words, as the agent repeats them."""


def player_in(connection: Connection, call_id: UUID, now: datetime):
    """Who is on the line. None once the call is over, or when it has asked for too much."""
    row = connection.execute(
        "update calls set asked = asked + 1 where id = %s and connected_at is not null "
        "and asked < %s and started_at > %s returning player_id, offered",
        [call_id, MOST_ASKED, now - timedelta(minutes=MINUTES + 1)],
    ).fetchone()
    return (players.by_id(connection, row["player_id"]), row["offered"]) if row else None


def run(connection: Connection, name: str, request: Request, now: datetime) -> str | None:
    """Does what the agent asked for, and says in words what came of it."""
    caller = player_in(connection, request.call_key, now)
    if caller is None:
        return None
    player, offered = caller
    box = Toolbox(player, now).open(connection)
    if box.offer and box.offer.key != offered and name == "answer_offer":
        box.offer = None  # The mentor never said it, so this yes was meant for something else.
    if name not in {one["function"]["name"] for one in box.tools()}:
        return REFUSED.get(name, NOT_CLEAR)

    arguments = tidy(request.model_extra or {})
    mark = json.dumps([name, arguments, request.said])
    if (done := last_change(connection, request.call_key)) and done["mark"] == mark:
        return f"Done already, and it was done only once: {done['did']}."
    if name == "log_habit" and unclear_number(arguments, request.said):
        return WHICH_NUMBER
    found = box.run(connection, [(name, json.dumps(arguments))], request.said)
    if not found:
        return NOT_CLEAR
    keep(connection, request.call_key, found, player.language, mark)
    told = [*found.facts, *(f"Done just now: you {done}." for done in found.did)]
    if starts(found):
        told.append(AFTER_THE_CALL)
    return " ".join(told)


def unclear_number(arguments: dict, said: str) -> bool:
    """The agent passes a number that nobody said, or leaves out one that somebody did."""
    return ("amount" in arguments) != bool(numbers_in(said))


def starts(found: Found) -> bool:
    return bool(found.action and found.action.get("start"))


def keep(connection: Connection, call_id: UUID, found: Found, language: str, mark: str) -> None:
    """Remembers a change for the call screen, and an offer that the mentor now knows about."""
    if found.offer:
        connection.execute(
            "update calls set offered = %s where id = %s", [found.offer.key, call_id]
        )
    if found.did:
        text = " ".join(line.said(language) for line in found.lines)
        did = ". ".join(found.did)
        change = {"text": text, "action": found.action, "did": did, "mark": mark}
        connection.execute(
            "update calls set changes = changes || %s where id = %s", [Jsonb([change]), call_id]
        )


def last_change(connection: Connection, call_id: UUID) -> dict | None:
    """Sarvam may send a request again that it has not heard back about."""
    row = connection.execute("select changes -> -1 as last from calls where id = %s", [call_id])
    return row.fetchone()["last"]


def changes(connection: Connection, player, call_id: UUID) -> list[dict] | None:
    """For the call screen, in the player's language."""
    row = connection.execute(
        "select changes from calls where id = %s and player_id = %s", [call_id, player.id]
    ).fetchone()
    return row and [{"text": one["text"], "action": one["action"]} for one in row["changes"]]


# Reading what Sarvam sends


def tidy(sent: dict) -> dict:
    """An agent leaves out what it doesn't know as an empty text, and sends lists as one text."""
    known = {field for pick in PICKS.values() for field in pick.model_fields}
    kept = {}
    for name, value in sent.items():
        if isinstance(value, str):
            value = value.strip()
        if name not in known or value in (None, "", [], "null", "none", "None"):
            continue
        if name == "topics" and isinstance(value, str):
            value = re.findall(r"[a-z]+", value.lower())
        kept[name] = value
    if kept.get("amount") in (0, "0"):
        del kept["amount"]
    return kept
