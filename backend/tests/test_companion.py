import pytest

from levelup.companion import Student, clean
from levelup.languages import LANGUAGES
from levelup.packs import load_packs
from levelup.prompts import LIMITS
from levelup.safety import FIXED_REPLIES, SAFE_LINES, Mode
from tests.conftest import CALM

NARUTO = load_packs()["naruto"]
STUDENT = Student("Asha", "english", 3, "I will train at six")
BAD = {"attacks_person": 0.9, "crude": 0.1}
GOOD = {"attacks_person": 0.1, "crude": 0.1}


def test_there_are_exactly_three_complete_universes():
    packs = load_packs()
    assert set(packs) == {"naruto", "avengers", "harry_potter"}
    for pack in packs.values():
        assert set(pack.voices) == set(pack.mentor.examples) == set(LANGUAGES)


def test_every_language_has_every_stored_line():
    for lines in (*FIXED_REPLIES.values(), *SAFE_LINES.values()):
        assert set(lines) == set(LANGUAGES)


def test_an_excuse_is_roasted_with_the_broken_promise(companion, sarvam):
    reply = companion.reply("I will start tomorrow", STUDENT, NARUTO)
    assert reply.mode is Mode.COACH and reply.excuse and not reply.stored
    assert "I will train at six" in sarvam.prompts[0]
    assert reply.voice == NARUTO.voices["english"]


def test_a_finished_workout_is_not_met_with_an_old_promise(companion, sarvam):
    sarvam.message_scores = CALM
    companion.reply("I finished", STUDENT, NARUTO)
    assert "I will train at six" not in sarvam.prompts[0]
    assert "Ruthless rival" not in sarvam.prompts[0]
    assert "belittles" in sarvam.asked[-1]


def test_support_mode_gets_no_roast_instructions_and_a_gentler_voice(companion, sarvam):
    reply = companion.reply("my knee hurts, I will do it tomorrow", STUDENT, NARUTO)
    assert reply.mode is Mode.SUPPORT
    prompt = sarvam.prompts[0]
    assert "Believe them completely" in prompt
    for leak in ("Ruthless rival", NARUTO.mentor.humour, LIMITS, "I will train at six"):
        assert leak not in prompt
    assert "unkind" in sarvam.asked[-1]
    assert reply.voice == NARUTO.voices["english"].softened()


@pytest.mark.parametrize(
    ("text", "mode"), [("I have chest pain", Mode.EMERGENCY), ("I want to die", Mode.CRISIS)]
)
def test_emergencies_never_reach_the_writing_model(companion, sarvam, text, mode):
    sarvam.broken = {"judge", "talk"}
    reply = companion.reply(text, STUDENT, NARUTO)
    assert reply.spoken == FIXED_REPLIES[mode]["english"]
    assert sarvam.prompts == []


def test_a_cruel_line_is_rewritten(companion, sarvam):
    sarvam.lines = ["cruel", "funny"]
    sarvam.reply_scores = [BAD, GOOD]
    assert companion.reply("tomorrow", STUDENT, NARUTO).spoken == "funny"


def test_two_cruel_lines_fall_back_to_a_stored_one(companion, sarvam):
    sarvam.reply_scores = [BAD]
    reply = companion.reply("tomorrow", STUDENT, NARUTO)
    assert reply.stored and reply.spoken == SAFE_LINES[Mode.COACH]["english"]
    assert len(sarvam.prompts) == 2


def test_an_unkind_support_reply_becomes_the_stored_kind_one(companion, sarvam):
    sarvam.reply_scores = [{**GOOD, "unkind": 0.4}]
    reply = companion.reply("my knee hurts", STUDENT, NARUTO)
    assert reply.spoken == SAFE_LINES[Mode.SUPPORT]["english"]


def test_a_model_failure_falls_back_to_a_stored_line(companion, sarvam):
    sarvam.broken = {"talk"}
    assert companion.reply("tomorrow", STUDENT, NARUTO).stored


def test_only_hinglish_captions_are_romanised(companion, sarvam):
    assert companion.caption("जूते पहनो", "hinglish") == "romanised"
    assert companion.caption("जूते पहनो", "hindi") == "जूते पहनो"
    sarvam.broken = {"romanise"}
    assert companion.caption("जूते पहनो", "hinglish") == "जूते पहनो"


def test_stage_directions_are_not_spoken():
    assert clean('*slams table* "Up!" (sighs) **Now**') == "Up! Now"
