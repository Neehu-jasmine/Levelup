"""Universe packs: the only place that knows a universe's names, mentor and voices."""

from functools import lru_cache
from typing import Literal

import yaml
from pydantic import Field

from levelup.languages import LANGUAGES, LanguageCode, Strict
from levelup.settings import BACKEND_DIR


class Voice(Strict):
    model: str
    speaker: str
    pitch: float = Field(ge=-0.5, le=0.5)
    pace: float = Field(ge=0.5, le=2)
    loudness: float = Field(ge=0.1, le=2.5)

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
