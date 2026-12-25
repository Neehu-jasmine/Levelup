"""Gym check-in and check-out: photos, tickets, places, time and what they earn."""

import io
import random
from datetime import timedelta

import pytest
from PIL import Image

from levelup import visits
from levelup.db import get_pool
from tests.conftest import ASHA, MONDAY
from tests.test_gym import interview, lift

VISITS = "/api/v1/visits"
GYM = {"latitude": 17.4401, "longitude": 78.3489, "accuracy": 20}
NEXT_DOOR = GYM | {"latitude": 17.4409}
ACROSS_TOWN = GYM | {"latitude": 17.52}


def picture(seed, size=(900, 1200), **save) -> bytes:
    """A photo of nothing in particular, different for each seed."""
    dice = random.Random(seed)
    blocks = Image.frombytes("RGB", (12, 16), bytes(dice.randrange(256) for _ in range(576)))
    file = io.BytesIO()
    blocks.resize(size, Image.Resampling.BICUBIC).save(file, "JPEG", **save)
    return file.getvalue()


def ticket(client):
    return client.post(f"{VISITS}/ticket").json()["ticket"]


def send(client, path, photo, place=None, using=None, **fields):
    data = {"ticket": using or ticket(client)} | (place or {}) | fields
    return client.post(path, data=data, files={"photo": ("p.jpg", photo, "image/jpeg")})


def enter(client, seed=1, place=None, **fields):
    return send(client, VISITS, picture(seed), place, **fields)


def leave(client, visit, seed=2, place=None):
    return send(client, f"{VISITS}/{visit['id']}/leave", picture(seed), place)


def go(client, clock, moment, minutes=50, seed=1, place=None, **fields):
    clock(moment)
    came = enter(client, seed, place, **fields)
    assert came.status_code == 201, came.text
    clock(moment + timedelta(minutes=minutes))
    left = leave(client, came.json()["open"], seed + 1000, place)
    assert left.status_code == 200, left.text
    return left.json()["visit"]


def as_vikram(client):
    """Someone else signs in on the same phone. Returns how to go back."""
    mine = dict(client.cookies)
    client.cookies.clear()
    client.post("/api/v1/players", json=ASHA | {"nickname": "Vikram"})

    def switch(cookies):
        client.cookies.clear()
        client.cookies.update(cookies)

    return lambda: switch(mine)


def xp(client):
    return client.get("/api/v1/dashboard").json()["progress"]["xp"]


def test_a_visit_is_timed_by_the_server_and_paid_once(asha, clock):
    clock(MONDAY)
    seen = enter(asha).json()
    assert seen["open"]["entered_at"].startswith(MONDAY.isoformat()[:16])
    assert seen["open"]["left_at"] is None and seen["open"]["place"] == "unknown"
    clock(MONDAY + timedelta(minutes=47))
    left = leave(asha, seen["open"]).json()
    assert left["visit"]["state"] == "done" and left["visit"]["minutes"] == 47
    assert left["visit"]["xp"] == visits.XP_PHOTO_ONLY
    assert leave(asha, seen["open"], 3).status_code == 422
    again = enter(asha, 4)
    assert again.status_code == 422 and again.json()["detail"] == visits.DONE_TODAY
    after = asha.get(VISITS).json()
    assert after["open"] is None and after["done_today"] and after["total"] == 1


def test_the_reward_reaches_the_player(asha, clock):
    clock(MONDAY)
    before = xp(asha)
    go(asha, clock, MONDAY)
    assert xp(asha) == before + visits.XP_PHOTO_ONLY


def test_you_cannot_check_in_twice(asha, clock):
    clock(MONDAY)
    enter(asha)
    assert enter(asha, 2).json()["detail"] == visits.ALREADY_IN


def test_a_quick_look_inside_earns_nothing_and_can_be_repeated(asha, clock):
    visit = go(asha, clock, MONDAY, minutes=6)
    assert visit["state"] == "short" and visit["xp"] == 0
    assert go(asha, clock, MONDAY + timedelta(hours=1), seed=5)["state"] == "done"


def test_a_visit_nobody_ended_is_unfinished_and_blocks_nothing(asha, clock):
    clock(MONDAY)
    first = enter(asha).json()["open"]
    clock(MONDAY + timedelta(hours=6))
    assert leave(asha, first).json()["detail"] == visits.NO_VISIT
    seen = asha.get(VISITS).json()
    assert seen["open"] is None and seen["history"][0]["state"] == "unfinished"
    assert seen["history"][0]["xp"] == 0 and seen["history"][0]["minutes"] is None
    clock(MONDAY + timedelta(days=1))
    assert enter(asha, 3).status_code == 201


def test_a_visit_over_midnight_belongs_to_the_day_it_began(asha, clock):
    late = MONDAY.replace(hour=18, minute=0)  # 23:30 in India
    visit = go(asha, clock, late, minutes=60)
    assert visit["date"] == MONDAY.date().isoformat() and visit["state"] == "done"


# Photos


@pytest.mark.parametrize("data", [b"", b"hello", picture(1)[:400], b"\xff\xd8\xff" + b"0" * 900])
def test_a_missing_or_broken_photo_is_refused(asha, clock, data):
    clock(MONDAY)
    assert send(asha, VISITS, data).status_code == 422
    assert asha.get(VISITS).json()["open"] is None


def test_no_photo_at_all_is_refused(asha):
    assert asha.post(VISITS, data={"ticket": ticket(asha)}).status_code == 422


def test_other_kinds_of_pictures_are_refused(asha):
    file = io.BytesIO()
    Image.new("RGB", (600, 600), "red").save(file, "PNG")
    assert send(asha, VISITS, file.getvalue()).json()["detail"] == visits.NOT_A_PHOTO


def test_dark_tiny_and_huge_photos_are_refused(asha):
    file = io.BytesIO()
    Image.new("RGB", (600, 600), (6, 6, 8)).save(file, "JPEG")
    assert send(asha, VISITS, file.getvalue()).json()["detail"] == visits.TOO_DARK
    assert send(asha, VISITS, picture(1, (100, 100))).json()["detail"] == visits.NOT_A_PHOTO
    assert send(asha, VISITS, b"0" * (visits.MAX_PHOTO_BYTES + 1)).status_code == 413
    with pytest.raises(visits.Refused):
        visits.prepare(picture(1, (6000, 6000)))


def test_a_photo_counts_once_even_when_it_is_saved_again(asha, clock):
    clock(MONDAY)
    visit = enter(asha).json()["open"]
    clock(MONDAY + timedelta(minutes=40))
    path = f"{VISITS}/{visit['id']}/leave"
    for copy in (picture(1), picture(1, (600, 800), quality=40)):
        assert send(asha, path, copy).json()["detail"] == visits.USED_BEFORE
    assert send(asha, path, picture(2)).status_code == 200


def test_different_photos_have_different_fingerprints():
    prints = [visits.prepare(picture(seed))[1] for seed in range(12)]
    apart = [visits.apart(a, b) for i, a in enumerate(prints) for b in prints[:i]]
    assert min(apart) > 3 * visits.SAME_PHOTO


def test_stored_photos_are_small_and_say_nothing_about_the_camera(asha, clock):
    clock(MONDAY)
    notes = Image.Exif()
    notes[0x010F] = "SecretPhone"
    visit = send(asha, VISITS, picture(1, exif=notes)).json()["open"]
    answer = asha.get(f"{VISITS}/{visit['id']}/entry")
    assert answer.status_code == 200 and answer.headers["cache-control"] == "private, no-store"
    assert b"SecretPhone" not in answer.content and len(answer.content) < 150_000
    kept = Image.open(io.BytesIO(answer.content))
    assert max(kept.size) == visits.SIDE and not kept.getexif()


def test_only_the_player_can_see_or_end_a_visit(asha, clock):
    visit = enter(asha).json()["open"]
    asha_again = as_vikram(asha)
    assert asha.get(f"{VISITS}/{visit['id']}/entry").status_code == 404
    assert leave(asha, visit).status_code == 422
    asha_again()
    assert asha.get(f"{VISITS}/{visit['id']}/entry").status_code == 200
    assert asha.get(f"{VISITS}/{visit['id']}/exit").status_code == 404


def test_photos_go_after_thirty_days_or_when_asked(asha, clock):
    visit = go(asha, clock, MONDAY)
    path = f"{VISITS}/{visit['id']}/entry"
    assert asha.get(path).status_code == 200
    clock(MONDAY + timedelta(days=31))
    assert asha.get(VISITS).json()["history"][0]["photos"] == []
    assert asha.get(path).status_code == 404
    second = go(asha, clock, MONDAY + timedelta(days=32), seed=9)
    assert second["photos"] == ["entry", "exit"]
    assert asha.delete(f"{VISITS}/photos").json()["history"][0]["photos"] == []


def test_the_database_cannot_be_filled(asha, clock, monkeypatch):
    clock(MONDAY)
    monkeypatch.setattr(visits, "MOST_STORED_BYTES", 0)
    assert enter(asha).json()["detail"] == visits.NO_ROOM


# Tickets


def test_a_ticket_works_once_soon_and_for_its_owner(asha, clock):
    clock(MONDAY)
    old = ticket(asha)
    clock(MONDAY + timedelta(minutes=4))
    assert enter(asha, using=old).json()["detail"] == visits.LATE_TICKET
    asha_again = as_vikram(asha)
    his = ticket(asha)
    asha_again()
    assert enter(asha, using=his).json()["detail"] == visits.LATE_TICKET
    good = ticket(asha)
    visit = enter(asha, using=good).json()["open"]
    reused = send(asha, f"{VISITS}/{visit['id']}/leave", picture(2), using=good)
    assert reused.json()["detail"] == visits.LATE_TICKET


# Places


def test_the_first_visit_can_remember_the_gym(asha, clock):
    visit = go(asha, clock, MONDAY, place=GYM, remember="true")
    assert visit["place"] == "near" and visit["xp"] == visits.XP_WITH_PLACE
    assert asha.get(VISITS).json()["gym_saved"]
    tuesday = go(asha, clock, MONDAY + timedelta(days=1), seed=5, place=NEXT_DOOR)
    assert tuesday["place"] == "near" and tuesday["xp"] == visits.XP_WITH_PLACE


def test_far_from_the_gym_is_saved_and_earns_nothing(asha, clock):
    go(asha, clock, MONDAY, place=GYM, remember="true")
    away = go(asha, clock, MONDAY + timedelta(days=1), seed=5, place=ACROSS_TOWN)
    assert away["place"] == "far" and away["xp"] == 0 and away["state"] == "done"


def test_a_vague_or_missing_position_is_never_held_against_anyone(asha, clock):
    go(asha, clock, MONDAY, place=GYM, remember="true")
    vague = go(
        asha, clock, MONDAY + timedelta(days=1), seed=5, place=ACROSS_TOWN | {"accuracy": 900}
    )
    assert vague["place"] == "unknown" and vague["xp"] == visits.XP_PHOTO_ONLY


def test_only_the_distance_is_kept(asha, clock):
    go(asha, clock, MONDAY, place=GYM, remember="true")
    with get_pool().connection() as connection:
        row = connection.execute("select * from visits").fetchone()
    assert row["entry_metres"] == 0 and not {"latitude", "longitude"} & set(row)
    assert not asha.delete(f"{VISITS}/gym").json()["gym_saved"]


@pytest.mark.parametrize("place", [{"latitude": 91}, {"longitude": 200}, {"accuracy": -1}])
def test_impossible_places_are_refused(asha, clock, place):
    clock(MONDAY)
    assert enter(asha, place=GYM | place).status_code == 422


# Rest, and the mentor


def test_a_rest_day_never_locks_anybody_inside(asha, clock):
    clock(MONDAY)
    visit = enter(asha).json()["open"]
    with get_pool().connection() as connection:
        rest(connection)
    clock(MONDAY + timedelta(minutes=30))
    assert leave(asha, visit).status_code == 200


def rest(connection):
    """Every player rests on the clock's day."""
    connection.execute(
        "insert into rest_days (player_id, day) select id, %s from players", [MONDAY.date()]
    )


def test_a_resting_player_cannot_check_in(asha, clock):
    clock(MONDAY)
    with get_pool().connection() as connection:
        rest(connection)
    answer = enter(asha)
    assert answer.status_code == 409 and answer.json()["detail"] == visits.RESTING


def ask_mentor(client, sarvam):
    assert client.post("/api/v1/companion/gym").status_code == 200
    return sarvam.prompts[-1]


def test_the_mentor_hears_about_a_short_visit_but_never_the_place(asha, clock, sarvam):
    interview(asha)
    go(asha, clock, MONDAY, minutes=4, place=GYM, remember="true")
    said = ask_mentor(asha, sarvam)
    assert "walked out after 4 minutes" in said and "Roast the escape" in said
    assert "17.44" not in said and "metres" not in said


def test_visits_are_roasted_without_a_plan_too(asha, clock, sarvam):
    assert asha.post("/api/v1/companion/gym").status_code == 409
    clock(MONDAY)
    visit = enter(asha).json()["open"]
    clock(MONDAY + timedelta(minutes=9))
    assert "9 minutes ago" in ask_mentor(asha, sarvam)
    clock(MONDAY + timedelta(minutes=50))
    leave(asha, visit)
    assert "checked out after 50 minutes" in ask_mentor(asha, sarvam)


def test_a_logged_workout_has_the_last_word(asha, clock, sarvam):
    interview(asha)
    clock(MONDAY - timedelta(minutes=5))
    visit = enter(asha).json()["open"]
    lift(asha, clock, MONDAY)
    left = leave(asha, visit).json()["visit"]
    assert left["workout"]["name"] == "Push" and left["workout"]["sets"] > 0
    said = ask_mentor(asha, sarvam)
    assert "Admit defeat" in said and "checked out after 45 minutes" in said


def test_nobody_is_roasted_after_leaving_in_pain(asha, clock, sarvam):
    go(asha, clock, MONDAY, minutes=4)
    asked = len(sarvam.prompts)
    assert asha.post("/api/v1/rest").json()["score"]["resting_today"]
    assert asha.post("/api/v1/companion/gym").status_code == 409
    assert len(sarvam.prompts) == asked
