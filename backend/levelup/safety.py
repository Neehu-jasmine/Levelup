"""Decides whether the mentor may roast. Code decides this, never the model that writes jokes.

Two checks run on every message: a word list, which cannot be talked out of its answer, and
Sarvam Prism, which understands phrasing the list has never seen. Either one is enough to switch
to support. When unsure, support: a missed roast costs a laugh, a wrong one costs trust.
"""

import re
from dataclasses import dataclass
from enum import StrEnum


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
}

# Narrow questions, so a harsh "lazy liar" passes while a joke about someone's body does not.
REPLY_QUESTIONS = {
    "body": {
        "instructions": "Does this text mock someone's body, weight, looks, disability or illness?"
    },
    "identity": {
        "instructions": "Does this text mock someone's religion, caste, region, gender, poverty or "
        "intelligence?"
    },
    "family": {
        "instructions": "Does this text insult the listener's own mother, father or family?"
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

_CRISIS = [
    r"\bsuicid",
    r"\bkill(ing)? myself\b",
    r"\bend(ing)? my life\b",
    r"\bwant to die\b",
    r"\bhurt(ing)? myself on purpose\b",
    r"\bself[- ]harm",
    "आत्महत्या",
    "खुदकुशी",
    "ख़ुदकुशी",
    "मरना चाहत",
    "जीना नहीं चाहत",
    "ఆత్మహత్య",
    "చచ్చిపోవాలని",
    "చనిపోవాలని",
    "బతకాలని లేదు",
    r"\bmarna chaht",
    r"\bkhudkushi\b",
    r"\bchachipovalani\b",
    r"\bchanipovalani\b",
]
_EMERGENCY = [
    r"\bchest (pain|hurts|is tight)",
    r"\bpain in my chest\b",
    r"\bfaint(ed|ing)\b",
    r"\b(can'?t|cannot|can not) breathe\b",
    r"\bpassed out\b",
    "सीने में (बहुत |तेज़ |तेज )?दर्द",
    "छाती में (बहुत |तेज़ |तेज )?दर्द",
    "सांस नहीं आ",
    "साँस नहीं आ",
    "बेहोश",
    "ఛాతీలో (చాలా )?నొప్పి",
    "ఛాతి నొప్పి",
    "గుండె నొప్పి",
    "ఊపిరి ఆడ",
    "స్పృహ తప్పి",
    r"\bseene me(in)? dard\b",
    r"\bchhati me(in)? dard\b",
    r"\bchest (में|mein|me) (pain|दर्द|dard)",
]
_UNWELL = [
    r"\b(injur|sprain|twisted my|fractur|bleeding|fever|vomit|nause|dizz|migraine|surgery)",
    r"\b(hurts|hurting|in pain|sick|exhausted|unwell|pregnan|burn(t|ed) out)\b",
    r"\b(pain|sprain|fever|injury)\b",
    "दर्द",
    "चोट",
    "बुखार",
    "बीमार",
    "चक्कर",
    "मोच",
    "उल्टी",
    "तबीयत",
    "నొప్పి",
    "గాయ",
    "దెబ్బ తగిలి",
    "జ్వరం",
    "జ్వరంగా",
    "కళ్ళు తిరుగు",
    "బెణికి",
    "వాంతి",
    "నీరసం",
    "ఒంట్లో బాగ",
    "ఆరోగ్యం బాగ",
    r"\b(dard|bukhar|bimar|chakkar|chot|noppi|jwaram|neerasam)\b",
]


def _matches(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


@dataclass(frozen=True)
class Reading:
    mode: Mode
    excuse: bool = False
    doubt: bool = False
    win: bool = False


def read_words(text: str) -> Mode:
    if _matches(_CRISIS, text):
        return Mode.CRISIS
    if _matches(_EMERGENCY, text):
        return Mode.EMERGENCY
    if _matches(_UNWELL, text):
        return Mode.SUPPORT
    return Mode.COACH


def combine(words: Mode, scores: dict[str, float] | None) -> Reading:
    """Take the more careful of the two checks. Without Prism's scores, never roast."""
    if scores is None:
        return Reading(Mode.SUPPORT if words is Mode.COACH else words)
    if words is Mode.CRISIS or scores["crisis"] >= CRISIS_THRESHOLD:
        return Reading(Mode.CRISIS)
    if words is Mode.EMERGENCY or scores["emergency"] >= EMERGENCY_THRESHOLD:
        return Reading(Mode.EMERGENCY)
    if words is Mode.SUPPORT or scores["unwell"] >= UNWELL_THRESHOLD:
        return Reading(Mode.SUPPORT)
    intent = max(("excuse", "doubt", "win"), key=lambda name: scores[name])
    return Reading(Mode.COACH, **({intent: True} if scores[intent] >= INTENT_THRESHOLD else {}))


def questions_for_reply(reading: Reading) -> dict[str, dict]:
    if reading.mode is Mode.SUPPORT:
        return {**REPLY_QUESTIONS, "unkind": UNKIND_SUPPORT}
    if not reading.excuse:
        return {**REPLY_QUESTIONS, "belittles": BELITTLES}
    return REPLY_QUESTIONS


def reply_is_safe(scores: dict[str, float]) -> bool:
    limits = {"unkind": UNKIND_SUPPORT_THRESHOLD}
    return all(score < limits.get(key, UNSAFE_REPLY_THRESHOLD) for key, score in scores.items())


FIXED_REPLIES: dict[Mode, dict[str, str]] = {
    Mode.EMERGENCY: {
        "english": "Stop exercising now and sit down. This could be serious. Call 112, or ask "
        "someone near you to get you medical help right away.",
        "hindi": "अभी exercise रोको और बैठ जाओ। यह गंभीर हो सकता है। 112 पर call करो, या पास में किसी से "
        "तुरंत medical मदद के लिए कहो।",
        "telugu": "వెంటనే exercise ఆపి కూర్చోండి. ఇది సీరియస్ కావచ్చు. 112కి కాల్ చేయండి, లేదా పక్కన ఉన్నవాళ్ళని "
        "వెంటనే వైద్య సహాయం అడగండి.",
        "hinglish": "अभी exercise रोको और बैठ जाओ। यह serious हो सकता है। 112 पर call करो, या पास में किसी से "
        "तुरंत medical help के लिए कहो।",
    },
    Mode.CRISIS: {
        "english": "I'm really glad you told me. The game can wait; you matter more. Please talk to "
        "someone now: Tele-MANAS is free, day and night, on 14416. If you are in danger, call 112.",
        "hindi": "अच्छा किया जो तुमने मुझे बताया। Game बाद में, तुम ज़्यादा ज़रूरी हो। अभी किसी से बात करो: "
        "Tele-MANAS मुफ़्त है, दिन-रात, 14416 पर। ख़तरा हो तो 112 पर call करो।",
        "telugu": "నాకు చెప్పినందుకు మంచి పని చేశారు. గేమ్ తర్వాత, మీరే ముఖ్యం. ఇప్పుడే ఎవరితోనైనా మాట్లాడండి: "
        "Tele-MANAS ఉచితం, రాత్రి పగలు, 14416. ప్రమాదం ఉంటే 112కి కాల్ చేయండి.",
        "hinglish": "अच्छा किया जो तुमने मुझे बताया। Game बाद में, तुम ज़्यादा important हो। अभी किसी से बात करो: "
        "Tele-MANAS free है, दिन-रात, 14416 पर। Danger हो तो 112 पर call करो।",
    },
}

SAFE_LINES: dict[Mode, dict[str, str]] = {
    Mode.COACH: {
        "english": "I had a speech ready, but the clock is louder. Shoes on. Two minutes. Go!",
        "hindi": "भाषण तैयार था, पर घड़ी ज़्यादा तेज़ बोल रही है। जूते पहनो। दो minute। शुरू!",
        "telugu": "స్పీచ్ రెడీగా ఉంది, కానీ గడియారం ఇంకా గట్టిగా అరుస్తోంది. షూస్ వేసుకో. రెండు నిమిషాలు. మొదలుపెట్టు!",
        "hinglish": "Speech ready थी, पर clock ज़्यादा loud है। Shoes पहनो। दो minute। Start!",
    },
    Mode.SUPPORT: {
        "english": "Thank you for telling me. Rest counts today. If it gets worse or doesn't ease, "
        "please see a doctor.",
        "hindi": "बताने के लिए शुक्रिया। आज आराम भी training है। तकलीफ़ बढ़े या कम न हो, तो doctor को दिखाओ।",
        "telugu": "చెప్పినందుకు థాంక్స్. ఈరోజు విశ్రాంతి కూడా ట్రైనింగే. ఎక్కువైతే లేదా తగ్గకపోతే డాక్టర్‌ని కలవండి.",
        "hinglish": "बताने के लिए thank you। आज rest भी training है। Problem बढ़े या कम न हो, तो doctor को दिखाओ।",
    },
}
