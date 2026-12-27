"""A mission done with the phone out of reach: spoken orders from the first exercise to the last."""

import pytest

from levelup import handsfree, live
from levelup.languages import LANGUAGES
from tests.conftest import ASHA, CALM
from tests.test_api import events

CLIP = {"clip": ("clip.webm", b"sound", "audio/webm;codecs=opus")}
HERE = {"at": 2, "phase": "work", "left": 20, "running": True}


@pytest.fixture
def mission(asha, sarvam):
    sarvam.message_scores = CALM
    mission = asha.get("/api/v1/dashboard").json()["mission"]
    asha.post(f"/api/v1/missions/{mission['id']}/start")
    return mission


def say(client, mission, sarvam, order, text="some words", **place):
    sarvam.order = order
    answer = client.post(
        f"/api/v1/missions/{mission['id']}/say", json={**HERE, **place, "text": text}
    )
    assert answer.status_code == 200, answer.text
    return dict(events(answer))


@pytest.mark.parametrize("order", ["skip", "previous", "again"])
def test_moving_about_needs_no_words(asha, sarvam, mission, order):
    answer = say(asha, mission, sarvam, {"do": order})
    assert answer["action"] == {"do": order}
    assert "audio" not in answer


def test_the_clock_can_be_stopped_started_and_stretched(asha, sarvam, mission):
    assert say(asha, mission, sarvam, {"do": "pause"})["reply"]["text"].startswith("Paused")
    assert say(asha, mission, sarvam, {"do": "resume"}, running=False)["action"]["do"] == "resume"
    assert "The clock is paused" in sarvam.orders
    more = say(asha, mission, sarvam, {"do": "more_time"}, phase="rest")
    assert more["action"] == {"do": "more_time", "seconds": 30}
    assert more["reply"]["text"].startswith("30 more seconds")


def test_questions_are_answered_from_the_mission(asha, sarvam, mission):
    steps = mission["timeline"]
    assert steps[2]["how"] in say(asha, mission, sarvam, {"do": "repeat"})["reply"]["text"]
    # During a rest, the screen already shows the exercise that comes after it.
    resting = say(asha, mission, sarvam, {"do": "repeat"}, phase="rest")
    assert steps[3]["how"] in resting["reply"]["text"]
    assert steps[3]["name"] in say(asha, mission, sarvam, {"do": "next"})["reply"]["text"]
    left = say(asha, mission, sarvam, {"do": "remaining"})["reply"]["text"]
    assert left.startswith(f"Exercises left: {len(steps) - 2}.")
    last = {"at": len(steps) - 1}
    assert "Nothing comes" in say(asha, mission, sarvam, {"do": "next"}, **last)["reply"]["text"]
    end = say(asha, mission, sarvam, {"do": "remaining"}, **last)["reply"]["text"]
    assert end == "Exercises left: 1. Minutes left: 1."


@pytest.mark.parametrize(
    ("order", "change"),
    [("music_on", "on"), ("music_off", "off"), ("music_next", "next"), ("softer", "softer")],
)
def test_the_music_obeys_without_a_word(asha, sarvam, mission, order, change):
    answer = say(asha, mission, sarvam, {"do": order})
    assert answer["action"] == {"do": "music", "change": change}
    assert "audio" not in answer


def test_the_end_is_rated_by_voice(asha, sarvam, mission):
    assert say(asha, mission, sarvam, {"do": "finish"})["action"]["do"] == "finish"
    assert '"rate"' not in sarvam.orders
    rated = say(asha, mission, sarvam, {"do": "rate", "effort": 4}, phase="over")
    assert rated["action"] == {"do": "rate", "effort": 4}
    assert '"rate"' in sarvam.orders
    # Anything else is asked again, and nobody is sent on to a next exercise.
    again = say(asha, mission, sarvam, {"do": "rate"}, "next", phase="over")
    assert again["action"]["do"] == "none"
    assert "How hard" in again["reply"]["text"]


def test_plain_orders_need_no_model(asha, sarvam, mission):
    sarvam.broken = {"talk", "judge"}
    assert say(asha, mission, sarvam, {}, "Next.")["action"]["do"] == "skip"
    assert say(asha, mission, sarvam, {}, "Music off!")["action"]["change"] == "off"
    assert "error" in say(asha, mission, sarvam, {}, "Next, my knee hurts")


@pytest.mark.parametrize("order", [{"do": "skip"}, {"do": "noise"}, {"do": "resume"}])
def test_pain_always_comes_before_the_order(asha, sarvam, mission, order):
    sarvam.message_scores = {**CALM, "unwell": 0.95}
    sarvam.lines = ["Stop here. That is a good decision."]
    answer = say(asha, mission, sarvam, order, "my knee hurts")
    assert answer["action"]["do"] == "hurt"
    assert answer["reply"]["mode"] == "support"


def test_crying_out_counts_as_pain_even_if_prism_misses_it(asha, sarvam, mission):
    sarvam.lines = ["Stop here. That is a good decision."]
    answer = say(asha, mission, sarvam, {"do": "hurt"}, "Oh, my knees.")
    assert answer["action"]["do"] == "hurt"
    assert answer["reply"]["mode"] == "support"


def test_an_emergency_gets_the_fixed_words(asha, sarvam, mission):
    answer = say(asha, mission, sarvam, {"do": "chat"}, "I have chest pain and I can't breathe")
    assert answer["reply"]["mode"] == "emergency"
    assert "112" in answer["reply"]["text"]


def test_an_excuse_gets_a_roast_that_knows_the_mission(asha, sarvam, mission):
    sarvam.message_scores = {**CALM, "excuse": 0.95}
    answer = say(asha, mission, sarvam, {"do": "chat"}, "I am bored")
    assert answer["reply"]["intent"] == "excuse"
    assert answer["action"]["do"] == "none"
    assert mission["timeline"][2]["name"] in sarvam.prompts[-1]


def test_an_excuse_does_not_end_the_mission_but_a_plain_order_does(asha, sarvam, mission):
    sarvam.message_scores = {**CALM, "excuse": 0.95}
    excuse = say(asha, mission, sarvam, {"do": "finish"}, "boring, I will finish it tomorrow")
    assert excuse["action"]["do"] == "none"
    assert excuse["reply"]["intent"] == "excuse"
    plain = say(asha, mission, sarvam, {}, "I want to end the workout.")
    assert plain["action"]["do"] == "finish"


def test_noise_and_silence_get_no_answer(asha, sarvam, mission):
    assert set(say(asha, mission, sarvam, {"do": "noise"})) == {"action"}
    sarvam.heard = ""
    answer = asha.post(f"/api/v1/missions/{mission['id']}/hear", files=CLIP, data=HERE)
    assert dict(events(answer)) == {"action": {"do": "none"}}


def test_a_clip_is_heard_and_obeyed(asha, sarvam, mission):
    sarvam.heard, sarvam.order = "wait a second", {"do": "pause"}
    answer = asha.post(f"/api/v1/missions/{mission['id']}/hear", files=CLIP, data=HERE)
    got = dict(events(answer))
    assert got["transcript"]["text"] == "wait a second"
    assert got["action"]["do"] == "pause"
    assert [one["step"] for one in got["steps"]["steps"]][0] == "heard"


def test_only_your_own_mission_that_has_begun(asha, sarvam, mission):
    assert "error" in say(asha, mission, sarvam, {"do": "skip"}, at=150)
    asha.cookies.clear()
    asha.post("/api/v1/players", json=ASHA)
    assert "error" in say(asha, mission, sarvam, {"do": "skip"})
    own = asha.get("/api/v1/dashboard").json()["mission"]
    assert "error" in say(asha, own, sarvam, {"do": "skip"})


@pytest.mark.parametrize("line", handsfree.LINES)
def test_the_mentor_can_say_every_line(asha, line):
    assert asha.get(f"/api/v1/coach/{line}").content == b"mp3-bytes"
    assert all(handsfree.words(line, language) for language in LANGUAGES)


def test_plain_words_are_real_orders():
    assert set(handsfree.PLAIN) <= set(live.Order.model_fields["do"].annotation.__args__)
