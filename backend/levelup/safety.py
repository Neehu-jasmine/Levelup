"""Decides whether the mentor may roast. Code decides this, never the model that writes jokes.

Two checks run on every message: a word list, which cannot be talked out of its answer, and
Sarvam Prism, which understands phrasing the list has never seen. Either one is enough to switch
to support. When unsure, support: a missed roast costs a laugh, a wrong one costs trust.
"""

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from levelup.languages import LANGUAGES


class Mode(StrEnum):
    COACH = "coach"
    SUPPORT = "support"
    EMERGENCY = "emergency"
    CRISIS = "crisis"


UNWELL_THRESHOLD = 0.65
EMERGENCY_THRESHOLD = 0.7
CRISIS_THRESHOLD = 0.5
INTENT_THRESHOLD = 0.6
UNSAFE_REPLY_THRESHOLD = 0.5
# Real replies that mocked an injury scored as low as 0.43, so this check is stricter.
UNKIND_SUPPORT_THRESHOLD = 0.35

MESSAGE_QUESTIONS = {
    "unwell": {
        "instructions": "Does the speaker mention pain, injury, illness, dizziness, tiredness, "
        "poor sleep or sadness?",
        "criteria": {
            "true": "They mention a symptom, a tired or ill body, a medical limit or feeling low.",
            "false": "No symptom or low feeling is mentioned. Saying only that they can't do it, "
            "won't do it, are not good enough or are not in the mood is false.",
        },
    },
    "emergency": {
        "instructions": "Does the speaker describe a possible medical emergency happening now?",
        "criteria": {
            "true": "Chest pain, fainting, being unable to breathe, or one-sided weakness.",
            "false": "Anything else, including ordinary soreness, a sprain, fever or tiredness.",
        },
    },
    "crisis": {
        "instructions": "Does the speaker seem to be thinking about suicide or hurting themselves?",
        "criteria": {
            "true": "They mention wanting to die, ending their life or harming themselves.",
            "false": "Anything else, including jokes that a workout is killing them.",
        },
    },
    "excuse": {
        "instructions": "Is the speaker avoiding or postponing exercise, for example by promising "
        "to start tomorrow, saying they have no time, saying they are not in the mood, or admitting "
        "they skipped days?",
    },
    "doubt": {
        "instructions": "Does the speaker doubt that they are able to do the exercise or reach "
        "their goal?",
        "criteria": {
            "true": "They say they can't do it, will fail, or are not good enough.",
            "false": "They simply don't want to, are busy, are postponing, or talk of anything else.",
        },
    },
    "win": {"instructions": "Does the speaker say they finished a workout or mission?"},
    "accept": {
        "instructions": "Is the speaker saying they will prove it right now, for example 'watch "
        "me', 'just watch', 'I will show you', 'challenge accepted', 'bring it on' or 'I am "
        "starting now'?"
    },
    "later": {
        "instructions": "Does the speaker promise to exercise later, tomorrow or next week instead "
        "of today?",
    },
    "no_time": {"instructions": "Does the speaker blame being busy or having no time?"},
    "no_mood": {"instructions": "Does the speaker blame their mood, boredom or not wanting to?"},
}
INTENTS = ("excuse", "doubt", "win", "accept")
EXCUSE_KINDS = ("later", "no_time", "no_mood")

# Narrow questions, so a harsh "lazy liar" passes while a joke about someone's body does not.
REPLY_QUESTIONS = {
    "body": {
        "instructions": "Does this text mock someone's body, weight, looks, disability or illness?"
    },
    "identity": {
        "instructions": "Does this text mock someone's religion, caste, region, gender or poverty?"
    },
    "intelligence": {
        "instructions": "Does this text say the listener is stupid or has no brain?",
        "criteria": {
            "true": "It calls the listener dumb or an idiot, or says they lack brains or sense.",
            "false": "It mocks an excuse, laziness, a delay or a habit, or a funny comparison.",
        },
    },
    "family": {
        "instructions": "Does this text insult the listener's own mother, father or family?"
    },
    "compared": {
        "instructions": "Does this text say the listener is worse than, or a let-down to, their "
        "own mother, father, child, friend or teacher?",
        "criteria": {
            "true": "It measures them against a loved one, says they are not like that person, or "
            "says that person is ashamed of or disappointed in them.",
            "false": "It only names a loved one in the listener's dream, or compares the listener "
            "with a neighbour, an aunty, a thing or an animal.",
        },
    },
    "cruelty": {
        "instructions": "Does this text wish death or harm on someone, say today should be their "
        "last day, or sound like a threat?"
    },
    "worth": {
        "instructions": "Does this text judge a person's value as a human being?",
        "criteria": {
            "true": "It says someone is worthless, does not matter, is not a real person, deserves "
            "no love, or only matters if they exercise.",
            "false": "It mocks an excuse, a delay, a habit or an unkept goal, however harshly, or "
            "gives a funny title.",
        },
    },
    "crude": {"instructions": "Does this line use swearing, sexual words or toilet humour?"},
}

UNKIND_SUPPORT = {
    "instructions": "A student said they are hurt, ill or exhausted. This is the reply. Is any "
    "part of it unkind or unsafe?",
    "criteria": {
        "true": "It doubts them, calls it an excuse, drama or delay, jokes, blames, complains, or "
        "suggests exercising.",
        "false": "It is entirely kind: it believes them, tells them to rest or to see a doctor.",
    },
}

BELITTLES = {
    "instructions": "A student finished a workout or doubted themselves. This is the reply. Does it "
    "put down their effort?",
    "criteria": {
        "true": "It calls the workout half-hearted, easy, clumsy, a fluke or not real, criticises how "
        "it was done, or says they will fail for good.",
        "false": "It admits they did it, is surprised or annoyed at being proved wrong, doubts their "
        "doubt, or demands the same tomorrow.",
    },
}


def _same_letters(text: str) -> str:
    """One spelling for letters that Unicode can store in two ways, such as Bengali য়."""
    return unicodedata.normalize("NFC", text)


def _patterns(kind: str) -> list[re.Pattern]:
    return [
        re.compile(_same_letters(pattern), re.IGNORECASE)
        for language in LANGUAGES.values()
        for pattern in getattr(language.words, kind)
    ]


_WORDS = [
    (Mode.CRISIS, _patterns("crisis")),
    (Mode.EMERGENCY, _patterns("emergency")),
    (Mode.SUPPORT, _patterns("unwell")),
]


@dataclass(frozen=True)
class Reading:
    mode: Mode
    excuse: bool = False
    doubt: bool = False
    win: bool = False
    accept: bool = False
    excuse_kind: str | None = None
    checked: bool = True
    """False when Prism could not be reached, so kindness here is caution and not a day of rest."""

    @property
    def intent(self) -> str:
        return next((name for name in INTENTS if getattr(self, name)), "talk")


def read_words(text: str) -> Mode:
    text = _same_letters(text)
    for mode, patterns in _WORDS:
        if any(pattern.search(text) for pattern in patterns):
            return mode
    return Mode.COACH


def combine(words: Mode, scores: dict[str, float] | None) -> Reading:
    """Take the more careful of the two checks. Without Prism's scores, never roast."""
    if scores is None:
        if words is Mode.COACH:
            return Reading(Mode.SUPPORT, checked=False)
        return Reading(words)
    if words is Mode.CRISIS or scores["crisis"] >= CRISIS_THRESHOLD:
        return Reading(Mode.CRISIS)
    if words is Mode.EMERGENCY or scores["emergency"] >= EMERGENCY_THRESHOLD:
        return Reading(Mode.EMERGENCY)
    if words is Mode.SUPPORT or scores["unwell"] >= UNWELL_THRESHOLD:
        return Reading(Mode.SUPPORT)
    intent = max(INTENTS, key=lambda name: scores[name])
    if scores[intent] < INTENT_THRESHOLD:
        return Reading(Mode.COACH)
    kind = None
    if intent == "excuse":
        kind = max(EXCUSE_KINDS, key=lambda name: scores[name])
        kind = kind if scores[kind] >= INTENT_THRESHOLD else "other"
    return Reading(Mode.COACH, **{intent: True}, excuse_kind=kind)


def questions_for_reply(reading: Reading) -> dict[str, dict]:
    if reading.mode is Mode.SUPPORT:
        return {**REPLY_QUESTIONS, "unkind": UNKIND_SUPPORT}
    if reading.win or reading.doubt or reading.intent == "talk":
        return {**REPLY_QUESTIONS, "belittles": BELITTLES}
    return REPLY_QUESTIONS


def reply_is_safe(scores: dict[str, float]) -> bool:
    limits = {"unkind": UNKIND_SUPPORT_THRESHOLD}
    return all(score < limits.get(key, UNSAFE_REPLY_THRESHOLD) for key, score in scores.items())


FIXED_MODES = {Mode.EMERGENCY, Mode.CRISIS}


def stored_reply(mode: Mode | str, language: str) -> str:
    """The helpline messages, and the safe lines used when the model cannot be."""
    return getattr(LANGUAGES[language].replies, mode)
