"""Universe packs: the only place that knows a universe's names, mentor and voices."""

from functools import lru_cache
from typing import Literal

import yaml
from pydantic import Field

from levelup.languages import LANGUAGES, LanguageCode, Strict
from levelup.safety import Tone
from levelup.settings import BACKEND_DIR

TONES = {
    Tone.ROAST: (1.08, 0.0, 1.0, 0.8),
    Tone.HYPE: (1.1, 0.08, 1.15, 0.9),
    Tone.COACH: (1.0, 0.0, 1.0, 0.5),
}
"""Times the pace, plus the pitch, times the loudness, and the temperature."""


class Voice(Strict):
    model: str
    speaker: str
    pitch: float = Field(ge=-0.5, le=0.5)
    pace: float = Field(ge=0.5, le=2)
    loudness: float = Field(ge=0.1, le=2.5)
    temperature: float = Field(default=0.6, ge=0.01, le=1)
    """How lively the delivery is. These four are all the controls that Bulbul has: there are no
    settings or tags for an emotion, so each tone of voice below is made from them."""

    def toned(self, tone: Tone) -> "Voice":
        """The same mentor in another mood."""
        if tone is Tone.SUPPORT:
            return self.softened()
        faster, higher, louder, lively = TONES[tone]
        return self.model_copy(
            update={
                "pace": round(min(self.pace * faster, 2), 2),
                "pitch": round(min(self.pitch + higher, 0.5), 2),
                "loudness": round(min(self.loudness * louder, 2.5), 2),
                "temperature": lively,
            }
        )

    def softened(self) -> "Voice":
        """The same mentor, speaking gently. Used whenever someone is unwell."""
        return self.model_copy(update={"pitch": 0.0, "pace": 0.95, "loudness": 1.0})


class Mentor(Strict):
    name: str
    character: str
    humour: str
    setting: str
    examples: dict[LanguageCode, list[str]] = Field(min_length=len(LANGUAGES))


class MissionStory(Strict):
    title: str
    briefing: str


class Badge(Strict):
    name: str
    story: str


class Boss(Strict):
    name: str
    story: str


class Comeback(Strict):
    title: str
    greeting: dict[LanguageCode, str] = Field(min_length=len(LANGUAGES))


class Pack(Strict):
    slug: str
    universe: str
    student_title: str
    ranks: list[str] = Field(min_length=5, max_length=5)
    greeting: dict[LanguageCode, str] = Field(min_length=len(LANGUAGES))
    missions: dict[Literal["strength", "stamina", "mobility"], MissionStory] = Field(min_length=3)
    badges: dict[str, Badge] = Field(min_length=15)
    challenges: dict[str, str] = Field(min_length=6)
    boss: Boss
    comeback: Comeback
    mentor: Mentor
    voices: dict[LanguageCode, Voice] = Field(min_length=len(LANGUAGES))
    keyterms: list[str] = Field(max_length=50)


@lru_cache
def load_packs() -> dict[str, Pack]:
    packs = [
        Pack.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        for path in sorted((BACKEND_DIR / "packs").glob("*.yaml"))
    ]
    return {pack.slug: pack for pack in packs}
