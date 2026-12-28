"""Reminders that keep coming until the player trains, as notifications on their phone.

One at the hour the player picked, a louder one later and a last call at nine. They stop the moment
somebody trains or rests, become one a day after three missed days, and say goodbye after seven.
Fixed lines from reminders.yaml are used, not a model: nobody is there to catch a bad one.
"""

import base64
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from typing import Annotated, Literal
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import yaml
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from psycopg import Connection
from psycopg_pool import ConnectionPool
from py_vapid import Vapid02
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pywebpush import WebPushException, webpush
from requests import RequestException

from levelup import habits, players, recovery
from levelup.languages import LANGUAGES, Strict
from levelup.packs import load_packs
from levelup.players import Player
from levelup.settings import BACKEND_DIR

log = logging.getLogger(__name__)

Slot = Literal["first", "second", "last"]
Kind = Literal["hello", "call", "nag", "last", "missed", "gentle", "farewell"]
EARLIEST, USUAL, LATEST = 6, 18, 20
SECOND_AFTER = timedelta(minutes=90)
LAST_CALL = time(21)
CLOSEST = timedelta(minutes=60)
"""Two reminders are never closer together than this."""
STILL_FRESH = timedelta(minutes=30)
"""A server that was asleep may send one this late. After that it is skipped."""
ONCE_A_DAY_AFTER = 3
GIVE_UP_AFTER = 7
"""Planned training days in a row without any training."""
CAREFUL_DAYS = 3
"""For this long after a rest day, one kind reminder and no jokes."""
TRAINING_NOW = timedelta(hours=2)
MOST_DEVICES = 5
TRIES_A_DAY = 5
NO_DEVICE = "Turn the reminders on for this device first."
ENOUGH_TRIES = "That’s enough tests for today. The real ones still come."
PUSH_SERVICES = (
    "fcm.googleapis.com",
    "push.services.mozilla.com",
    "notify.windows.com",
    "push.apple.com",
)
"""The server only ever sends to these, whatever address a browser hands in."""


class Buttons(Strict):
    start: str
    rest: str


class Friendly(Strict):
    call: list[str]
    nag: list[str]
    last: list[str]
    missed: list[str]
    farewell: list[str]


class Mentor(Friendly):
    hello: list[str]


class Quests(Strict):
    """What a habit's own reminder says. One that the player named stays unnamed, because a
    notification can appear on a locked screen."""

    exercise: str
    walking: str
    water: str
    sleep: str
    stretching: str
    meditation: str
    custom: str


class Lines(Strict):
    buttons: Buttons
    quests: Quests
    rested: str
    gentle: list[str]
    friendly: Friendly
    naruto: Mentor
    avengers: Mentor
    harry_potter: Mentor


@lru_cache
def lines() -> dict[str, Lines]:
    kept = yaml.safe_load((BACKEND_DIR / "reminders.yaml").read_text(encoding="utf-8"))
    return {language: Lines.model_validate(kept[language]) for language in LANGUAGES}


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    on: bool
    hour: int = Field(ge=EARLIEST, le=LATEST)


Key = Annotated[str, Field(min_length=16, max_length=200, pattern=r"^[A-Za-z0-9_-]+=*$")]


class Keys(BaseModel):
    p256dh: Key
    auth: Key


class Address(BaseModel):
    endpoint: str = Field(max_length=1000)

    @field_validator("endpoint")
    @classmethod
    def real_push_service(cls, endpoint: str) -> str:
        parts = urlparse(endpoint)
        host = parts.hostname or ""
        known = any(host == name or host.endswith(f".{name}") for name in PUSH_SERVICES)
        if parts.scheme != "https" or parts.netloc != host or not known:
            raise ValueError("This browser can’t get reminders.")
        return endpoint


class Device(Address):
    keys: Keys


@dataclass(frozen=True)
class Message:
    """One notification, for every device of one player."""

    devices: tuple[dict, ...]
    payload: str
    lifetime: int
    """Seconds after which a phone that was off no longer gets it."""


# What the player chose


def settings_of(connection: Connection, player: Player) -> dict:
    row = connection.execute(
        "select is_on, hour from reminders where player_id = %s", [player.id]
    ).fetchone()
    hour = row["hour"] if row else USUAL
    return {
        "key": public_key(connection),
        "on": bool(row and row["is_on"]),
        "hour": hour,
        "times": [at.strftime("%H:%M") for _, at in slots(hour)],
    }


def choose(connection: Connection, player: Player, new: Choice) -> None:
    connection.execute(
        "insert into reminders (player_id, is_on, hour, changed_at) values (%s, %s, %s, %s) "
        "on conflict (player_id) do update "
        "set is_on = excluded.is_on, hour = excluded.hour, changed_at = excluded.changed_at",
        [player.id, new.on, new.hour, players.now()],
    )


def add_device(connection: Connection, player: Player, device: Device) -> None:
    """A phone belongs to whoever turned reminders on there last."""
    connection.execute(
        "insert into push_devices values (%s, %s, %s, %s, %s) on conflict (endpoint) do update "
        "set player_id = excluded.player_id, p256dh = excluded.p256dh, auth = excluded.auth, "
        "added_at = excluded.added_at",
        [device.endpoint, player.id, device.keys.p256dh, device.keys.auth, players.now()],
    )
    connection.execute(
        "delete from push_devices where player_id = %(id)s and endpoint not in "
        "(select endpoint from push_devices where player_id = %(id)s "
        "order by added_at desc limit %(most)s)",
        {"id": player.id, "most": MOST_DEVICES},
    )


def drop_device(connection: Connection, player: Player, endpoint: str) -> None:
    connection.execute(
        "delete from push_devices where player_id = %s and endpoint = %s", [player.id, endpoint]
    )


def came_back(connection: Connection, player: Player) -> None:
    """After the goodbye, opening the app is enough to be reminded again."""
    connection.execute(
        "update reminders set gave_up_at = null, counts_from = %s "
        "where player_id = %s and gave_up_at is not null",
        [player.today(), player.id],
    )


# The rules


def slots(hour: int) -> list[tuple[Slot, time]]:
    """When the reminders of a day come. The last call is at nine, and nothing comes after it."""
    day = date(2000, 1, 1)
    first, last = datetime.combine(day, time(hour)), datetime.combine(day, LAST_CALL)
    second = first + SECOND_AFTER
    found: list[tuple[Slot, time]] = [("first", first.time())]
    if last - second >= CLOSEST:
        found.append(("second", second.time()))
    return [*found, ("last", last.time())]


def slot_now(hour: int, changed_at: datetime, now: datetime, zone: ZoneInfo) -> Slot | None:
    """The reminder whose time has just come. Never one from before the player changed the time."""
    today = now.astimezone(zone).date()
    for slot, at in slots(hour):
        moment = datetime.combine(today, at, zone)
        if changed_at < moment <= now < moment + STILL_FRESH:
            return slot
    return None


def kind_for(slot: Slot, missed: int, careful: bool) -> Kind | None:
    if careful:
        return "gentle" if slot == "first" else None
    if missed >= GIVE_UP_AFTER:
        return "farewell" if slot == "first" else None
    if missed >= ONCE_A_DAY_AFTER:
        return "missed" if slot == "first" else None
    if slot == "first":
        return "missed" if missed else "call"
    return "nag" if slot == "second" else "last"


def missed_days(player: Player, start: date, rested: set[date]) -> int:
    """Planned days without training, from the day after the last one until yesterday."""
    days = (player.today() - start).days
    return sum(
        player.trains_on(day) and day not in rested
        for day in (start + timedelta(days=n) for n in range(days))
    )


def due(connection: Connection, player: Player, counts_from: date | None, slot: Slot):
    """What to say now, with how many days were missed. None when today needs no reminder."""
    today, now = player.today(), players.now()
    if today.weekday() not in player.training_days:
        return None
    row = connection.execute(
        """
        select
          (select max(for_date) from training where player_id = %(id)s) as last_trained,
          array(select day from rest_days where player_id = %(id)s) as rested,
          exists (select 1 from missions where player_id = %(id)s and completed_at is null
            and started_at > %(since)s)
          or exists (select 1 from workouts where player_id = %(id)s and finished_at is null
            and started_at > %(since)s) as training_now
        """,
        {"id": player.id, "since": now - TRAINING_NOW},
    ).fetchone()
    last, rested = row["last_trained"], set(row["rested"])
    state = recovery.today(connection, player).advice
    if last == today or today in rested or row["training_now"] or state == "rest":
        return None
    start = last + timedelta(days=1) if last else player.joined()
    if counts_from:
        start = max(start, counts_from)
    missed = missed_days(player, start, rested)
    lately = max(start, today - timedelta(days=CAREFUL_DAYS))
    careful = state == "easy" or any(lately <= day < today for day in rested)
    kind = kind_for(slot, missed, careful)
    return kind and (kind, missed)


# What a notification says


def friendly_call(language: str) -> str:
    """For somebody who wants to be cheered on, also inside the app."""
    return lines()[language].friendly.call[0]


def say(player: Player, kind: Kind, minutes: int, missed: int) -> str:
    book = lines()[player.language]
    if kind == "gentle":
        choices = book.gentle
    elif kind != "hello" and (player.roast_level == 1 or cheering(player, missed)):
        choices = getattr(book.friendly, kind)
    else:
        choices = getattr(getattr(book, player.universe), kind)
    line = choices[player.today().toordinal() % len(choices)]
    return line.format(name=player.nickname, minutes=minutes, n=missed)


def cheering(player: Player, missed: int) -> bool:
    if player.motivation != "surprise":
        return player.motivation == "cheer"
    return missed > 0 or player.today().toordinal() % 2 == 0


def payload(player: Player, kind: Kind, minutes: int = 0, missed: int = 0) -> str:
    book = lines()[player.language]
    return json.dumps(
        {
            "title": load_packs()[player.universe].mentor.name,
            "body": say(player, kind, minutes, missed),
            "universe": player.universe,
            "language": LANGUAGES[player.language].code,
            "kind": kind,
            "start": book.buttons.start,
            "rest": book.buttons.rest,
            "rested": book.rested,
        },
        ensure_ascii=False,
    )


# Sending


def devices_of(connection: Connection, player: Player) -> tuple[dict, ...]:
    return tuple(
        connection.execute(
            "select endpoint, p256dh, auth from push_devices where player_id = %s", [player.id]
        ).fetchall()
    )


def note(connection: Connection, player: Player, slot: str) -> bool:
    """False if this one was sent before."""
    row = connection.execute(
        "insert into reminders_sent values (%s, %s, %s, %s) on conflict do nothing returning slot",
        [player.id, player.today(), slot, players.now()],
    ).fetchone()
    return row is not None


def collect(connection: Connection) -> list[Message]:
    """Every reminder that is due now. Each is noted as sent, so it never comes twice."""
    waiting = connection.execute(
        "select player_id, timezone, hour, changed_at, counts_from from reminders "
        "join players on players.id = player_id where is_on and gave_up_at is null "
        "and exists (select 1 from push_devices where push_devices.player_id = players.id)"
    ).fetchall()
    found = []
    for row in waiting:
        zone = ZoneInfo(row["timezone"])
        slot = slot_now(row["hour"], row["changed_at"], players.now(), zone)
        player = slot and players.by_id(connection, row["player_id"])
        what = player and due(connection, player, row["counts_from"], slot)
        if not what or not note(connection, player, slot):
            continue
        kind, missed = what
        if kind == "farewell":
            connection.execute(
                "update reminders set gave_up_at = %s where player_id = %s",
                [players.now(), player.id],
            )
        minutes = players.todays_mission(connection, player)["minutes"]
        text = payload(player, kind, minutes, missed)
        lifetime = int(CLOSEST.total_seconds())
        found.append(Message(devices_of(connection, player), text, lifetime))
    return found


def collect_quests(connection: Connection) -> list[Message]:
    """Reminders for single habits whose time has just come: only on a day they are planned for,
    and never once they are done or on a day of rest."""
    waiting = connection.execute(
        "select player_id, timezone, habits.id, remind_at, remind_set_at from habits "
        "join players on players.id = player_id join reminders using (player_id) "
        "where remind_at is not null and archived_on is null and is_on and gave_up_at is null "
        "and exists (select 1 from push_devices where push_devices.player_id = players.id)"
    ).fetchall()
    found = []
    for row in waiting:
        zone = ZoneInfo(row["timezone"])
        now = players.now()
        moment = datetime.combine(now.astimezone(zone).date(), row["remind_at"], zone)
        if not row["remind_set_at"] < moment <= now < moment + STILL_FRESH:
            continue
        player = players.by_id(connection, row["player_id"])
        today = player.today()
        mine = {habit.id: habit for habit in habits.this_week(connection, player)}
        habit = mine[row["id"]]
        if (
            habit.state(today, today) != "open"
            or recovery.today(connection, player).advice == "rest"
            or not note(connection, player, f"habit-{habit.id}")
        ):
            continue
        text = json.dumps(
            {
                "title": load_packs()[player.universe].mentor.name,
                "body": getattr(lines()[player.language].quests, habit.category),
                "universe": player.universe,
                "language": LANGUAGES[player.language].code,
                "kind": "quest",
                "tag": f"habit-{habit.id}",
            },
            ensure_ascii=False,
        )
        lifetime = int(CLOSEST.total_seconds())
        found.append(Message(devices_of(connection, player), text, lifetime))
    return found


def test_message(connection: Connection, player: Player) -> Message | None:
    """One right now, so the player sees that it works. None when today's tests are used up."""
    if not any(note(connection, player, f"test-{n}") for n in range(TRIES_A_DAY)):
        return None
    return Message(devices_of(connection, player), payload(player, "hello"), 60)


def private_key(connection: Connection) -> str:
    """Made once and kept in the database, because a new key would silence every phone."""
    row = connection.execute("select private_key from push_keys").fetchone()
    if row is None:
        number = ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value
        connection.execute(
            "insert into push_keys (private_key) values (%s) on conflict do nothing",
            [encoded(number.to_bytes(32, "big"))],
        )
        row = connection.execute("select private_key from push_keys").fetchone()
    return row["private_key"]


def public_key(connection: Connection) -> str:
    key = Vapid02.from_string(private_key(connection)).public_key
    return encoded(key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))


def encoded(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def push(device: dict, message: Message, key: Vapid02, contact: str) -> bool | None:
    """True when it was accepted, None when the device is gone for good."""
    try:
        webpush(
            {
                "endpoint": device["endpoint"],
                "keys": {"p256dh": device["p256dh"], "auth": device["auth"]},
            },
            message.payload,
            vapid_private_key=key,
            vapid_claims={"sub": contact},
            headers={"Urgency": "high"},
            ttl=message.lifetime,
            timeout=10,
        )
    except WebPushException as error:
        status = error.response.status_code if error.response is not None else None
        log.warning("A push service refused a reminder: HTTP %s", status)
        return None if status in (404, 410) else False
    except (RequestException, ValueError) as error:
        log.warning("A reminder could not be sent: %s", type(error).__name__)
        return False
    return True


def send(pool: ConnectionPool, messages: list[Message], contact: str) -> int:
    """Sends without holding a database connection. Returns how many were accepted."""
    jobs = [(device, message) for message in messages for device in message.devices]
    if not jobs:
        return 0
    with pool.connection() as connection:
        key = Vapid02.from_string(private_key(connection))
    key.conf["no-strict"] = True  # A web address is allowed as contact, not only an email.
    with ThreadPoolExecutor(8) as workers:
        results = list(workers.map(lambda job: push(*job, key, contact), jobs))
    gone = [device["endpoint"] for (device, _), ok in zip(jobs, results, strict=True) if ok is None]
    if gone:
        with pool.connection() as connection:
            connection.execute("delete from push_devices where endpoint = any(%s)", [gone])
    return sum(ok is True for ok in results)


def send_due(pool: ConnectionPool, contact: str) -> int:
    with pool.connection() as connection:
        messages = [*collect(connection), *collect_quests(connection)]
    return send(pool, messages, contact)
