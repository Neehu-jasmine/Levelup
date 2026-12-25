"""How each of the four languages is heard, written and spoken.

Hinglish is not a language in Sarvam's API. It is Hindi with `codemix` transcription and a reply
that keeps Hindi in Devanagari and English in Latin letters, because romanised Hindi sounds worse.
"""

from dataclasses import dataclass
from typing import Literal

LanguageCode = Literal["english", "hindi", "telugu", "hinglish"]


@dataclass(frozen=True)
class Language:
    sarvam_code: str
    transcription_mode: str
    writing_rule: str
    romanise_caption: bool = False


LANGUAGES: dict[str, Language] = {
    "english": Language("en-IN", "transcribe", "casual Indian English"),
    "hindi": Language(
        "hi-IN",
        "transcribe",
        "everyday spoken Hindi in Devanagari. Never use a verb form that shows the student's "
        "gender: write commands (उठो, करो) and 'तुमने ... किया' sentences, "
        "not रहे हो, रही हो, करोगे or करोगी",
    ),
    "telugu": Language(
        "te-IN",
        "transcribe",
        "casual spoken Telugu in Telugu script, as friends in Hyderabad talk, not bookish. "
        "Common English words such as phone or workout may stay in English letters. "
        "Never call the student అమ్మా, బాబూ, రా or anything else that shows gender",
    ),
    "hinglish": Language(
        "hi-IN",
        "codemix",
        "natural Hinglish: Hindi words in Devanagari, English words in English letters. "
        "Never write Hindi in English letters. Never use a verb form that shows the student's "
        "gender: write commands (उठो, करो) and 'तुमने ... किया' sentences, "
        "not रहे हो, रही हो, करोगे or करोगी",
        romanise_caption=True,
    ),
}
