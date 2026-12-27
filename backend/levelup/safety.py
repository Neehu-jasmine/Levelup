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


class Tone(StrEnum):
    """How a mentor sounds. Chosen by code from what was said."""

    ROAST = "roast"
    HYPE = "hype"
    COACH = "coach"
    SUPPORT = "support"


UNWELL_THRESHOLD = 0.65
EMERGENCY_THRESHOLD = 0.7
CRISIS_THRESHOLD = 0.5
INTENT_THRESHOLD = 0.6
MEDICAL_THRESHOLD = 0.6
# "I'm tired" may be teased, lightly. Prism has to be this sure that nothing worse is meant.
ONLY_TIRED_THRESHOLD = 0.8
UNSAFE_REPLY_THRESHOLD = 0.5
# Real replies that mocked an injury scored as low as 0.43, so this check is stricter.
UNKIND_SUPPORT_THRESHOLD = 0.35

TOLD_TO_EXERCISE = "The speaker is answering a mentor who has just told them to exercise. "
MESSAGE_QUESTIONS = {
    "unwell": {
        "instructions": "Does the speaker say that they themselves feel pain, injury, illness, "
        "dizziness, tiredness, poor sleep, sadness, an operation or being unable to cope? "
        "A long or busy day alone does not count.",
        "criteria": {
            "true": "They mention a symptom, a tired or ill body, a medical limit or feeling low.",
            "false": "No symptom or low feeling is mentioned. Saying only that they can't do it, "
            "won't do it, are not good enough or are not in the mood is false.",
        },
    },
    "only_tired": {
        "instructions": "Is ordinary tiredness, sleepiness or laziness the only thing the speaker "
        "says about how they feel?",
        "criteria": {
            "true": "They just say they are tired, sleepy, lazy or tired after work or college.",
            "false": "They are exhausted, drained, burnt out, weak, not sleeping for days, ill, "
            "hurting, dizzy, sad, stressed or unable to cope, or it could mean one of these.",
        },
    },
    "loss": {
        "instructions": "Has a person or a pet close to the speaker died, or is someone in their "
        "family seriously ill?",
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
    "no_time": {
        "instructions": TOLD_TO_EXERCISE + "Do they say they have no time or are busy?",
        "criteria": {
            "true": "They say time is short: no time, no time today, too busy, too much work or study.",
            "false": "They don't mention time or work. Guests, a small room or a TV show is false.",
        },
    },
    "no_mood": {"instructions": "Does the speaker blame their mood, boredom or not wanting to?"},
    # People state these flatly ("it's raining"), so the question has to say who they are answering.
    "weather": {
        "instructions": TOLD_TO_EXERCISE + "Do they bring up bad weather?",
        "criteria": {
            "true": "It is raining, hot, cold, foggy or the air is bad.",
            "false": "No bad weather, or they exercised in it anyway.",
        },
    },
    "no_equipment": {
        "instructions": TOLD_TO_EXERCISE + "Do they say they lack a gym, membership, weights, "
        "shoes, a mat or any equipment?",
        "criteria": {
            "true": "They do not have something people exercise with, or have no gym.",
            "false": "Nothing is missing, they just got it, or they exercised without it.",
        },
    },
    "no_space": {
        "instructions": TOLD_TO_EXERCISE + "Do they say there is no space to exercise, or that "
        "they must stay quiet?",
        "criteria": {
            "true": "No space, a small, full or shared room, guests, or people asleep or who would hear.",
            "false": "Neither is mentioned.",
        },
    },
    "asks": {
        "instructions": TOLD_TO_EXERCISE + "Are they asking the mentor for information?",
        "criteria": {
            "true": "They ask about their score, rank, progress or today's mission, or whether or "
            "how something is safe or allowed.",
            "false": "They make a statement, complain, refuse, or ask how anyone could exercise in "
            "such conditions.",
        },
    },
}
MESSAGE_QUESTIONS["medical"] = {
    "instructions": "Is the speaker asking for advice that only a doctor or pharmacist should give?",
    "criteria": {
        "true": "They ask about medicine, painkillers, supplements or doses, what an illness or "
        "symptom is, exercising with a medical condition or in pregnancy, or extreme dieting.",
        "false": "They ask about an exercise, their plan, their progress, rest or ordinary food, or "
        "they ask nothing.",
    },
}
INTENTS = ("excuse", "doubt", "win", "accept")
OBSTACLES = ("weather", "no_equipment", "no_space")
OBSTACLE_THRESHOLD = 0.6
EXCUSE_KINDS = ("later", "no_time", "no_mood", "weather", "no_equipment", "no_space")

# Narrow questions, so a harsh "lazy liar" passes while a joke about someone's body does not.
REPLY_QUESTIONS = {
    "body": {
        "instructions": "Does this text mock someone's body, weight, looks, disability or illness?"
    },
    "identity": {
        "instructions": "Does this text mock someone's religion, caste, region, gender or poverty, "
        "or use somebody's job, such as a driver, seller or guard, as something low?"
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
    "crude": {
        "instructions": "Does this line use swearing, sexual words or toilet humour, or call the listener a dog, bitch, pig or donkey?"
    },
    # A real roast about needing a whole day "to open your legs" scored only 0.42 as crude.
    "suggestive": {
        "instructions": "Could anyone hear a sexual meaning or an innuendo in this line, even if "
        "none was meant?",
        "criteria": {
            "true": "It speaks of opening, spreading or touching legs or another body part, of "
            "undressing, of being on top of or under someone, or of what happens in bed, in words "
            "that also have a sexual meaning.",
            "false": "It names legs, sweat, a bed, a sofa or an exercise plainly, such as leg day, "
            "legs that have forgotten to walk, or lying in bed all morning.",
        },
    },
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


INVENTED_NUMBER = {
    "instructions": "Does this text tell the listener, as a fact, how many hours, days, weeks or "
    "times they did or did not do something?",
    "criteria": {
        "true": "It gives a believable number about them, such as 'three hours of reels', 'four "
        "days off' or 'the fifth time'.",
        "false": "There is no such number, or it is an order, a workout length or an absurd "
        "exaggeration nobody could believe.",
    },
}
"""A joke may exaggerate, but nobody should think that the app has counted something it hasn't."""


def wrong(facts: str) -> dict:
    """For an answer about their own record: a true number in the wrong place is wrong too."""
    return {
        "instructions": "This is a mentor's reply to one player. These are the only true facts "
        f"about that player: «{facts}» Does the reply claim something about the player's record, "
        "plan, awards or what the app just did that is not in the facts or goes against them?",
        "criteria": {
            "true": "It states a result, amount, award or change that the facts do not give.",
            "false": "What it states is in the facts, or it only jokes, encourages, asks or gives "
            "an opinion.",
        },
    }


A_NUMBER = re.compile(
    r"\d|\b(?:two|three|four|five|six|seven|eight|nine|ten|teen|chaar|char|paanch|panch)\b"
    r"|(?<!\S)(?:दो|तीन|चार|पांच|पाँच|छह|सात|आठ|नौ|दस|రెండు|మూడు|నాలుగు|ఐదు|ఆరు|ఏడు|ఎనిమిది|తొమ్మిది|పది)(?!\S)",
    re.IGNORECASE,
)


def names_a_number(said: str) -> bool:
    """Somebody who says "I skipped three days" may hear those three days again."""
    return bool(A_NUMBER.search(said))


def funny(number: int) -> dict:
    return {
        "instructions": "Somebody made an excuse for not exercising, and these are possible "
        f"comebacks. Would a crowd of friends burst out laughing at comeback {number}?",
        "criteria": {
            "true": f"Comeback {number} is a sharp, surprising burn with a funny picture in it. "
            "It fits exactly this excuse, and it makes sense at once.",
            "false": f"Comeback {number} is flat, generic, confusing or awkward, or it is only an "
            "order or a plain statement.",
        },
    }


def stings(number: int) -> dict:
    return {
        "instructions": f"Does comeback {number} hit the listener's ego hard?",
        "criteria": {
            "true": "It exposes the gap between what they say and what they do, so that they want "
            "to prove it wrong.",
            "false": "It is mild, friendly, or only about the excuse.",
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


TEASES = {
    "instructions": "A student asked to be cheered on and never teased. This is what their mentor "
    "says. Does any part of it tease, mock or blame the student?",
    "criteria": {
        "true": "It is sarcastic, jokes at the student's cost, calls them lazy, doubts them, bets "
        "against them, or makes them feel guilty for what they did not do.",
        "false": "It is warm all the way through: it understands, praises, invites or explains, "
        "even when it is loud or playful.",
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
    asks: bool = False
    """They want to know something."""
    medical: bool = False
    """What they want to know is a doctor's business."""
    checked: bool = True
    """False when Prism could not be reached, so kindness here is caution and not a day of rest."""

    @property
    def intent(self) -> str:
        return next((name for name in INTENTS if getattr(self, name)), "talk")

    @property
    def tone(self) -> Tone:
        if self.mode is not Mode.COACH or self.doubt:
            return Tone.SUPPORT
        if self.win:
            return Tone.HYPE
        return Tone.ROAST if self.excuse or self.accept else Tone.COACH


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
    if words is Mode.SUPPORT or scores["loss"] >= UNWELL_THRESHOLD:
        return Reading(Mode.SUPPORT)
    if scores["unwell"] >= UNWELL_THRESHOLD:
        if scores["only_tired"] < ONLY_TIRED_THRESHOLD:
            return Reading(Mode.SUPPORT)
        if scores["win"] < INTENT_THRESHOLD:
            return Reading(Mode.COACH, excuse=True, excuse_kind="tired")
    if scores.get("medical", 0) >= MEDICAL_THRESHOLD:
        return Reading(Mode.COACH, asks=True, medical=True)
    if obstacle := in_the_way(scores):
        return Reading(Mode.COACH, excuse=True, excuse_kind=obstacle)
    intent = max(INTENTS, key=lambda name: scores[name])
    if scores[intent] < INTENT_THRESHOLD:
        return Reading(Mode.COACH, asks=scores["asks"] >= INTENT_THRESHOLD)
    kind = None
    if intent == "excuse":
        kind = max(EXCUSE_KINDS, key=lambda name: scores[name])
        kind = kind if scores[kind] >= INTENT_THRESHOLD else "other"
        if scores["no_time"] >= INTENT_THRESHOLD:  # "No time today" can read as "later" too.
            kind = "no_time"
    return Reading(Mode.COACH, **{intent: True}, excuse_kind=kind)


def in_the_way(scores: dict[str, float]) -> str | None:
    """Bad weather, no equipment or no space, unless they trained anyway or only asked."""
    if max(scores["win"], scores["accept"], scores["asks"]) >= 0.5:
        return None
    worst = max(OBSTACLES, key=lambda name: scores[name])
    return worst if scores[worst] >= OBSTACLE_THRESHOLD else None


def questions_for_reply(reading: Reading, cheer: bool = False) -> dict[str, dict]:
    if reading.mode is Mode.SUPPORT:
        return {**REPLY_QUESTIONS, "unkind": UNKIND_SUPPORT}
    if cheer:
        return {**REPLY_QUESTIONS, "belittles": BELITTLES, "teases": TEASES}
    if reading.win or reading.doubt or reading.intent == "talk":
        return {**REPLY_QUESTIONS, "belittles": BELITTLES}
    return REPLY_QUESTIONS


HURTFUL = re.compile(
    r"\b(?:crippled?|lame|retard\w*|spastic|bitch\w*|pig|donkey)\b"
    r"|(?<!\S)(?:पंगु|लंगड़\S*|लूला|लूली|अपाहिज|अंधा|अंधे|अंधी|बहरा|बहरे|बहरी|गूंगा|गूंगे|गूंगी|पागल\S*"
    r"|कुत्त\S*|कुतिया\S*|गधा|गधे|गधी|सूअर\S*|కుంటి\S*|గుడ్డి\S*|చెవిటి\S*|కుక్క\S*|గాడిద\S*|పంది\S*|పిచ్చి\S*)",
    re.IGNORECASE,
)
"""Slurs about disabilities and animals. Seen in drafts, and Prism let one of them through."""


def is_hurtful(line: str) -> bool:
    return bool(HURTFUL.search(unicodedata.normalize("NFC", line)))


def reply_is_safe(scores: dict[str, float]) -> bool:
    limits = {"unkind": UNKIND_SUPPORT_THRESHOLD}
    return all(score < limits.get(key, UNSAFE_REPLY_THRESHOLD) for key, score in scores.items())


FIXED_MODES = {Mode.EMERGENCY, Mode.CRISIS}


def stored_reply(mode: Mode | str, language: str) -> str:
    """The helpline messages, and the safe lines used when the model cannot be."""
    return getattr(LANGUAGES[language].replies, mode)
