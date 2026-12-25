"""Gym check-in and check-out: a photo at the door, the server's clock and, if allowed, the place.

None of this proves that somebody trained. It makes pretending more work than going, and the app
says so. No photo is ever shown to a model, and no face is ever looked for.
"""

import io
import math
import warnings
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from PIL import Image, ImageOps, ImageStat
from psycopg import Connection
from pydantic import BaseModel, Field

from levelup import awards

MAX_PHOTO_BYTES = 3_000_000
MOST_STORED_BYTES = 300_000_000
"""Every player together. The free database holds one gigabyte."""
MOST_PIXELS = 25_000_000
SIDE = 640
SMALLEST_SIDE = 200
PRINT = 16
SAME_PHOTO = 12
"""Two fingerprints of 256 bits that differ in this many or fewer show the same photo."""
FEWEST_SHADES = 9.0
"""How much the brightness of a photo has to vary. A covered lens gives almost none."""

TICKET_LASTS = timedelta(minutes=3)
SHORTEST = timedelta(minutes=15)
LONGEST = timedelta(hours=5)
PHOTOS_KEPT = timedelta(days=30)
NEAR = 200
"""Metres from the saved gym that still count as being there."""
VAGUEST = 150
"""A phone that is less sure than this many metres proves nothing."""
XP_WITH_PLACE = 30
XP_PHOTO_ONLY = 20

LATE_TICKET = "That took too long. Open the camera again and take a new photo."
NOT_A_PHOTO = "That isn’t a photo. Take one with the camera."
TOO_DARK = "That photo is too dark or blank. Point the camera at the gym and try again."
USED_BEFORE = "You’ve used that photo before. Take a new one."
ALREADY_IN = "You’re already checked in."
DONE_TODAY = "You’ve already checked in and out today. See you tomorrow."
RESTING = "You’re resting today. The gym will still be there tomorrow."
NO_ROOM = "There’s no room for new photos right now."
NO_VISIT = "That visit is already over."


class Refused(Exception):
    """Something the player can put right, in words they can read."""


class Place(BaseModel):
    """Where the phone says it is. Always the player's choice to send."""

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: float = Field(ge=0, le=100_000)


# Photos


def prepare(data: bytes) -> tuple[bytes, bytes]:
    """The photo made small, with nothing of the camera or place left in it, and its fingerprint."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            opened = Image.open(io.BytesIO(data), formats=("JPEG",))
            if opened.width * opened.height > MOST_PIXELS or min(opened.size) < SMALLEST_SIDE:
                raise Refused(NOT_A_PHOTO)
            photo = ImageOps.exif_transpose(opened).convert("RGB")
    except Refused:
        raise
    except Exception as error:  # Pillow has many ways to say that a file is broken
        raise Refused(NOT_A_PHOTO) from error
    grey = photo.convert("L")
    if ImageStat.Stat(grey).stddev[0] < FEWEST_SHADES:
        raise Refused(TOO_DARK)
    photo.thumbnail((SIDE, SIDE))
    small = io.BytesIO()
    # A new picture, so none of the old file's data comes along.
    clean = Image.new("RGB", photo.size)
    clean.paste(photo)
    clean.save(small, "JPEG", quality=68)
    return small.getvalue(), fingerprint(grey)


def fingerprint(grey: Image.Image) -> bytes:
    """Whether each spot is brighter than the one to its right. Resizing hardly changes it."""
    pixels = list(grey.resize((PRINT + 1, PRINT), Image.Resampling.BOX).tobytes())
    bits = 0
    for row in range(PRINT):
        for column in range(PRINT):
            at = row * (PRINT + 1) + column
            bits = bits << 1 | (pixels[at] > pixels[at + 1])
    return bits.to_bytes(PRINT * PRINT // 8)


def apart(one: bytes, other: bytes) -> int:
    return (int.from_bytes(one) ^ int.from_bytes(other)).bit_count()


def used_before(connection: Connection, player_id: UUID, print_: bytes) -> bool:
    rows = connection.execute(
        "select entry_print, exit_print from visits where player_id = %s", [player_id]
    )
    known = (old for row in rows for old in (row["entry_print"], row["exit_print"]) if old)
    return any(apart(print_, bytes(old)) <= SAME_PHOTO for old in known)


# Places


def metres(one: tuple[float, float], other: tuple[float, float]) -> int:
    """Along the ground between two points given as latitude and longitude."""
    (lat1, lon1), (lat2, lon2) = [(math.radians(a), math.radians(b)) for a, b in (one, other)]
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return round(2 * 6_371_000 * math.asin(min(1, math.sqrt(h))))


def distance(connection: Connection, player_id: UUID, place: Place | None) -> int | None:
    """Metres from the player's gym. None without a gym or a position worth trusting."""
    if place is None or place.accuracy > VAGUEST:
        return None
    gym = connection.execute(
        "select latitude, longitude from gyms where player_id = %s", [player_id]
    ).fetchone()
    if gym is None:
        return None
    return metres((gym["latitude"], gym["longitude"]), (place.latitude, place.longitude))


def save_gym(connection: Connection, player_id: UUID, place: Place, moment: datetime) -> None:
    connection.execute(
        "insert into gyms values (%s, %s, %s, %s) on conflict (player_id) do update "
        "set latitude = excluded.latitude, longitude = excluded.longitude, "
        "saved_at = excluded.saved_at",
        [player_id, place.latitude, place.longitude, moment],
    )


def forget_gym(connection: Connection, player_id: UUID) -> None:
    connection.execute("delete from gyms where player_id = %s", [player_id])


# Coming and going


def ticket(connection: Connection, player, moment: datetime) -> str:
    row = connection.execute(
        "insert into visit_tickets (player_id, made_at) values (%s, %s) "
        "on conflict (player_id) do update "
        "set ticket = gen_random_uuid(), made_at = excluded.made_at returning ticket",
        [player.id, moment],
    ).fetchone()
    return str(row["ticket"])


def take(
    connection: Connection, player, used: UUID, data: bytes, moment: datetime
) -> tuple[bytes, bytes]:
    """Checks a photo against its ticket and everything the player sent before."""
    row = connection.execute(
        "select made_at from visit_tickets where player_id = %s and ticket = %s for update",
        [player.id, used],
    ).fetchone()
    if row is None or moment - row["made_at"] > TICKET_LASTS:
        raise Refused(LATE_TICKET)
    small, print_ = prepare(data)
    if used_before(connection, player.id, print_):
        raise Refused(USED_BEFORE)
    stored = connection.execute(
        "select coalesce(sum(octet_length(entry_photo)), 0) "
        "+ coalesce(sum(octet_length(exit_photo)), 0) as bytes from visits"
    ).fetchone()
    if stored["bytes"] >= MOST_STORED_BYTES:
        raise Refused(NO_ROOM)
    connection.execute("delete from visit_tickets where player_id = %s", [player.id])
    return small, print_


def check_in(
    connection: Connection,
    player,
    used: UUID,
    data: bytes,
    place: Place | None,
    remember: bool,
    moment: datetime,
) -> None:
    tidy(connection, player, moment)
    today = player.today()
    states = {
        row["state"]
        for row in connection.execute(
            "select state from visits where player_id = %s and (for_date = %s or state = 'open')",
            [player.id, today],
        )
    }
    if "open" in states:
        raise Refused(ALREADY_IN)
    if "done" in states:
        raise Refused(DONE_TODAY)
    photo, print_ = take(connection, player, used, data, moment)
    if remember and place and place.accuracy <= VAGUEST:
        save_gym(connection, player.id, place, moment)
    connection.execute(
        "insert into visits (player_id, for_date, entered_at, entry_photo, entry_print, "
        "entry_metres) values (%s, %s, %s, %s, %s, %s)",
        [player.id, today, moment, photo, print_, distance(connection, player.id, place)],
    )


def check_out(
    connection: Connection,
    player,
    visit_id: UUID,
    used: UUID,
    data: bytes,
    place: Place | None,
    moment: datetime,
) -> dict:
    tidy(connection, player, moment)
    visit = connection.execute(
        "select * from visits where id = %s and player_id = %s and state = 'open' for update",
        [visit_id, player.id],
    ).fetchone()
    if visit is None:
        raise Refused(NO_VISIT)
    photo, print_ = take(connection, player, used, data, moment)
    away = distance(connection, player.id, place)
    state = "done" if moment - visit["entered_at"] >= SHORTEST else "short"
    xp = worth(visit["entry_metres"], away) if state == "done" else 0
    connection.execute(
        "update visits set left_at = %s, state = %s, exit_photo = %s, exit_print = %s, "
        "exit_metres = %s, xp = %s where id = %s",
        [moment, state, photo, print_, away, xp, visit_id],
    )
    if xp:
        awards.pay(connection, player.id, f"visit-{visit['for_date']}", xp)
    row = connection.execute(COLUMNS + "where id = %s", [visit_id]).fetchone()
    return shown(row) | {"workout": workout_during(connection, player.id, visit, moment)}


def worth(entered: int | None, left: int | None) -> int:
    """Far from the gym at either end earns nothing. The place is worth a little extra."""
    known = [away for away in (entered, left) if away is not None]
    if any(away > NEAR for away in known):
        return 0
    return XP_WITH_PLACE if known else XP_PHOTO_ONLY


def workout_during(
    connection: Connection, player_id: UUID, visit: dict, left: datetime
) -> dict | None:
    """The gym workout that was logged between coming and going."""
    return connection.execute(
        "select name, (select count(*) from workout_sets where workout_id = workouts.id) as sets "
        "from workouts where player_id = %s and finished_at is not null "
        "and started_at < %s and finished_at > %s order by finished_at desc limit 1",
        [player_id, left, visit["entered_at"]],
    ).fetchone()


def tidy(connection: Connection, player, moment: datetime) -> None:
    """Ends a visit nobody checked out of, and lets go of old photos."""
    connection.execute(
        "update visits set state = 'unfinished' "
        "where player_id = %s and state = 'open' and entered_at < %s",
        [player.id, moment - LONGEST],
    )
    connection.execute(
        "update visits set entry_photo = null, exit_photo = null "
        "where entered_at < %s and (entry_photo is not null or exit_photo is not null)",
        [moment - PHOTOS_KEPT],
    )


# Looking back

COLUMNS = (
    "select id, for_date, entered_at, left_at, state, entry_metres, exit_metres, xp, "
    "entry_photo is not null as has_entry, exit_photo is not null as has_exit from visits "
)


def shown(row: dict) -> dict:
    known = [away for away in (row["entry_metres"], row["exit_metres"]) if away is not None]
    place: Literal["near", "far", "unknown"] = "unknown"
    if known:
        place = "far" if any(away > NEAR for away in known) else "near"
    return {
        "id": str(row["id"]),
        "date": row["for_date"].isoformat(),
        "entered_at": row["entered_at"].isoformat(),
        "left_at": row["left_at"] and row["left_at"].isoformat(),
        "minutes": row["left_at"]
        and int((row["left_at"] - row["entered_at"]).total_seconds() // 60),
        "state": row["state"],
        "place": place,
        "photos": [end for end in ("entry", "exit") if row[f"has_{end}"]],
        "xp": row["xp"],
    }


def overview(connection: Connection, player, moment: datetime) -> dict:
    tidy(connection, player, moment)
    rows = [
        shown(row)
        for row in connection.execute(
            COLUMNS + "where player_id = %s order by entered_at desc limit 30", [player.id]
        )
    ]
    today = player.today()
    monday = (today - timedelta(days=today.weekday())).isoformat()
    total = connection.execute(
        "select count(*) as n from visits where player_id = %s and state = 'done'", [player.id]
    ).fetchone()["n"]
    return {
        "open": next((row for row in rows if row["state"] == "open"), None),
        "done_today": any(r["state"] == "done" and r["date"] == today.isoformat() for r in rows),
        "this_week": sum(r["state"] == "done" and r["date"] >= monday for r in rows),
        "total": total,
        "gym_saved": connection.execute(
            "select 1 from gyms where player_id = %s", [player.id]
        ).fetchone()
        is not None,
        "history": [row for row in rows if row["state"] != "open"],
    }


def brief(connection: Connection, player, moment: datetime) -> dict:
    """For the home screen."""
    tidy(connection, player, moment)
    row = connection.execute(
        "select max(entered_at) filter (where state = 'open') as since, "
        "coalesce(bool_or(state = 'done' and for_date = %s), false) as done_today "
        "from visits where player_id = %s",
        [player.today(), player.id],
    ).fetchone()
    return {"since": row["since"] and row["since"].isoformat(), "done_today": row["done_today"]}


def photo(connection: Connection, player_id: UUID, visit_id: UUID, end: str) -> bytes | None:
    column = {"entry": "entry_photo", "exit": "exit_photo"}[end]
    row = connection.execute(
        f"select {column} as photo from visits where id = %s and player_id = %s",
        [visit_id, player_id],
    ).fetchone()
    return bytes(row["photo"]) if row and row["photo"] else None


def forget_photos(connection: Connection, player_id: UUID) -> None:
    """The visits stay, without their pictures."""
    connection.execute(
        "update visits set entry_photo = null, exit_photo = null where player_id = %s",
        [player_id],
    )


def opinion(connection: Connection, player, moment: datetime) -> tuple[str | None, str]:
    """What the visits say about the player, for the mentor: a mood and the facts behind it.

    There is no mood when the visits have nothing to say today. Places and photos stay out of it.
    """
    seen = overview(connection, player, moment)
    if seen["open"]:
        since = moment - datetime.fromisoformat(seen["open"]["entered_at"])
        minutes = int(since.total_seconds() // 60)
        return "inside", f"They checked in at the gym {counted(minutes)} ago and are still there."
    if not seen["history"]:
        return None, ""
    last = seen["history"][0]
    stayed = counted(last["minutes"] or 0)
    if last["date"] == player.today().isoformat() and last["state"] != "unfinished":
        if last["state"] == "short":
            return "fled", f"Today they checked in at the gym and walked out after {stayed}."
        return "stayed", f"Today they checked in at the gym and checked out after {stayed}."
    if last["state"] == "unfinished":
        return None, "On their last gym visit they checked in and never checked out."
    return None, f"Gym visits this week: {seen['this_week']}."


def counted(minutes: int) -> str:
    return f"{minutes} minute{'' if minutes == 1 else 's'}"


def facts(connection: Connection, player, moment: datetime) -> str:
    return opinion(connection, player, moment)[1]
