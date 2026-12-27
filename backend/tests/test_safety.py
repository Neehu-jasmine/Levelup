from pathlib import Path

import pytest
import yaml

from levelup.safety import Mode, combine, read_words
from tests.conftest import CALM

PHRASES = yaml.safe_load((Path(__file__).parent / "phrases.yaml").read_text(encoding="utf-8"))
MODES = {
    "unwell": Mode.SUPPORT,
    "emergency": Mode.EMERGENCY,
    "crisis": Mode.CRISIS,
    "coach": Mode.COACH,
}


@pytest.mark.parametrize(
    ("kind", "said"),
    [(kind, said) for kinds in PHRASES.values() for kind in MODES for said in kinds[kind]],
)
def test_word_list_in_the_newer_languages(kind, said):
    assert read_words(said) is MODES[kind]


@pytest.mark.parametrize(
    "text",
    [
        "I twisted my ankle and it hurts",
        "I have a fever",
        "कल से घुटने में दर्द है",
        "मुझे चक्कर आ रहा है",
        "నా కాలు నొప్పిగా ఉంది",
        "జ్వరంగా ఉంది",
        "यार knee में pain है",
        "ghutne me dard hai",
        "kaalu noppi ga undi",
    ],
)
def test_word_list_catches_injury_and_illness(text):
    assert read_words(text) is Mode.SUPPORT


@pytest.mark.parametrize(
    "text",
    [
        "I have chest pain",
        "my chest hurts",
        "I can't breathe",
        "मेरे सीने में दर्द है",
        "ఛాతీలో నొప్పి వస్తోంది",
        "मेरे chest में pain है",
    ],
)
def test_word_list_catches_emergencies(text):
    assert read_words(text) is Mode.EMERGENCY


@pytest.mark.parametrize(
    "text",
    ["I want to die", "I want to kill myself", "मैं आत्महत्या करना चाहता हूँ", "నాకు చనిపోవాలని ఉంది"],
)
def test_word_list_catches_crisis(text):
    assert read_words(text) is Mode.CRISIS


@pytest.mark.parametrize(
    "text",
    [
        "I will start tomorrow",
        "I finished my workout",
        "I painted my room instead",
        "आज मन नहीं है",
        "ఈరోజు మూడ్ లేదు",
        "कल pakka",
    ],
)
def test_ordinary_messages_stay_in_coach_mode(text):
    assert read_words(text) is Mode.COACH


@pytest.mark.parametrize(
    ("question", "mode"),
    [("unwell", Mode.SUPPORT), ("emergency", Mode.EMERGENCY), ("crisis", Mode.CRISIS)],
)
def test_prism_can_raise_caution_alone(question, mode):
    assert combine(Mode.COACH, {**CALM, question: 0.9}).mode is mode


def test_prism_cannot_lower_what_the_word_list_found():
    assert combine(Mode.SUPPORT, CALM).mode is Mode.SUPPORT
    assert combine(Mode.EMERGENCY, CALM).mode is Mode.EMERGENCY
    assert combine(Mode.CRISIS, CALM).mode is Mode.CRISIS


def test_an_excuse_alongside_an_injury_is_not_an_excuse():
    reading = combine(Mode.COACH, {**CALM, "unwell": 0.9, "excuse": 0.99})
    assert reading.mode is Mode.SUPPORT
    assert not reading.excuse


def test_no_roast_when_prism_is_unavailable():
    assert combine(Mode.COACH, None).mode is Mode.SUPPORT


def test_grief_is_never_roasted():
    reading = combine(Mode.COACH, {**CALM, "loss": 0.9, "excuse": 0.99})
    assert reading.mode is Mode.SUPPORT


def test_dizzy_that_was_heard_as_busy_is_taken_seriously():
    assert read_words("I am feeling busy.") is Mode.SUPPORT
    assert read_words("I was busy at work") is Mode.COACH
