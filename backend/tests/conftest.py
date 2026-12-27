import json
import os
from datetime import UTC, datetime

import psycopg
import pytest
from fastapi.testclient import TestClient

from levelup import guests, main, players
from levelup.companion import Companion
from levelup.db import get_pool
from levelup.sarvam import Heard, SarvamError
from levelup.settings import get_settings

CALM = {
    "unwell": 0.05,
    "only_tired": 0.02,
    "loss": 0.01,
    "emergency": 0.01,
    "crisis": 0.01,
    "excuse": 0.05,
    "doubt": 0.02,
    "win": 0.02,
    "accept": 0.02,
    "later": 0.05,
    "no_time": 0.02,
    "no_mood": 0.02,
    "weather": 0.02,
    "no_equipment": 0.02,
    "no_space": 0.02,
    "asks": 0.02,
    "about_body": 0.02,
    "hard_time": 0.02,
    "unsafe": 0.02,
    "personal": 0.02,
    "reckless": 0.02,
}


class FakeSarvam:
    """Stands in for Sarvam so tests are free, offline and repeatable."""

    def __init__(self):
        self.heard = "I will start tomorrow"
        self.message_scores = {**CALM, "excuse": 0.95, "later": 0.9}
        self.reply_scores = [{"body": 0.05, "crude": 0.02}]
        self.order: dict | str = {"do": "chat"}
        self.picks: list[tuple[str, dict]] = []
        self.language = (None, 0)
        """What Saaras says it heard, and how sure it is."""
        self.warmed = 0
        self.lines = ["Tomorrow has resigned. Shoes on!"]
        self.dictated = ("I will run a 5K by March", "")
        self.page: dict = {"resolutions": []}
        self.models: list[str] = []
        self.broken: set[str] = set()
        self.prompts: list[str] = []
        self.asked: list[set[str]] = []
        self.spoken: list[tuple] = []

    def _maybe_fail(self, step):
        if step in self.broken:
            raise SarvamError(step, out_of_credits="credits" in self.broken)

    def hear(self, audio, mime, language, keyterms):
        self._maybe_fail("hear")
        return self.heard

    def catch(self, audio, mime, keyterms):
        return Heard(self.hear(audio, mime, None, keyterms), *self.language)

    def warm(self):
        self.warmed += 1

    def pick_tools(self, system, user, tools, earlier=()):
        self._maybe_fail("pick_tools")
        self.router = system
        self.tools = tools
        return [(name, json.dumps(arguments)) for name, arguments in self.picks]

    def dictate(self, audio, mime, language, rules):
        self._maybe_fail("dictate")
        self.rules = rules
        return self.dictated

    def read_page(self, picture, mime, fields):
        self._maybe_fail("read_page")
        return self.page

    def judge(self, text, questions):
        self._maybe_fail("judge")
        self.asked.append(set(questions))
        if "unwell" in questions or "personal" in questions:
            return self.message_scores
        return self.reply_scores.pop(0) if len(self.reply_scores) > 1 else self.reply_scores[0]

    def talk(self, system, user, earlier=(), model="talk", temperature=None):
        self._maybe_fail("talk")
        if temperature == 0:
            self.orders = system
            return self.order if isinstance(self.order, str) else json.dumps(self.order)
        self.earlier = earlier
        self.prompts.append(system)
        self.models.append(model)
        return self.lines.pop(0) if len(self.lines) > 1 else self.lines[0]

    def translate(self, text, source, target):
        self._maybe_fail("translate")
        return f"{text} [{source.code} to {target.code}]".replace("[", "").replace("]", "")

    def romanise(self, text):
        self._maybe_fail("romanise")
        return "romanised"

    def speak(self, text, language, voice):
        self._maybe_fail("speak")
        self.spoken.append((text, language, voice))
        return (part for part in (b"mp3-", b"bytes"))


@pytest.fixture
def sarvam():
    return FakeSarvam()


@pytest.fixture
def companion(sarvam):
    return Companion(sarvam)


@pytest.fixture(scope="session")
def database():
    """A throwaway database beside the development one, so tests never touch real data."""
    home = os.environ.get("TEST_DATABASE_URL", get_settings().database_url)
    with psycopg.connect(home, autocommit=True) as admin:
        admin.execute("drop database if exists levelup_test with (force)")
        admin.execute("create database levelup_test")
        settings = get_settings()
        settings.database_url = psycopg.conninfo.make_conninfo(home, dbname="levelup_test")
        yield
        get_pool().close()
        admin.execute("drop database levelup_test with (force)")


@pytest.fixture
def client(database, companion):
    main.waiting_audio.clear()
    guests.newcomers.clear()
    main.app.dependency_overrides[main.get_companion] = lambda: companion
    with TestClient(main.app) as client:
        with get_pool().connection() as connection:
            connection.execute("truncate players cascade")
        yield client
    main.app.dependency_overrides.clear()


ASHA = {
    "universe": "naruto",
    "nickname": "Asha",
    "language": "english",
    "roast_level": 3,
    "goal": "habit",
    "fitness_level": "beginner",
    "session_minutes": 10,
    "age_band": "adult",
    "limits": ["knee"],
}


@pytest.fixture
def player(client):
    """A client that is signed in as Asha."""
    assert client.post("/api/v1/players", json=ASHA).status_code == 201
    return client


@pytest.fixture
def new_client(client):
    """Makes more players, each on a device of their own."""

    def join(answers):
        other = TestClient(main.app)
        assert other.post("/api/v1/players", json=answers).status_code == 201
        return other

    return join


MONDAY = datetime(2026, 12, 7, 6, tzinfo=UTC)


@pytest.fixture
def clock(monkeypatch):
    def move(moment):
        monkeypatch.setattr(players, "now", lambda: moment)

    move(MONDAY)
    return move


@pytest.fixture
def asha(clock, player):
    """Asha, who joined on a Monday."""
    return player
