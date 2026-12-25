import pytest
from fastapi.testclient import TestClient

from levelup import main
from levelup.companion import Companion
from levelup.sarvam import SarvamError

CALM = {"unwell": 0.05, "emergency": 0.01, "crisis": 0.01, "excuse": 0.05}


class FakeSarvam:
    """Stands in for Sarvam so tests are free, offline and repeatable."""

    def __init__(self):
        self.heard = "I will start tomorrow"
        self.message_scores = {**CALM, "excuse": 0.95}
        self.reply_scores = [{"attacks_person": 0.05, "crude": 0.02}]
        self.lines = ["Tomorrow has resigned. Shoes on!"]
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

    def judge(self, text, questions):
        self._maybe_fail("judge")
        self.asked.append(set(questions))
        if "unwell" in questions:
            return self.message_scores
        return self.reply_scores.pop(0) if len(self.reply_scores) > 1 else self.reply_scores[0]

    def talk(self, system, user):
        self._maybe_fail("talk")
        self.prompts.append(system)
        return self.lines.pop(0) if len(self.lines) > 1 else self.lines[0]

    def romanise(self, text):
        self._maybe_fail("romanise")
        return "romanised"

    def speak(self, text, language, voice):
        self._maybe_fail("speak")
        self.spoken.append((text, language, voice))
        return iter([b"mp3-", b"bytes"])


@pytest.fixture
def sarvam():
    return FakeSarvam()


@pytest.fixture
def companion(sarvam):
    return Companion(sarvam)


@pytest.fixture
def client(companion):
    main.waiting_audio.clear()
    main.app.dependency_overrides[main.get_companion] = lambda: companion
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()
