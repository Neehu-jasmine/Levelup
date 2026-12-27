"""How each language is heard, written, spoken and kept safe. One file each in backend/languages/.

Hinglish is not a language in Sarvam's API. It is Hindi with `codemix` transcription and a reply
that keeps Hindi in Devanagari and English in Latin letters, because romanised Hindi sounds worse.
"""

import unicodedata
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
    cheer: str
    cheer_win: str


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


# The name Unicode gives each script. Every language here may also borrow English words.
SCRIPTS = {
    "en-IN": "LATIN",
    "hi-IN": "DEVANAGARI",
    "mr-IN": "DEVANAGARI",
    "te-IN": "TELUGU",
    "ta-IN": "TAMIL",
    "kn-IN": "KANNADA",
    "ml-IN": "MALAYALAM",
    "bn-IN": "BENGALI",
    "gu-IN": "GUJARATI",
    "pa-IN": "GURMUKHI",
    "od-IN": "ORIYA",
}


def well_formed(text: str, language: Language) -> bool:
    """False when a line has letters from a stray script, or a vowel sign with nothing to sit on.

    Open models sometimes drop a Russian word or a broken syllable into an Indian language.
    """
    allowed = ("LATIN", SCRIPTS[language.code])
    before = " "
    for character in text:
        name = unicodedata.name(character, "")
        if character.isalpha() and not name.startswith(allowed):
            return False
        if " VOWEL SIGN " in name and (before == " " or before.endswith("SIGN ANUSVARA")):
            return False
        before = " " if character.isspace() else name
    return True
