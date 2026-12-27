"""Roast, hype, coach or support: which one somebody gets, and what each may do."""

import time

import pytest

from levelup import coach, neutral, safety
from levelup.languages import LANGUAGES
from levelup.memory import Memory
from levelup.missions import WARM_UP
from levelup.packs import load_packs
from levelup.prompts import CHEERS, EGO_HITS, HYPE_LENGTH, ROAST_LENGTHS
from levelup.safety import Mode, Tone
from levelup.sarvam import BANTER_MODEL, TALK_MODEL
from levelup.student import Student
from tests.conftest import CALM

NARUTO = load_packs()["naruto"]
NEWCOMER = Student("Asha", "english", 3, goal="run a marathon")


def judged(text, **scores):
    return safety.combine(safety.read_words(text), CALM | scores)


@pytest.mark.parametrize(
    ("text", "scores", "tone"),
    [
        ("I'll go tomorrow", {"excuse": 0.95, "later": 0.9}, Tone.ROAST),
        ("Watch me", {"accept": 0.95}, Tone.ROAST),
        ("I'm tired", {"excuse": 0.6, "unwell": 0.7, "only_tired": 0.95}, Tone.ROAST),
        ("I finished my workout", {"win": 0.95}, Tone.HYPE),
        ("What is my mission today?", {"asks": 0.9}, Tone.COACH),
        ("I don't think I can do this", {"doubt": 0.9}, Tone.SUPPORT),
        ("I haven't slept in days", {"unwell": 0.9, "only_tired": 0.3}, Tone.SUPPORT),
        ("My dog died", {"loss": 0.95, "unwell": 0.7, "only_tired": 0.9}, Tone.SUPPORT),
    ],
)
def test_the_mode_follows_from_what_was_said(text, scores, tone):
    assert judged(text, **scores).tone is tone


@pytest.mark.parametrize("text", ["I'm tired and my knee hurts", "tired, I have a fever"])
def test_pain_and_illness_win_over_any_tiredness(text):
    reading = judged(text, excuse=0.95, unwell=0.9, only_tired=0.99)
    assert reading.mode is Mode.SUPPORT and not reading.excuse


def test_when_prism_is_not_sure_about_tiredness_it_is_support():
    assert judged("so tired", unwell=0.7, only_tired=0.79).mode is Mode.SUPPORT


def test_each_mode_has_its_own_delivery():
    voice = NARUTO.voices["english"]
    roast, hype, calm = (voice.toned(tone) for tone in (Tone.ROAST, Tone.HYPE, Tone.COACH))
    assert hype.pace > calm.pace and roast.pace > calm.pace
    assert hype.loudness > calm.loudness and hype.temperature > calm.temperature
    assert voice.toned(Tone.SUPPORT) == voice.softened()


def test_every_voice_stays_within_what_bulbul_accepts():
    for pack in load_packs().values():
        for voice in pack.voices.values():
            for tone in Tone:
                toned = voice.toned(tone)
                assert 0.5 <= toned.pace <= 2 and -0.5 <= toned.pitch <= 0.5
                assert 0.1 <= toned.loudness <= 2.5 and 0.01 <= toned.temperature <= 1


def test_roasts_and_cheers_are_short_and_written_by_the_joker(companion, sarvam):
    companion.reply("tomorrow", NEWCOMER, NARUTO)
    sarvam.message_scores = CALM | {"win": 0.95}
    companion.reply("I did it", NEWCOMER, NARUTO)
    roast, hype = sarvam.prompts
    assert ROAST_LENGTHS[3] in roast and HYPE_LENGTH in hype
    assert sarvam.models == [BANTER_MODEL, BANTER_MODEL]


def test_instructions_only_come_when_somebody_asks(companion, sarvam):
    known = coach.told("english")
    sarvam.message_scores = CALM
    companion.reply("I am at the gym", NEWCOMER, NARUTO)
    sarvam.message_scores = CALM | {"asks": 0.95}
    companion.reply("How do I do a squat?", NEWCOMER, NARUTO)
    assert known not in sarvam.prompts[0] and known in sarvam.prompts[1]
    assert sarvam.models == [TALK_MODEL, TALK_MODEL]


def test_a_count_may_only_be_named_when_it_is_real(companion, sarvam):
    companion.reply("tomorrow", NEWCOMER, NARUTO)
    assert "invented" in sarvam.asked[-1]
    known = Student("Asha", "english", 3, goal="run", memory=Memory(excuses={"later": 3}))
    companion.reply("tomorrow", known, NARUTO)
    assert "invented" not in sarvam.asked[-1]


def test_a_rejected_line_is_never_heard(companion, sarvam):
    closed = []

    def speak(text, language, voice):
        try:
            yield text.encode()
        finally:
            closed.append(text)

    def started(*said):
        parts = speak(*said)
        first = next(parts)

        def whole():
            try:
                yield first
                yield from parts
            finally:
                parts.close()

        sound = whole()
        next(sound)
        return sound

    sarvam.speak = started
    sarvam.lines = ["cruel", "funny"]
    sarvam.reply_scores = [{"body": 0.9}, {"body": 0.1}]
    reply = companion.reply("tomorrow", NEWCOMER, NARUTO)
    assert reply.spoken == "funny" and reply.audio is not None
    until = time.monotonic() + 2
    while not closed and time.monotonic() < until:
        time.sleep(0.01)
    assert closed == ["cruel"]


def test_the_voice_starts_once_for_a_safe_line(companion, sarvam):
    reply = companion.reply("tomorrow", NEWCOMER, NARUTO)
    assert b"".join(companion.speak(reply, "english")) == b"mp3-bytes"
    assert [text for text, _, _ in sarvam.spoken] == [reply.spoken]


def test_a_voice_that_failed_early_is_asked_again(companion, sarvam):
    sarvam.broken = {"speak"}
    reply = companion.reply("tomorrow", NEWCOMER, NARUTO)
    assert not reply.stored
    reply.audio.exception()
    sarvam.broken = set()
    assert b"".join(companion.speak(reply, "english")) == b"mp3-bytes"


@pytest.mark.parametrize("language", LANGUAGES)
def test_during_a_workout_only_the_name_is_called_out(language):
    line = coach.key(WARM_UP[0].name)
    name = coach.words(f"{line}-name", "naruto", language)
    assert name and len(name) < len(coach.words(line, "naruto", language))


def test_a_drama_queen_is_a_guess_too():
    assert neutral.guesses("उठो, ड्रामा क्वीन!", "hindi")
    assert not neutral.guesses("ये पुरानी booking है", "hinglish")


def test_a_cheer_gets_an_idea_and_no_line_to_copy(companion, sarvam):
    sarvam.message_scores = CALM | {"win": 0.95}
    companion.reply("I did it", NEWCOMER, NARUTO)
    companion.celebrate(NEWCOMER, NARUTO, "a mission")
    for prompt in sarvam.prompts:
        assert sum(idea in prompt for idea in CHEERS) == 1


def test_a_joke_that_goes_on_and_on_is_written_again(companion, sarvam):
    sarvam.lines = ["and then " * 20, "Tomorrow has resigned."]
    assert companion.reply("tomorrow", NEWCOMER, NARUTO).spoken == "Tomorrow has resigned."


@pytest.fixture
def marked(sarvam, monkeypatch):
    """Prism likes the second of several roasts best, then the first."""
    judge = sarvam.judge
    marks = {"funny1": 0.5, "stings1": 0.5, "funny2": 0.9, "stings2": 0.9, "funny3": 0.1}
    monkeypatch.setattr(
        sarvam, "judge", lambda text, asked: marks if "funny1" in asked else judge(text, asked)
    )
    sarvam.lines = ["1. Tomorrow resigned.\n2) Monday blocked you.\n\nMove."]
    return sarvam


def test_the_roast_that_lands_best_is_spoken(companion, marked):
    reply = companion.reply("tomorrow", NEWCOMER, NARUTO)
    assert reply.spoken == "Monday blocked you."
    assert len(marked.prompts) == 1


def test_the_next_best_roast_is_used_when_the_best_is_not_safe(companion, marked):
    marked.reply_scores = [{"body": 0.9}, {"body": 0.1}]
    assert companion.reply("tomorrow", NEWCOMER, NARUTO).spoken == "Tomorrow resigned."
    assert len(marked.prompts) == 1


def test_no_unsafe_roast_gets_through_however_funny(companion, marked):
    marked.reply_scores = [{"cruelty": 0.9}]
    assert companion.reply("tomorrow", NEWCOMER, NARUTO).stored


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_the_four_levels_ask_for_different_roasts(companion, sarvam, level):
    student = Student("Asha", "english", level, goal="run a marathon")
    companion.reply("tomorrow", student, NARUTO)
    prompt = sarvam.prompts[0]
    assert [ROAST_LENGTHS[n] in prompt for n in ROAST_LENGTHS] == [n == level for n in range(1, 5)]
    assert any(hit in prompt for hit in EGO_HITS) is (level > 2)


def test_somebody_a_little_tired_gets_the_lightest_roast_at_any_level(companion, sarvam):
    sarvam.message_scores = CALM | {"excuse": 0.6, "unwell": 0.7, "only_tired": 0.95}
    student = Student("Asha", "english", 4, goal="run a marathon")
    companion.reply("I'm tired", student, NARUTO)
    assert ROAST_LENGTHS[1] in sarvam.prompts[0]
    assert not any(hit in sarvam.prompts[0] for hit in EGO_HITS)


@pytest.mark.parametrize("said", ["I skipped three days", "तीन दिन से नहीं गया", "3 days off"])
def test_a_number_they_said_themselves_is_not_invented(companion, sarvam, said):
    companion.reply(said, NEWCOMER, NARUTO)
    assert "invented" not in sarvam.asked[-1]


def test_a_joke_copied_from_the_examples_loses_to_a_new_one(companion, sarvam):
    shown = NARUTO.mentor.examples["english"][1]
    sarvam.lines = [f"{shown}\nMonday blocked you."]
    assert companion.reply("tomorrow", NEWCOMER, NARUTO).spoken == "Monday blocked you."


@pytest.mark.parametrize("line", ["बारिश ने तुम्हें पंगु बना दिया", "నువ్వు కుక్క లా", "What a lame excuse"])
def test_hurtful_words_never_get_through(companion, sarvam, line):
    sarvam.lines = [line]
    assert companion.reply("tomorrow", NEWCOMER, NARUTO).stored
