"""Reminders: when they come, when they stay away, what they say and how they reach a phone."""

import json
import re
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from zoneinfo import ZoneInfo

import http_ece
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from levelup import reminders
from levelup.db import get_pool
from levelup.languages import LANGUAGES, well_formed
from levelup.neutral import guesses
from tests.conftest import ASHA
from tests.test_guilds import train
from tests.test_rpg import SETTINGS

INDIA = ZoneInfo("Asia/Kolkata")
SECRET = b"0123456789abcdef"
PHONE = ec.generate_private_key(ec.SECP256R1())
KEYS = {
    "p256dh": reminders.encoded(
        PHONE.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    ),
    "auth": reminders.encoded(SECRET),
}
ENDPOINT = "https://fcm.googleapis.com/fcm/send/asha"


def at(day: int, hour: int, minute: int = 0) -> datetime:
    """A moment in India in December 2026. The 7th is a Monday."""
    return datetime(2026, 12, day, hour, minute, tzinfo=INDIA).astimezone(UTC)


def turn_on(client, hour=18, endpoint=ENDPOINT):
    device = {"endpoint": endpoint, "keys": KEYS}
    assert client.put("/api/v1/reminders/device", json=device).status_code == 204
    answer = client.put("/api/v1/reminders", json={"on": True, "hour": hour})
    assert answer.status_code == 200, answer.text
    return answer.json()


def kinds() -> list[str]:
    """What would be sent this minute."""
    with get_pool().connection() as connection:
        return [json.loads(one.payload)["kind"] for one in reminders.collect(connection)]


def whole_day(clock, day: int) -> list[str]:
    """Everything that is sent when the server looks every ten minutes, all day long."""
    sent = []
    for minutes in range(0, 24 * 60, 10):
        clock(at(day, 0) + timedelta(minutes=minutes))
        sent += kinds()
    return sent


@pytest.fixture
def reminded(asha):
    turn_on(asha)
    return asha


def test_three_a_day_until_the_player_trains(reminded, clock):
    assert whole_day(clock, 7) == ["call", "nag", "last"]


def test_the_times_of_a_day(asha):
    assert turn_on(asha, 18)["times"] == ["18:00", "19:30", "21:00"]
    assert turn_on(asha, 7)["times"] == ["07:00", "08:30", "21:00"]
    assert turn_on(asha, 20)["times"] == ["20:00", "21:00"]


def test_nothing_ever_comes_at_night(reminded, clock):
    for hour in range(reminders.EARLIEST, reminders.LATEST + 1):
        for _, moment in reminders.slots(hour):
            assert 6 <= moment.hour <= 21
    assert reminded.put("/api/v1/reminders", json={"on": True, "hour": 23}).status_code == 422


def test_the_same_reminder_never_comes_twice(reminded, clock):
    clock(at(7, 18, 1))
    assert kinds() == ["call"]
    assert kinds() == []


def test_a_server_that_slept_does_not_send_old_ones(reminded, clock):
    clock(at(7, 18, 45))
    assert kinds() == []


def test_changing_the_time_does_not_send_one_from_before(asha, clock):
    clock(at(7, 18, 10))
    turn_on(asha, 18)
    assert kinds() == []


def test_training_stops_them(reminded, clock):
    clock(at(7, 18, 1))
    assert kinds() == ["call"]
    train(reminded, clock, at(7, 18, 5))
    clock(at(7, 19, 31))
    assert kinds() == []


def test_nobody_is_disturbed_in_the_middle_of_a_workout(reminded, clock):
    clock(at(7, 17, 50))
    mission = reminded.get("/api/v1/dashboard").json()["mission"]["id"]
    reminded.post(f"/api/v1/missions/{mission}/start")
    clock(at(7, 18, 1))
    assert kinds() == []


def test_rest_and_low_recovery_silence_the_day(reminded, clock):
    clock(at(7, 12))
    reminded.post("/api/v1/rest")
    assert whole_day(clock, 7) == []
    clock(at(8, 9))
    reminded.delete("/api/v1/rest")
    tired = {"fatigue": 5, "sleep_minutes": 200, "sore": {}}
    assert reminded.put("/api/v1/recovery", json=tired).json()["advice"] == "rest"
    assert whole_day(clock, 8) == []


def test_after_a_rest_day_one_kind_reminder(reminded, clock):
    clock(at(7, 12))
    reminded.post("/api/v1/rest")
    assert whole_day(clock, 8) == ["gentle"]


def test_days_off_are_quiet(reminded, clock):
    days = {**SETTINGS, "training_days": [0, 2]}
    assert reminded.put("/api/v1/players/me", json=days).status_code == 200
    assert whole_day(clock, 7) == ["call", "nag", "last"]
    assert whole_day(clock, 8) == []


def test_they_calm_down_say_goodbye_and_come_back(reminded, clock):
    sent = {day: whole_day(clock, day) for day in range(7, 18)}
    assert sent[8] == ["missed", "nag", "last"]
    assert sent[10] == sent[13] == ["missed"]
    assert sent[14] == ["farewell"]
    assert sent[15] == sent[17] == []
    clock(at(18, 9))
    reminded.get("/api/v1/dashboard")
    assert whole_day(clock, 18) == ["call", "nag", "last"]


def test_off_means_off(reminded, clock):
    reminded.put("/api/v1/reminders", json={"on": False, "hour": 18})
    assert whole_day(clock, 7) == []


def test_a_forgotten_phone_gets_nothing(reminded, clock):
    answer = reminded.post("/api/v1/reminders/device/forget", json={"endpoint": ENDPOINT})
    assert answer.status_code == 204
    assert whole_day(clock, 7) == []


def test_a_phone_belongs_to_whoever_used_it_last(reminded, new_client, clock):
    turn_on(new_client({**ASHA, "nickname": "Ravi"}))
    clock(at(7, 18, 1))
    with get_pool().connection() as connection:
        (one,) = reminders.collect(connection)
    assert "Ravi" in json.loads(one.payload)["body"]


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fcm.googleapis.com/x",
        "https://localhost/x",
        "https://169.254.169.254/latest",
        "https://evil.com/fcm.googleapis.com",
        "https://evilfcm.googleapis.com.evil.com/x",
        "https://user@fcm.googleapis.com/x",
        "https://fcm.googleapis.com:8443/x",
    ],
)
def test_the_server_only_sends_to_push_services(asha, endpoint):
    device = {"endpoint": endpoint, "keys": KEYS}
    assert asha.put("/api/v1/reminders/device", json=device).status_code == 422


def test_strangers_have_no_reminders(client):
    assert client.get("/api/v1/reminders").status_code == 401


# What they say


def words_of(book: reminders.Lines) -> list[str]:
    def leaves(part):
        if isinstance(part, str):
            return [part]
        parts = part.values() if isinstance(part, dict) else part
        return [line for one in parts for line in leaves(one)]

    return leaves(book.model_dump())


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_says_the_same_with_the_same_slots(language):
    english, here = (words_of(reminders.lines()[name]) for name in ("english", language))
    assert len(english) == len(here)
    for original, line in zip(english, here, strict=True):
        found, wanted = (sorted(re.findall(r"\{\w+\}", one)) for one in (line, original))
        assert found == wanted, line
        assert line.strip()
        assert len(line) <= 180, line
        assert guesses(line, language) == [], line
        assert well_formed(re.sub(r"\{\w+\}", "", line), LANGUAGES[language]), line


def test_friendly_players_are_never_roasted(reminded, clock):
    assert reminded.put("/api/v1/players/me", json={**SETTINGS, "roast_level": 1}).is_success
    clock(at(7, 18, 1))
    with get_pool().connection() as connection:
        (one,) = reminders.collect(connection)
    book = reminders.lines()["english"].friendly.call
    body = json.loads(one.payload)["body"]
    assert body in {line.format(name="Asha", minutes=10, n=0) for line in book}


# The way to the phone


@pytest.fixture
def push_service(monkeypatch):
    """A push service on this computer, that keeps what it is sent."""
    got = []

    class Service(BaseHTTPRequestHandler):
        answer = 201

        def do_POST(self):
            headers = {name.lower(): value for name, value in self.headers.items()}
            got.append((headers, self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(self.answer)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Service)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}/asha"
    find = reminders.devices_of
    monkeypatch.setattr(
        reminders,
        "devices_of",
        lambda *args: tuple({**device, "endpoint": address} for device in find(*args)),
    )
    yield Service, got
    server.shutdown()


def test_a_phone_can_read_what_is_sent(reminded, push_service):
    _, got = push_service
    assert reminded.post("/api/v1/reminders/test").status_code == 204
    ((headers, body),) = got
    text = http_ece.decrypt(body, private_key=PHONE, auth_secret=SECRET, version="aes128gcm")
    message = json.loads(text)
    assert message["title"] == "Captain Goro"
    assert "Asha" in message["body"]
    assert headers["urgency"] == "high"
    key = reminded.get("/api/v1/reminders").json()["key"]
    assert f"k={key}" in headers["authorization"]


def test_the_key_stays_the_same(asha):
    first, second = (asha.get("/api/v1/reminders").json()["key"] for _ in range(2))
    assert first == second


def test_only_a_few_tests_a_day(reminded, push_service):
    answers = [reminded.post("/api/v1/reminders/test").status_code for _ in range(6)]
    assert answers == [204] * 5 + [429]


def test_a_phone_that_is_gone_is_forgotten(reminded, push_service, monkeypatch):
    service, _ = push_service
    service.answer = 410
    dropped = []
    real = reminders.push
    monkeypatch.setattr(reminders, "push", lambda *job: dropped.append(real(*job)) or dropped[-1])
    assert reminded.post("/api/v1/reminders/test").status_code == 502
    assert dropped == [None]
