"""What a mentor looks up and does for somebody who just talks to them."""

from datetime import timedelta

import pytest

from levelup import habits
from levelup.db import get_pool
from tests.conftest import ASHA, CALM, MONDAY
from tests.test_api import events, voice
from tests.test_habits import add, dashboard, look
from tests.test_rpg import train

DAY = timedelta(days=1)


@pytest.fixture(autouse=True)
def calm(sarvam):
    sarvam.message_scores = CALM
    sarvam.lines = ["Here you go."]


def say(client, sarvam, text, *picks):
    sarvam.picks = list(picks)
    return events(client.post("/api/v1/companion/text", json={"text": text}))


def look_up(client, sarvam, *topics):
    say(client, sarvam, "How is it going?", ("look_up", {"topics": list(topics)}))
    return sarvam.prompts[-1]


def amount(client, category):
    return next(one for one in dashboard(client)["habits"]["today"] if one["category"] == category)


# Looking things up


def test_answers_come_from_the_real_record(asha, sarvam, clock):
    train(asha, clock, 0)
    clock(MONDAY + DAY)
    xp = dashboard(asha)["progress"]["xp"]
    assert f"They have {xp} XP" in look_up(asha, sarvam, "progress")
    assert (
        "yesterday strength for" in look_up(asha, sarvam, "workouts")
        or "yesterday" in (sarvam.prompts[-1])
    )
    assert "Today's mission is" in look_up(asha, sarvam, "plan")
    assert "achievement cards" in look_up(asha, sarvam, "achievements")
    assert "not checked in" in look_up(asha, sarvam, "recovery")
    assert "not set up step counting" in look_up(asha, sarvam, "steps")
    assert "no habits yet" in look_up(asha, sarvam, "habits")


def test_a_number_nobody_gave_is_never_spoken(asha, sarvam):
    sarvam.lines = ["You lifted 700 kilos!", "Still 700.", "700!"]
    reply = say(asha, sarvam, "What did I lift?", ("look_up", {"topics": ["workouts"]}))["reply"]
    assert reply["stored"] and "700" not in reply["text"]


def test_a_claim_that_the_facts_do_not_hold_is_never_spoken(asha, sarvam):
    sarvam.reply_scores = [{"body": 0.02, "wrong": 0.9}]
    said = say(asha, sarvam, "How is it going?", ("look_up", {"topics": ["progress"]}))
    assert said["reply"]["stored"]


def test_private_things_stay_private(asha, sarvam, clock):
    add(asha, "custom", name="Quit smoking", target=1)
    add(asha, "sleep")
    clock(MONDAY + DAY)
    told = look_up(asha, sarvam, "habits", "patterns", "recovery")
    assert "a habit of their own" in told.lower()
    for hidden in ("Quit", "smoking"):
        assert hidden not in told
        assert hidden not in sarvam.router + str(sarvam.tools)


def test_an_excuse_is_still_roasted(asha, sarvam):
    sarvam.message_scores = {**CALM, "excuse": 0.95, "later": 0.9}
    said = say(asha, sarvam, "I will start tomorrow", ("start_workout", {"which": "mission"}))
    assert said["reply"]["excuse"] and "action" not in said


def test_a_question_that_sounds_like_an_excuse_is_answered(asha, sarvam):
    sarvam.message_scores = {**CALM, "excuse": 0.95}
    pick = ("look_up", {"topics": ["progress"]})
    assert not say(asha, sarvam, "How many workouts have I done?", pick)["reply"]["excuse"]


@pytest.mark.parametrize("score, mode", [("unwell", "support"), ("crisis", "crisis")])
def test_nothing_is_done_for_somebody_who_is_not_well(asha, sarvam, score, mode):
    sarvam.message_scores = {**CALM, score: 0.95}
    said = say(asha, sarvam, "It hurts, start", ("start_workout", {"which": "mission"}))
    assert said["reply"]["mode"] == mode and "action" not in said


def test_a_medical_question_gets_no_opinion_and_no_tool(asha, sarvam):
    sarvam.message_scores = {**CALM, "medical": 0.9}
    said = say(asha, sarvam, "Which painkiller?", ("start_workout", {"which": "mission"}))
    assert "action" not in said
    assert "only a doctor or pharmacist" in sarvam.prompts[-1]


def test_without_a_router_it_is_only_a_talk(asha, sarvam):
    sarvam.broken = {"pick_tools"}
    assert say(asha, sarvam, "Hello")["reply"]["text"] == "Here you go."


# Doing things


def test_a_habit_is_really_marked_and_can_be_taken_back(asha, sarvam):
    add(asha, "water", target=8)
    drunk = ("log_habit", {"habit": "water", "amount": 3})
    said = say(asha, sarvam, "I drank three glasses of water", drunk)
    assert said["action"] == {"do": "refresh", "undo": True}
    assert "marked their water habit: 3 of 8" in sarvam.prompts[-1]
    assert amount(asha, "water")["amount"] == 3
    say(asha, sarvam, "And 2 more glasses", ("log_habit", {"habit": "water", "amount": 2}))
    assert amount(asha, "water")["amount"] == 5
    assert "undo" in {one["function"]["name"] for one in sarvam.tools}
    said = say(asha, sarvam, "No, that was wrong", ("undo", {}))
    assert said["reply"]["text"] == "No problem. It is off the list again."
    assert amount(asha, "water")["amount"] == 3


def test_an_excuse_takes_nothing_back(asha, sarvam):
    add(asha, "water")
    say(asha, sarvam, "Water done", ("log_habit", {"habit": "water"}))
    sarvam.message_scores = {**CALM, "excuse": 0.95, "later": 0.9}
    assert say(asha, sarvam, "I will do it tomorrow", ("undo", {}))["reply"]["excuse"]
    assert amount(asha, "water")["amount"] == 8


def test_what_is_marked_already_is_not_called_finished(asha, sarvam):
    add(asha, "water", target=8)
    drunk = ("log_habit", {"habit": "water", "amount": 3, "whole_day": True})
    say(asha, sarvam, "I drank 3 glasses", drunk)
    say(asha, sarvam, "I drank 3 glasses", drunk)
    assert "marked already, 3 of 8 glasses today" in sarvam.prompts[-1]


def test_undo_does_not_wait_forever(asha, sarvam, clock):
    add(asha, "water")
    say(asha, sarvam, "Water done", ("log_habit", {"habit": "water"}))
    clock(MONDAY + timedelta(minutes=11))
    say(asha, sarvam, "Undo it", ("undo", {}))
    assert amount(asha, "water")["amount"] == 8


def test_a_number_that_was_not_said_is_not_written_down(asha, sarvam):
    add(asha, "water")
    say(asha, sarvam, "I drank 3 glasses", ("log_habit", {"habit": "water", "amount": 8}))
    assert amount(asha, "water")["amount"] == 0
    assert "wasn't clear" in sarvam.prompts[-1]


def test_a_habit_of_their_own_is_found_by_its_name(asha, sarvam):
    add(asha, "custom", name="Guitar practice", target=1)
    say(asha, sarvam, "I did yoga", ("log_habit", {"habit": "other"}))
    assert amount(asha, "custom")["amount"] == 0
    say(asha, sarvam, "I did my guitar practice!", ("log_habit", {"habit": "other", "amount": 1}))
    assert amount(asha, "custom")["amount"] == 1


def test_what_the_app_counts_itself_is_not_ticked_by_voice(asha, sarvam):
    add(asha, "walking")
    say(asha, sarvam, "I walked today", ("log_habit", {"habit": "walking"}))
    assert "ticks itself" in sarvam.prompts[-1]


def test_a_workout_is_opened(asha, sarvam):
    said = say(asha, sarvam, "Start my workout", ("start_workout", {"which": "mission"}))
    assert said["action"] == {"do": "open", "tab": "train", "start": True}
    assert said["reply"]["text"] == "All right. Let us start!"


def test_nobody_is_sent_to_train_on_a_rest_day(asha, sarvam):
    asha.post("/api/v1/rest")
    said = say(asha, sarvam, "Start my workout", ("start_workout", {"which": "mission"}))
    assert "action" not in said and "resting today" in sarvam.prompts[-1]


def test_the_tone_changes_from_this_reply_on(asha, sarvam):
    said = say(asha, sarvam, "Stop roasting me", ("change_tone", {"tone": "cheer"}))
    assert said["reply"]["cheer"]
    assert dashboard(asha)["player"]["motivation"] == "cheer"


@pytest.mark.parametrize(
    "pick",
    [
        ("delete_player", {}),
        ("log_habit", {"habit": "water", "amount": -4}),
        ("change_tone", {"tone": "cruel"}),
        ("look_up", {"topics": ["passwords"]}),
        ("undo", {}),
        ("answer_offer", {"yes": True}),
    ],
)
def test_a_pick_that_is_not_allowed_does_nothing(asha, sarvam, pick):
    say(asha, sarvam, "Hello")  # The first talk of a day is a mission of its own.
    before = dashboard(asha)
    assert "action" not in say(asha, sarvam, "Do it", pick)
    assert dashboard(asha) == before


# Patterns


def test_missed_days_bring_an_offer_and_a_yes_makes_the_mission_short(new_client, clock, sarvam):
    asha = new_client(ASHA | {"session_minutes": 20, "training_days": list(range(7))})
    assert dashboard(asha)["mentor"]["offer"] is None
    clock(MONDAY + 3 * DAY)
    before = dashboard(asha)
    offer = before["mentor"]["offer"]
    assert offer["text"].startswith("The last 3 training days were hard to keep.")
    after = asha.post("/api/v1/offer", json={"key": offer["key"], "yes": True}).json()
    assert after["mission"]["minutes"] < before["mission"]["minutes"]
    assert after["mentor"]["offer"] is None


def test_a_no_is_respected(new_client, clock, sarvam):
    asha = new_client(ASHA | {"session_minutes": 20, "training_days": list(range(7))})
    clock(MONDAY + 3 * DAY)
    before = dashboard(asha)["mission"]
    said = say(asha, sarvam, "No, leave it", ("answer_offer", {"yes": False}))
    assert said["reply"]["text"] == "Fine. Everything stays as it is."
    now = dashboard(asha)
    assert now["mentor"]["offer"] is None and now["mission"] == before


def test_a_skipped_habit_is_made_smaller_only_after_a_yes(asha, sarvam, clock):
    add(asha, "water", target=8)
    clock(MONDAY + DAY)
    asha.post("/api/v1/rest")  # A day of rest is never a miss.
    for n in (2, 3, 4):
        assert dashboard(asha)["mentor"]["offer"] is None
        clock(MONDAY + n * DAY)
    offers = []
    for _ in range(3):  # The workout comes first. The habit has its turn after that.
        offer = dashboard(asha)["mentor"]["offer"]
        if offer is None or offer["key"].startswith("habit"):
            break
        offers.append(offer)
        asha.post("/api/v1/offer", json={"key": offer["key"], "yes": False})
    assert offer["text"] == (
        "Drinking water has been hard to keep lately. Shall I make it smaller: 4 glasses a day?"
    )
    assert look(asha)["habits"][0]["target"] == 8
    asha.post("/api/v1/offer", json={"key": offer["key"], "yes": True})
    assert look(asha)["habits"][0]["target"] == 4
    assert dashboard(asha)["mentor"]["offer"] is None


def test_no_offer_on_a_rest_day(new_client, clock):
    asha = new_client(ASHA | {"session_minutes": 20, "training_days": list(range(7))})
    clock(MONDAY + 3 * DAY)
    assert asha.post("/api/v1/rest").json()["mentor"]["offer"] is None


# Languages


@pytest.mark.parametrize(
    "words, heard, language",
    [
        ("నాకు ఎన్ని XP ఉన్నాయి", ("te-IN", 0.99), "telugu"),
        ("मेरे पास कितने अंक हैं", ("hi-IN", 0.99), "hindi"),
        ("आज का mission क्या है please", ("hi-IN", 0.99), "hinglish"),
        ("నాకు ఎన్ని XP ఉన్నాయి", ("te-IN", 0.5), "english"),
        ("అవును", ("te-IN", 0.99), "english"),
        ("کیا حال ہے دوست", ("ur-IN", 0.99), "english"),
    ],
)
def test_the_mentor_answers_in_the_language_that_was_spoken(asha, sarvam, words, heard, language):
    sarvam.heard, sarvam.language = words, heard
    sarvam.lines = ["XP!"]
    assert events(voice(asha))["reply"]["language"] == language
    assert dashboard(asha)["player"]["language"] == "english"


def test_a_short_english_order_keeps_the_language_of_the_settings(new_client, sarvam):
    ravi = new_client(ASHA | {"language": "telugu"})
    sarvam.heard, sarvam.language = "Start my workout", ("en-IN", 1.0)
    sarvam.lines = ["XP!"]
    assert events(voice(ravi))["reply"]["language"] == "telugu"
    sarvam.heard = "How many workouts have I finished so far?"
    assert events(voice(ravi))["reply"]["language"] == "english"


def test_typed_letters_say_which_language_it_is(asha, sarvam):
    sarvam.lines = ["XP!"]
    assert say(asha, sarvam, "నా వర్కౌట్ స్టార్ట్ చెయ్")["reply"]["language"] == "telugu"


# Achievement cards


def test_the_mentor_hands_over_a_card_that_was_really_won(asha, sarvam, clock):
    water = add(asha, "water")
    for n in range(3):
        clock(MONDAY + n * DAY)
        tick = {"day": (MONDAY + n * DAY).date().isoformat(), "amount": 8}
        asha.put(f"/api/v1/habits/{water}/log", json=tick)
    card = dashboard(asha)["cards"][0]
    sarvam.lines = [f"{card['title']} is yours!"]
    ask = {"key": card["key"]}
    said = events(asha.post("/api/v1/companion/achievement", json=ask))
    assert said["reply"]["text"] == f"{card['title']} is yours!"
    assert "It is for " in sarvam.prompts[-1]
    assert "The next card is" in sarvam.prompts[-1]

    sarvam.lines = ["You are the emperor of water!"]  # A prize that doesn't exist.
    said = events(asha.post("/api/v1/companion/achievement", json=ask))
    assert said["reply"]["stored"] and card["title"] in said["reply"]["text"]

    asha.post("/api/v1/achievements/seen", json={"keys": [card["key"]]})
    assert asha.post("/api/v1/companion/achievement", json=ask).status_code == 409


def test_voice_changes_belong_to_one_player(asha, new_client, sarvam):
    add(asha, "water")
    say(asha, sarvam, "Water done", ("log_habit", {"habit": "water"}))
    ravi = new_client(ASHA | {"nickname": "Ravi"})
    say(ravi, sarvam, "Undo it", ("undo", {}))
    assert amount(asha, "water")["amount"] == habits.KINDS["water"].usual
    with get_pool().connection() as connection:
        rows = connection.execute("select count(*) as n from voice_changes").fetchone()
    assert rows["n"] == 1
