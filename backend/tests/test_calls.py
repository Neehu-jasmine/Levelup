"""Live calls with the mentor on Sarvam's Voice Agents."""

import httpx
import pytest

from levelup import calls
from levelup.settings import get_settings
from tests.conftest import ASHA, CALM

CALLS = "/api/v1/calls"


@pytest.fixture
def agents(monkeypatch):
    """Stands in for Sarvam's Voice Agents and keeps what it was asked."""
    asked = []

    def get(url, params, headers, timeout):
        asked.append((url, headers))
        return httpx.Response(
            asked_status[0],
            json={"url": "wss://sarvam.test/one-call", "reference_id": "r1"},
            request=httpx.Request("GET", url),
        )

    asked_status = [200]
    asked_status.append(asked)
    monkeypatch.setattr(calls.httpx, "get", get)
    monkeypatch.setattr(calls, "line", calls.Line())
    monkeypatch.setattr(get_settings(), "sarvam_agents_key", "agents-key")
    monkeypatch.setattr(get_settings(), "sarvam_agents_app", "mentor")
    return asked_status


def address(call_id):
    return f"{CALLS}/{call_id}/orgs/-/workspaces/-/apps/-/url?interaction_type=call"


def test_a_call_starts_with_the_players_facts_and_never_shows_the_key(player, agents):
    assert player.get(CALLS).json() == {"ready": True, "left": 2, "minutes": 3}
    started = player.post(CALLS)
    assert started.status_code == 201
    call = started.json()
    assert call["facts"]["player_name"] == "Asha"
    assert call["facts"]["call_key"] == call["id"]
    assert call["facts"]["mentor_name"] == "Captain Goro"
    assert "Today's mission is" in call["facts"]["today"]
    assert call["resting"] is False

    given = player.get(address(call["id"]))
    assert given.json() == {"url": "wss://sarvam.test/one-call", "reference_id": "r1"}
    url, headers = agents[1][-1]
    assert url.endswith("/apps/mentor/url") and headers == {"X-API-Key": "agents-key"}
    assert "agents-key" not in started.text + given.text
    # One call, one address.
    assert player.get(address(call["id"])).status_code == 404
    assert player.get(CALLS).json()["left"] == 1


def test_calls_run_out_for_a_player_and_for_everybody(player, new_client, agents, monkeypatch):
    assert [player.post(CALLS).status_code for _ in range(3)] == [201, 201, 429]
    monkeypatch.setattr(get_settings(), "calls_per_day", 3)
    other = new_client(ASHA | {"nickname": "Ravi"})
    assert other.get(CALLS).json()["left"] == 1
    assert [other.post(CALLS).status_code for _ in range(2)] == [201, 429]


def test_nobody_can_use_somebody_elses_call(player, new_client, agents, sarvam):
    call_id = player.post(CALLS).json()["id"]
    other = new_client(ASHA | {"nickname": "Ravi"})
    assert other.get(address(call_id)).status_code == 404
    assert other.post(f"{CALLS}/{call_id}/heard", json={"text": "hello"}).status_code == 404


def test_a_call_the_mentor_never_answers_is_not_counted(player, agents):
    call_id = player.post(CALLS).json()["id"]
    agents[0] = 503
    failed = player.get(address(call_id))
    assert failed.status_code == 502 and "wasn't counted" in failed.json()["detail"]
    assert player.get(CALLS).json()["left"] == 2


def test_the_button_is_hidden_while_sarvam_refuses_our_key(player, agents, monkeypatch):
    agents[0] = 401
    assert player.get(CALLS).json()["ready"] is False
    player.get(CALLS)
    assert len(agents[1]) == 1  # Not asked again on every visit.
    monkeypatch.setattr(calls.line, "_ask_again", 0.0)
    agents[0] = 200
    assert player.get(CALLS).json()["ready"] is True


@pytest.mark.parametrize(
    ("said", "scores", "mode", "helped"),
    [
        ("I will start on Monday", CALM, "coach", None),
        ("my knee hurts", CALM | {"unwell": 0.9}, "support", None),
        ("words", CALM | {"emergency": 0.9}, "emergency", "112"),
        ("words", CALM | {"crisis": 0.9}, "crisis", "14416"),
    ],
)
def test_what_is_said_in_a_call_is_checked(player, agents, sarvam, said, scores, mode, helped):
    sarvam.message_scores = scores
    call_id = player.post(CALLS).json()["id"]
    heard = player.post(f"{CALLS}/{call_id}/heard", json={"text": said}).json()
    assert heard["mode"] == mode
    assert (helped in heard["help"]) if helped else heard["help"] is None
    resting = player.get("/api/v1/dashboard").json()["score"]["resting_today"]
    assert resting is (mode != "coach")
    if resting:  # The next call starts gently and knows no mission.
        after = player.post(CALLS).json()
        assert after["resting"] is True and after["facts"]["today"] == calls.RESTING


def test_checks_stop_after_a_long_call(player, agents, sarvam, monkeypatch):
    monkeypatch.setattr(calls, "CHECKS", 1)
    sarvam.message_scores = CALM
    call_id = player.post(CALLS).json()["id"]
    path = f"{CALLS}/{call_id}/heard"
    assert [player.post(path, json={"text": "hi"}).status_code for _ in range(2)] == [200, 404]
