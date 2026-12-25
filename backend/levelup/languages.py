"""How each language is heard, written, spoken and kept safe. One file each in backend/languages/.

Hinglish is not a language in Sarvam's API. It is Hindi with `codemix` transcription and a reply
that keeps Hindi in Devanagari and English in Latin letters, because romanised Hindi sounds worse.
"""

from typing import Literal, get_args

import yaml
from pydantic import BaseModel, ConfigDict

from levelup.settings import BACKEND_DIR

LanguageCode = Literal[
    "english",
    "hinglish",
    "hindi",
    "telugu",
    "tamil",
    "kannada",
    "malayalam",
    "marathi",
    "bengali",
    "gujarati",
    "punjabi",
    "odia",
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DangerWords(Strict):
    """Patterns that must stop a roast. Every language's words are checked on every message."""

    crisis: list[str] = []
    emergency: list[str] = []
    unwell: list[str] = []


class StoredReplies(Strict):
    emergency: str
    crisis: str
    coach: str
    support: str
    win: str
    accept: str


class Language(Strict):
    code: str
    """What Sarvam calls it."""
    transcription: Literal["transcribe", "codemix"]
    writing_rule: str
    gendered: list[str] = []
    """Patterns for words that show whether the listener is a man or a woman."""
    romanise_caption: bool = False
    words: DangerWords = DangerWords()
    replies: StoredReplies


def _load(name: str) -> Language:
    text = (BACKEND_DIR / "languages" / f"{name}.yaml").read_text(encoding="utf-8")
    return Language.model_validate(yaml.safe_load(text))


LANGUAGES: dict[str, Language] = {name: _load(name) for name in get_args(LanguageCode)}
