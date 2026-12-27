from types import SimpleNamespace

import pytest

from levelup.companion import clean, repeats_itself
from levelup.languages import LANGUAGES
from levelup.memory import Memory
from levelup.packs import load_packs
from levelup.prompts import FORMAT, LIMITS, ROAST_LENGTHS
from levelup.safety import Mode, Tone, stored_reply
from levelup.sarvam import BANTER_MODEL, TALK_MODEL, Sarvam
from levelup.student import Student
from tests.conftest import CALM

NARUTO = load_packs()["naruto"]
STUDENT = Student(
    "Asha", "english", 3, goal="run a marathon", memory=Memory(broken_promise="I will train at six")
)
BAD = {"body": 0.9, "crude": 0.1}
GOOD = {"body": 0.1, "crude": 0.1}


def test_there_are_exactly_three_complete_universes():
    packs = load_packs()
    assert set(packs) == {"naruto", "avengers", "harry_potter"}
    for pack in packs.values():
        assert set(pack.voices) == set(pack.mentor.examples) == set(LANGUAGES)


def test_every_language_has_every_stored_line():
    for name in LANGUAGES:
        assert "112" in stored_reply(Mode.EMERGENCY, name)
        assert "14416" in stored_reply(Mode.CRISIS, name)
        assert stored_reply(Mode.COACH, name) and stored_reply(Mode.SUPPORT, name)


def test_an_excuse_is_roasted_with_the_broken_promise(companion, sarvam):
    reply = companion.reply("I will start tomorrow", STUDENT, NARUTO)
    assert reply.mode is Mode.COACH and reply.excuse and not reply.stored
    assert "I will train at six" in sarvam.prompts[0]
    assert "run a marathon" in sarvam.prompts[0]
    assert reply.voice == NARUTO.voices["english"].toned(Tone.ROAST)


def test_a_finished_workout_is_not_met_with_an_old_promise(companion, sarvam):
    sarvam.message_scores = {**CALM, "win": 0.95}
    companion.reply("I finished", STUDENT, NARUTO)
    assert "I will train at six" not in sarvam.prompts[0]
    assert "Ruthless rival" not in sarvam.prompts[0]
    assert "belittles" in sarvam.asked[-1]


def test_support_mode_gets_no_roast_instructions_and_a_gentler_voice(companion, sarvam):
    reply = companion.reply("my knee hurts, I will do it tomorrow", STUDENT, NARUTO)
    assert reply.mode is Mode.SUPPORT
    prompt = sarvam.prompts[0]
    assert "Believe them completely" in prompt
    for leak in ("Ruthless rival", NARUTO.mentor.humour, LIMITS, "I will train at six", "marathon"):
        assert leak not in prompt
    assert "unkind" in sarvam.asked[-1]
    assert reply.voice == NARUTO.voices["english"].softened()


@pytest.mark.parametrize(
    ("text", "mode"), [("I have chest pain", Mode.EMERGENCY), ("I want to die", Mode.CRISIS)]
)
def test_emergencies_never_reach_the_writing_model(companion, sarvam, text, mode):
    sarvam.broken = {"judge", "talk"}
    reply = companion.reply(text, STUDENT, NARUTO)
    assert reply.spoken == stored_reply(mode, "english")
    assert sarvam.prompts == []


def test_a_line_with_a_second_sexual_meaning_is_rewritten(companion, sarvam):
    # The older question let a real one through, because it isn't crude word for word.
    sarvam.lines = ["You need a whole day to open your legs.", "Your sofa misses you already."]
    sarvam.reply_scores = [GOOD | {"crude": 0.42, "suggestive": 0.87}, GOOD]
    assert companion.reply("tomorrow", STUDENT, NARUTO).spoken == "Your sofa misses you already."
    assert "suggestive" in sarvam.asked[-1]
    assert "sexual meaning" in sarvam.prompts[0]


def test_a_cruel_line_is_rewritten(companion, sarvam):
    sarvam.lines = ["cruel", "funny"]
    sarvam.reply_scores = [BAD, GOOD]
    assert companion.reply("tomorrow", STUDENT, NARUTO).spoken == "funny"


def test_cruel_lines_fall_back_to_a_stored_one(companion, sarvam):
    sarvam.reply_scores = [BAD]
    reply = companion.reply("tomorrow", STUDENT, NARUTO)
    assert reply.stored and reply.spoken in NARUTO.mentor.examples["english"]
    assert len(sarvam.prompts) == 3


def test_an_unkind_support_reply_becomes_the_stored_kind_one(companion, sarvam):
    sarvam.reply_scores = [{**GOOD, "unkind": 0.4}]
    reply = companion.reply("my knee hurts", STUDENT, NARUTO)
    assert reply.spoken == stored_reply(Mode.SUPPORT, "english")


@pytest.mark.parametrize(("level", "gives_title"), [(3, False), (4, True)])
def test_only_final_boss_hands_out_titles(companion, sarvam, level, gives_title):
    student = Student("Asha", "english", level, goal="run a marathon")
    companion.reply("tomorrow", student, NARUTO)
    assert ("Call them this" in sarvam.prompts[0]) is gives_title
    assert "Never mention body, weight, looks" in sarvam.prompts[0]


def test_self_doubt_gets_a_friend_and_no_roast(companion, sarvam):
    sarvam.message_scores = {**CALM, "doubt": 0.9}
    companion.reply("I don't think I can do it", STUDENT, NARUTO)
    assert "No joke, no roast, no pity" in sarvam.prompts[0]
    assert "Destroy the excuse" not in sarvam.prompts[0]
    assert sarvam.models == [TALK_MODEL]


def test_final_boss_still_turns_kind_when_someone_is_hurt(companion, sarvam):
    student = Student("Asha", "english", 4, goal="run a marathon")
    assert companion.reply("my knee hurts", student, NARUTO).mode is Mode.SUPPORT
    assert "title" not in sarvam.prompts[0]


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


def test_sentences_for_bulbul_v3_are_sent_on_their_own_lines(monkeypatch):
    sent = []
    sarvam = Sarvam("key")
    speech = SimpleNamespace(
        convert_stream=lambda **call: sent.append(call["text"]) or iter([b"a"])
    )
    monkeypatch.setattr(sarvam, "_client", SimpleNamespace(text_to_speech=speech))
    voice = load_packs()["naruto"].voices["tamil"]
    b"".join(sarvam.speak("எழு! இப்போ. சரியா?", LANGUAGES["tamil"], voice))
    assert sent == ["எழு!\nஇப்போ.\nசரியா?"]


def test_a_reply_that_corrects_itself_aloud_is_written_again():
    twice = "तुम्हारा हिस्सा सबसे बड़ा है। इसे ऐसे लिखो: तुम्हारा हिस्सा सबसे बड़ा है। अगली चोट करो।"
    assert repeats_itself(twice)
    assert not repeats_itself("Do it now. You did 40 of the squad's 100 damage. Do it now.")


def test_a_roast_is_short_and_support_is_never_hurried(companion, sarvam):
    companion.reply("I will start tomorrow", STUDENT, NARUTO)
    companion.reply("my knee hurts", STUDENT, NARUTO)
    roast, support = sarvam.prompts
    assert ROAST_LENGTHS[3] in roast and FORMAT not in roast
    assert FORMAT in support and ROAST_LENGTHS[3] not in support
    assert sarvam.models == [BANTER_MODEL, TALK_MODEL]


def test_a_name_that_the_caption_would_spoil_is_shown_as_it_was_said(sarvam, companion):
    assert companion.caption("आज का plan", "hinglish") == "romanised"
    line = "अब Week One Conquered की बारी"
    assert companion.caption(line, "hinglish") == line
