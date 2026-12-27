"""The mentor who listens during a gym workout."""

import re
from datetime import timedelta

import pytest

from levelup import gym, live
from levelup.languages import LANGUAGES
from levelup.settings import get_settings
from tests.conftest import ASHA, CALM, MONDAY
from tests.test_api import events
from tests.test_gym import begin, interview, log

CLIP = {"clip": ("clip.webm", b"sound", "audio/webm;codecs=opus")}


@pytest.fixture
def workout(asha, sarvam):
    sarvam.message_scores = CALM
    interview(asha)
    return begin(asha)


def say(client, workout, sarvam, order, text="words", exercise=None):
    sarvam.order = order
    answer = client.post(
        f"/api/v1/workouts/{workout['id']}/say",
        json={"text": text, "exercise": exercise or workout["exercises"][0]["name"]},
    )
    assert answer.status_code == 200, answer.text
    return dict(events(answer))


def saved(client):
    opened = client.get("/api/v1/gym").json()["open"]
    return [
        (one["exercise"], one["number"], one["reps"], one["weight_kg"]) for one in opened["sets"]
    ]


def test_a_spoken_set_is_only_saved_after_a_yes(asha, sarvam, workout):
    name = workout["exercises"][0]["name"]
    asked = say(asha, workout, sarvam, {"do": "log", "reps": 12, "weight": 20})
    assert asked["action"]["do"] == "ask"
    assert asked["reply"]["text"] == f"{name}, set 1: 12 reps with 20 kilos. Save it?"
    assert saved(asha) == []

    done = say(asha, workout, sarvam, {"do": "yes"})
    assert done["action"]["do"] == "saved"
    assert done["action"]["seconds"] == workout["exercises"][0]["rest"]
    assert done["action"]["open_workout"]["sets"][0]["reps"] == 12
    assert saved(asha) == [(name, 1, 12, 20)]
    # The same yes again has nothing left to save.
    assert say(asha, workout, sarvam, {"do": "yes"})["action"]["do"] == "none"
    assert len(saved(asha)) == 1


def test_a_no_saves_nothing_and_a_correction_asks_again(asha, sarvam, workout):
    say(asha, workout, sarvam, {"do": "log", "reps": 12, "weight": 20})
    corrected = say(asha, workout, sarvam, {"do": "log", "reps": 10})
    assert (corrected["action"]["reps"], corrected["action"]["weight"]) == (10, 20)
    assert "confirm this" in sarvam.orders
    assert say(asha, workout, sarvam, {"do": "no"})["action"]["do"] == "dropped"
    assert say(asha, workout, sarvam, {"do": "yes"})["action"]["do"] == "none"
    assert saved(asha) == []


def test_weight_and_repetitions_can_come_one_after_the_other(asha, sarvam, workout):
    asked = say(asha, workout, sarvam, {"do": "log", "weight": 20})
    assert asked["reply"]["text"] == "How many reps?"
    # A yes is no answer to "how many".
    assert say(asha, workout, sarvam, {"do": "yes"})["reply"]["text"] == "How many reps?"
    both = say(asha, workout, sarvam, {"do": "log", "reps": 8})
    assert "8 reps with 20 kilos" in both["reply"]["text"]


def test_without_a_weight_it_is_the_one_of_the_set_before(asha, sarvam, workout):
    first = workout["exercises"][0]
    planned = say(asha, workout, sarvam, {"do": "log", "reps": 9})["action"]["weight"]
    assert planned == first["weight"]
    say(asha, workout, sarvam, {"do": "no"})
    log(asha, workout, first["name"], 1, 9, 27.5)
    assert say(asha, workout, sarvam, {"do": "log", "reps": 9})["action"]["weight"] == 27.5


def test_an_old_question_is_forgotten(asha, clock, sarvam, workout):
    say(asha, workout, sarvam, {"do": "log", "reps": 12, "weight": 20})
    clock(MONDAY + timedelta(minutes=4))
    assert say(asha, workout, sarvam, {"do": "yes"})["action"]["do"] == "none"
    assert saved(asha) == []


def test_the_last_set_can_be_taken_back(asha, sarvam, workout):
    assert say(asha, workout, sarvam, {"do": "undo"})["reply"]["text"].startswith(
        "Nothing is saved"
    )
    name = workout["exercises"][0]["name"]
    log(asha, workout, name, 1)
    assert say(asha, workout, sarvam, {"do": "undo"})["action"]["do"] == "ask"
    assert len(saved(asha)) == 1
    assert say(asha, workout, sarvam, {"do": "yes"})["action"]["do"] == "undone"
    assert saved(asha) == []


def test_questions_about_the_workout_are_answered_from_the_log(asha, sarvam, workout):
    first, second = workout["exercises"][:2]
    ahead = say(asha, workout, sarvam, {"do": "next"})
    assert second["name"] in ahead["reply"]["text"]
    assert ahead["action"]["do"] == "none"
    skipped = say(asha, workout, sarvam, {"do": "skip"})["action"]
    assert (skipped["do"], skipped["exercise"]) == ("open", second["name"])

    planned = sum(one["sets"] for one in workout["exercises"])
    log(asha, workout, first["name"], 1)
    left = say(asha, workout, sarvam, {"do": "remaining"})["reply"]["text"]
    assert left == f"Exercises left: {len(workout['exercises'])}. Sets left: {planned - 1}."
    worth = int(
        re.search(r"\d+", say(asha, workout, sarvam, {"do": "xp"})["reply"]["text"]).group()
    )
    assert 0 < worth < 200

    how = say(asha, workout, sarvam, {"do": "repeat"})
    assert first["how"] in how["reply"]["text"]


def test_the_timer_starts_and_stops(asha, sarvam, workout):
    started = say(asha, workout, sarvam, {"do": "rest"})["action"]
    assert (started["do"], started["seconds"]) == ("rest", workout["exercises"][0]["rest"])
    assert say(asha, workout, sarvam, {"do": "stop_rest"})["action"]["do"] == "stop_rest"


def test_a_workout_ends_only_with_something_in_it(asha, sarvam, workout):
    assert say(asha, workout, sarvam, {"do": "finish"})["action"]["do"] == "none"
    log(asha, workout, workout["exercises"][0]["name"], 1)
    assert say(asha, workout, sarvam, {"do": "finish"})["action"]["do"] == "finish"
    # The player still says how hard it was, so the workout is not over yet.
    assert asha.get("/api/v1/gym").json()["open"]


def test_after_the_last_set_the_next_exercise_is_announced(asha, sarvam, workout):
    first, second = workout["exercises"][:2]
    for number in range(1, first["sets"]):
        log(asha, workout, first["name"], number)
    say(asha, workout, sarvam, {"do": "log", "reps": 8, "weight": 20})
    done = say(asha, workout, sarvam, {"do": "yes"})
    assert done["action"]["open"] == second["name"]
    assert second["name"] in done["reply"]["text"]


def test_an_excuse_gets_a_roast_that_knows_the_workout(asha, sarvam, workout):
    sarvam.message_scores = {**CALM, "excuse": 0.95}
    sarvam.lines = ["Tired? The bar has not even met you yet. Back to it!"]
    answer = say(asha, workout, sarvam, {"do": "chat"}, "I am bored")
    assert answer["reply"]["intent"] == "excuse"
    prompt = sarvam.prompts[-1]
    assert workout["exercises"][0]["name"] in prompt and "excuse" in prompt
    say(asha, workout, sarvam, {"do": "chat"}, "really")
    assert sarvam.earlier == (("I am bored", answer["reply"]["text"]),)


def test_invented_numbers_are_never_spoken(asha, sarvam, workout):
    sarvam.lines = ["Only 777 sets left!"]
    assert "error" in say(asha, workout, sarvam, {"do": "chat"}, "how long")


@pytest.mark.parametrize("order", [{"do": "log", "reps": 5}, {"do": "noise"}, {"do": "yes"}])
def test_pain_always_comes_before_the_order(asha, sarvam, workout, order):
    say(asha, workout, sarvam, {"do": "log", "reps": 12, "weight": 20})
    sarvam.message_scores = {**CALM, "unwell": 0.95}
    sarvam.lines = ["Stop here. That is a good decision."]
    answer = say(asha, workout, sarvam, order, "my shoulder hurts")
    assert answer["action"]["do"] == "hurt"
    assert answer["reply"]["mode"] == "support"
    assert saved(asha) == []


def test_crying_out_counts_as_pain_even_if_prism_misses_it(asha, sarvam, workout):
    sarvam.lines = ["Stop here. That is a good decision."]
    answer = say(asha, workout, sarvam, {"do": "hurt"}, "Oh, my knees.")
    assert answer["action"]["do"] == "hurt"
    assert answer["reply"]["mode"] == "support"


def test_an_emergency_gets_the_fixed_words(asha, sarvam, workout):
    answer = say(asha, workout, sarvam, {"do": "chat"}, "I have chest pain and I can't breathe")
    assert answer["reply"]["mode"] == "emergency"
    assert "112" in answer["reply"]["text"]


def test_noise_and_silence_get_no_answer(asha, sarvam, workout):
    assert set(say(asha, workout, sarvam, {"do": "noise"})) == {"action"}
    sarvam.heard = ""
    form = {"exercise": workout["exercises"][0]["name"]}
    answer = asha.post(f"/api/v1/workouts/{workout['id']}/hear", files=CLIP, data=form)
    assert dict(events(answer)) == {"action": {"do": "none"}}


def test_a_clip_is_heard_with_the_names_of_the_exercises(asha, sarvam, workout, monkeypatch):
    sarvam.heard, sarvam.order = "twelve reps", {"do": "log", "reps": 12, "weight": 20}
    told = []
    hear = sarvam.hear
    monkeypatch.setattr(sarvam, "hear", lambda *a: told.append(a[3]) or hear(*a))
    form = {"exercise": workout["exercises"][0]["name"]}
    answer = asha.post(f"/api/v1/workouts/{workout['id']}/hear", files=CLIP, data=form)
    got = dict(events(answer))
    assert got["transcript"]["text"] == "twelve reps"
    assert got["action"]["do"] == "ask"
    assert [one["step"] for one in got["steps"]["steps"]] == [
        "heard",
        "decided",
        "understood",
        "spoke",
    ]
    assert told == [[one["name"] for one in workout["exercises"]]]


def test_the_buttons_answer_too(asha, sarvam, workout):
    path = f"/api/v1/workouts/{workout['id']}/answer"
    say(asha, workout, sarvam, {"do": "log", "reps": 12, "weight": 20})
    answer = asha.post(path, json={"yes": True}).json()
    assert answer["action"]["do"] == "saved"
    assert len(answer["open"]["sets"]) == 1
    assert asha.post(path, json={"yes": True}).json()["action"]["do"] == "none"


def test_nobody_reaches_somebody_elses_workout(asha, sarvam, workout):
    asha.cookies.clear()
    asha.post("/api/v1/players", json=ASHA)
    assert "error" in say(asha, workout, sarvam, {"do": "log", "reps": 5})
    path = f"/api/v1/workouts/{workout['id']}/answer"
    assert asha.post(path, json={"yes": True}).status_code == 409


def test_a_day_has_only_so_many_orders(asha, sarvam, workout, monkeypatch):
    monkeypatch.setattr(get_settings(), "live_turns_per_player_per_day", 1)
    say(asha, workout, sarvam, {"do": "rest"})
    again = asha.post(f"/api/v1/workouts/{workout['id']}/say", json={"text": "a", "exercise": "b"})
    assert again.status_code == 429


def test_when_sarvam_is_down_the_player_is_told(asha, sarvam, workout):
    sarvam.broken = {"talk"}
    assert "error" in say(asha, workout, sarvam, {"do": "rest"})


@pytest.mark.parametrize(
    "answer", ["", "no json", '{"do": "dance"}', '{"do": "log", "reps": -4}', '{"do": [}']
)
def test_an_answer_that_is_no_order_is_treated_as_talk(answer):
    assert live.read_order(answer).do == "chat"


def test_every_language_has_every_line_with_the_same_numbers():
    script = live.script()
    assert set(script) == set(LANGUAGES)
    for language, lines in script.items():
        assert set(lines) == set(script["english"]), language
        for key, line in lines.items():
            assert sorted(re.findall(r"\{[^}]*\}", line)) == sorted(
                re.findall(r"\{[^}]*\}", script["english"][key])
            ), (language, key)


def test_busy_equipment_is_swapped_only_after_a_yes(asha, sarvam, workout):
    first = workout["exercises"][0]["name"]
    asked = say(asha, workout, sarvam, {"do": "busy", "equipment": "nonsense"})["action"]
    assert (asked["do"], asked["kind"], asked["exercise"]) == ("ask", "swap", first)
    assert gym.match(gym.BY_NAME[first], gym.BY_NAME[asked["to"]]) in ("move", "close")
    here = asha.get("/api/v1/gym").json()
    station = gym.BY_NAME[first].stations[0]
    assert list(here["stations"]["busy"]) == [station]
    assert here["open"]["exercises"][0]["name"] == first

    done = say(asha, workout, sarvam, {"do": "yes"})
    assert done["action"]["do"] == "swapped"
    assert done["action"]["open_workout"]["exercises"][0]["name"] == asked["to"]
    assert asked["to"] in done["reply"]["text"]


def test_busy_equipment_can_wait_until_later(asha, sarvam, workout):
    first, second = (one["name"] for one in workout["exercises"][:2])
    say(asha, workout, sarvam, {"do": "busy"})
    assert say(asha, workout, sarvam, {"do": "no"})["action"]["do"] == "dropped"
    # With a set of it done, the rest of the sets wait instead of turning into another exercise.
    log(asha, workout, first, 1)
    later = say(asha, workout, sarvam, {"do": "busy"})["action"]
    assert (later["do"], later["exercise"]) == ("open", second)


def test_the_end_can_be_rated_by_voice(asha, sarvam, workout):
    log(asha, workout, workout["exercises"][0]["name"], 1)
    # Before the end, "hard" is no rating.
    early = say(asha, workout, sarvam, {"do": "rate", "effort": 4})["action"]
    assert early["do"] == "none"
    say(asha, workout, sarvam, {"do": "finish"})
    assert "How hard" in say(asha, workout, sarvam, {"do": "yes"})["reply"]["text"]
    assert "how hard it was" in sarvam.orders
    rated = say(asha, workout, sarvam, {"do": "rate", "effort": 4})["action"]
    assert (rated["do"], rated["effort"]) == ("rate", 4)


def test_music_orders_reach_the_app(asha, sarvam, workout):
    answer = say(asha, workout, sarvam, {"do": "music_next"})
    assert (answer["action"]["do"], answer["action"]["change"]) == ("music", "next")
    assert "audio" not in answer


def test_a_clear_set_is_saved_at_once(asha, sarvam, workout):
    first = workout["exercises"][0]
    done = say(asha, workout, sarvam, {"do": "log", "reps": 12}, "I completed 12 reps")
    assert done["action"]["do"] == "saved"
    assert done["reply"]["text"].startswith("12 reps")
    assert "Saved. Sets left here" in done["reply"]["text"]
    assert [(name, reps) for name, _, reps, _ in saved(asha)] == [(first["name"], 12)]


def test_a_number_that_the_model_repeats_was_said_before(asha, sarvam, workout):
    lift = next(one for one in workout["exercises"] if one["weight"])
    kilos = int(lift["weight"])
    say(asha, workout, sarvam, {"do": "log", "weight": kilos}, f"Log {kilos} kilos", lift["name"])
    order = {"do": "log", "reps": 10, "weight": kilos}
    done = say(asha, workout, sarvam, order, "दस", lift["name"])
    assert done["action"]["do"] == "saved"


def test_number_words_count_as_said(asha, sarvam, workout):
    for n, words in enumerate(("twelve reps done", "बारह reps हो गए", "పన్నెండు reps అయ్యాయి"), 1):
        done = say(asha, workout, sarvam, {"do": "log", "reps": 12}, words)
        assert done["action"]["do"] == "saved"
        assert len(saved(asha)) == n


def test_weight_first_and_then_the_repetitions(asha, sarvam, workout):
    weight = next(one for one in workout["exercises"] if one["weight"])
    kilos = int(weight["weight"])
    log20 = {"do": "log", "weight": kilos}
    asked = say(asha, workout, sarvam, log20, f"Log {kilos} kilograms", weight["name"])
    assert asked["reply"]["text"] == "How many reps?"
    done = say(asha, workout, sarvam, {"do": "log", "reps": 10}, "10", weight["name"])
    assert done["action"]["do"] == "saved"
    assert saved(asha) == [(weight["name"], 1, 10, kilos)]


@pytest.mark.parametrize(
    "order, words",
    [
        ({"reps": 12}, "I did 20 reps"),
        ({"reps": 120}, "I did 120 reps"),
        ({"reps": 12, "weight": 400}, "12 reps with 400 kilos"),
        ({"reps": 12, "weight": 30}, "12 reps with 13 kilos"),
    ],
)
def test_a_doubtful_number_is_asked_about_first(asha, sarvam, workout, order, words):
    asked = say(asha, workout, sarvam, {"do": "log", **order}, words)
    assert asked["action"]["do"] == "ask"
    assert saved(asha) == []


def test_a_bare_order_needs_no_model(asha, sarvam, workout):
    sarvam.broken = {"talk", "judge"}
    assert say(asha, workout, sarvam, {}, "Start rest timer.")["action"]["do"] == "rest"
    assert say(asha, workout, sarvam, {}, "Skip")["action"]["do"] == "open"
    assert "XP" in say(asha, workout, sarvam, {}, "How much XP did I earn?")["reply"]["text"]
