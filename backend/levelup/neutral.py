"""Finds wording that guesses whether the player is a man or a woman.

Nobody is asked, so a mentor must not guess. Some Indian languages show it in the verb: "you are
going" differs for a man and a woman. Those forms are listed in each language's file.
"""

import re
from functools import lru_cache
from unicodedata import normalize

from levelup.languages import LANGUAGES

WORD_END = r"(?=[\s।.,!?;:'\"…-]|$)"
SENTENCE = re.compile(r"[^।.!?]+[।.!?]*\s*")
FEWEST_SENTENCES = 2


@lru_cache
def _patterns(language: str) -> list[re.Pattern[str]]:
    return [
        re.compile(rf"(?<!\S)(?:{normalize('NFC', form)}){WORD_END}")
        for form in LANGUAGES[language].gendered
    ]


def guesses(text: str, language: str) -> list[str]:
    """The words that show a gender, or an empty list."""
    text = re.sub(r"['\"‘’“”]", " ", normalize("NFC", text))
    return [found[0] for pattern in _patterns(language) for found in pattern.finditer(text)]


def drop_guesses(text: str, language: str) -> str:
    """Leave out sentences that guess, if enough is left to say."""
    kept = [part for part in SENTENCE.findall(text) if not guesses(part, language)]
    return "".join(kept).strip() if len(kept) >= FEWEST_SENTENCES else text
