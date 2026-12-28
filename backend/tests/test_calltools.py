"""What the mentor looks up and changes during a live call, asked for by Sarvam's agent."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from levelup import calltools, main
from tests.conftest import ASHA, CALM, MONDAY
from tests.test_calls import CALLS, address, agents  # noqa: F401
from tests.test_habits import add, dashboard
from tests.test_tools import amount


@pytest.fixture
def call(asha, agents):  # noqa: F811
    """The id of a call that is going on."""
    call_id = asha.post(CALLS).json()["id"]
    assert asha.get(address(call_id)).status_code == 200
    return call_id


def ask(call_id, tool, spoken="", status=200, **arguments):
    """Sarvam has no session of the player's, only the id of the call."""
    body = {"call_key": call_id, "said": spoken, **arguments}
    answer = TestClient(main.app).post(f"/api/v1/call-tools/{tool}", json=body)
    assert answer.status_code == status, answer.text
    return answer.json().get("result")


def changes(client, call_id):
    return client.get(f"{CALLS}/{call_id}/changes").json()


def test_the_mentor_reads_the_real_record_in_a_call(asha, call):
    xp = dashboard(asha)["progress"]["xp"]
    assert f"They have {xp} XP" in ask(call, "look_up", topics="progress, plan")
    assert "Today's mission is" in ask(call, "look_up", topics=["plan"])
    assert changes(asha, call) == []


def test_a_habit_is_marked_and_taken_back_in_a_call(asha, call):
    add(asha, "water", target=8)
    told = ask(call, "log_habit", "I drank 3 glasses", habit="water", amount="3")
    assert "marked their water habit: 3 of 8" in told
    assert amount(asha, "water")["amount"] == 3
    assert changes(asha, call) == [
        {"text": "Done. It is on your list for today.", "action": {"do": "refresh", "undo": True}}
    ]
    assert "took back" in ask(call, "undo", "No, that is wrong")
    assert amount(asha, "water")["amount"] == 0
    assert ask(call, "undo", "No") == calltools.NOTHING_TO_UNDO


def test_a_request_that_is_sent_twice_counts_once(asha, call):
    add(asha, "water", target=8)
    for _ in range(2):
        told = ask(call, "log_habit", "I drank 3 glasses", habit="water", amount=3)
    assert "only once" in told and amount(asha, "water")["amount"] == 3
    ask(call, "log_habit", "And then 3 more", habit="water", amount=3)
    assert amount(asha, "water")["amount"] == 6


@pytest.mark.parametrize(
    ("spoken", "arguments"),
    [
        ("I drank some water", {"amount": 3}),  # Made up by the agent.
        ("I drank 3 glasses", {"amount": 9}),
        ("I drank 3 glasses", {}),  # Left out by the agent.
    ],
)
def test_a_number_nobody_said_is_not_marked(asha, call, spoken, arguments):
    add(asha, "water", target=8)
    assert "Nothing was marked" in ask(call, "log_habit", spoken, habit="water", **arguments)
    assert amount(asha, "water")["amount"] == 0 and changes(asha, call) == []


def test_a_habit_of_their_own_is_matched_here_and_never_named(asha, call):
    assert ask(call, "log_habit", "Done", habit="water") == calltools.NO_HABITS
    add(asha, "custom", name="Quit smoking", target=1)
    told = ask(call, "log_habit", "I did quit smoking today", habit="other")
    assert "a habit of their own" in told and "smoking" not in told
    assert "smoking" not in ask(call, "look_up", topics="habits patterns").lower()
    assert amount(asha, "custom")["amount"] == 1


def test_a_workout_opens_when_the_call_ends(asha, call):
    assert calltools.AFTER_THE_CALL in ask(call, "start_workout", "Let us go", which="mission")
    assert changes(asha, call)[-1]["action"] == {"do": "open", "tab": "train", "start": True}


def test_no_workout_starts_for_somebody_who_is_hurt(asha, call, sarvam):
    sarvam.message_scores = CALM | {"unwell": 0.9}
    asha.post(f"{CALLS}/{call}/heard", json={"text": "my knee hurts"})
    assert "Rest is right" in ask(call, "start_workout", "Start", which="mission")
    assert changes(asha, call) == []


def test_the_mission_and_the_tone_change_in_a_call(asha, call):
    assert "minutes" in ask(call, "shorten_mission", "Make it shorter")
    assert ask(call, "shorten_mission", "Shorter still") == calltools.CANT_SHORTEN
    assert "never tease" in ask(call, "change_tone", "Be nice", tone="cheer")
    assert dashboard(asha)["player"]["motivation"] == "cheer"


def test_only_an_offer_that_was_made_can_be_accepted(new_client, clock, agents):  # noqa: F811
    asha = new_client(ASHA | {"session_minutes": 20, "training_days": list(range(7))})
    clock(MONDAY + timedelta(days=3))
    call = asha.post(CALLS).json()["id"]
    asha.get(address(call))
    before = dashboard(asha)["mission"]["minutes"]
    # A yes to "shall we start?" is no yes to an offer the mentor never mentioned.
    assert ask(call, "answer_offer", "Yes", yes=True) == calltools.NO_OFFER
    assert dashboard(asha)["mission"]["minutes"] == before
    assert "You offer" in ask(call, "look_up", topics="patterns")
    assert "cut today's mission" in ask(call, "answer_offer", "Yes, do that", yes="true")
    assert dashboard(asha)["mission"]["minutes"] < before


def test_a_call_that_is_over_opens_nothing(asha, clock, call, new_client):
    add(asha, "water")
    unknown = "00000000-0000-0000-0000-000000000000"
    ask(unknown, "look_up", status=404, topics="progress")
    other = new_client(ASHA | {"nickname": "Ravi"})
    assert other.get(f"{CALLS}/{call}/changes").status_code == 404
    waiting = asha.post(CALLS).json()["id"]  # Never connected.
    ask(waiting, "look_up", status=404, topics="progress")
    clock(MONDAY + timedelta(minutes=5))
    ask(call, "log_habit", status=404, habit="water")


def test_requests_run_out(asha, call, monkeypatch):
    monkeypatch.setattr(calltools, "MOST_ASKED", 1)
    ask(call, "look_up", topics="progress")
    ask(call, "look_up", status=404, topics="progress")


def test_nonsense_changes_nothing(asha, call):
    assert ask(call, "look_up", topics="weather") == calltools.NOT_CLEAR
    assert ask(call, "change_tone", tone="") == calltools.NOT_CLEAR
    ask(call, "delete_everything", status=422)
