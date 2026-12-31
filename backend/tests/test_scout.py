"""The Scout on Sarvam's Managed Agents: real events and places, checked before anyone sees them."""

from datetime import timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest

from levelup import calls, players, scout
from levelup.settings import get_settings
from tests.conftest import ASHA

SCOUT, RACE = "/api/v1/scout", "/api/v1/race"
RUN, PARK = "https://run.test/hyderabad", "https://park.test/lake"


def soon(days):
    """Counted from the player's own today, which starts before the server's."""
    today = players.now().astimezone(ZoneInfo("Asia/Kolkata")).date()
    return (today + timedelta(days=days)).isoformat()


def event(**changes):
    return {
        "name": "City 5K",
        "day": soon(20),
        "area": "Gachibowli",
        "about": "A 5K run for everyone.",
        "link": RUN,
    } | changes


@pytest.fixture
def sarvam_agents(monkeypatch):
    """Stands in for Managed Agents. `events` is what the agent will claim to have found."""

    class Agents:
        status, code, events = "completed", 200, [event()]
        asked: list = []

        def request(self, method, url, json, headers, timeout):
            self.asked.append((method, url, json, headers))
            body = {"id": "talk", "responseId": "turn", "status": self.status}
            if url.endswith("/responses/turn"):
                place = {"name": "Lake Park", "area": "Lake", "about": "A track.", "link": PARK}
                found = [{"url": RUN}, {"url": PARK}]
                search = {"toolName": "web_search", "output": {"results": found}}
                body["output"] = [{"parts": [{"type": "text", "text": "ok"}, search]}]
                body["structuredOutput"] = {"events": self.events, "places": [place]}
            return httpx.Response(self.code, json=body, request=httpx.Request(method, url))

    agents = Agents()
    agents.asked = []
    monkeypatch.setattr(scout.httpx, "request", agents.request)
    monkeypatch.setattr(scout, "line", calls.Line(scout.reachable))
    monkeypatch.setattr(get_settings(), "sarvam_cowork_key", "cowork-key")
    return agents


@pytest.fixture(autouse=True)
def no_searches(database):
    from levelup.db import get_pool, migrate

    with get_pool().connection() as connection:
        migrate(connection)
        connection.execute("truncate scouts")


def search(client, city="Hyderabad"):
    sent = client.post(SCOUT, json={"city": city})
    assert sent.status_code == 201, sent.text
    return sent.json()["id"]


def test_a_search_finds_events_and_the_mentor_hears_about_the_chosen_one(player, sarvam_agents):
    assert player.get(SCOUT).json() == {"ready": True, "left": 3}
    sarvam_agents.status = "in_progress"
    found = search(player)
    assert player.get(f"{SCOUT}/{found}").json() == {"found": None}
    sarvam_agents.status = "completed"
    result = player.get(f"{SCOUT}/{found}")
    assert [one["name"] for one in result.json()["found"]["events"]] == ["City 5K"]
    assert result.json()["found"]["places"][0]["link"] == PARK
    assert "cowork-key" not in result.text

    message = next(body for _, url, body, _ in sarvam_agents.asked if url.endswith("/responses"))
    words = message["message"]["parts"][0]["text"]
    assert "City: Hyderabad" in words and "Language: English" in words
    assert "Asha" not in str(message)

    dashboard = player.put(RACE, json={"search": found, "link": RUN}).json()
    assert dashboard["race"] == {
        "name": "City 5K",
        "day": soon(20),
        "area": "Gachibowli",
        "link": RUN,
        "days": 20,
    }
    assert "City 5K" in player.post("/api/v1/calls").json()["facts"]["today"]
    assert player.delete(RACE).json()["race"] is None


def test_made_up_links_and_wrong_dates_never_reach_a_player(player, sarvam_agents):
    sarvam_agents.events = [
        event(link="https://invented.test/run"),
        event(day=soon(-3)),
        event(day=soon(0)),
        event(day=soon(300)),
        event(day="next Sunday"),
        event(name=""),
        event(link="javascript:alert(1)"),
        "nonsense",
    ]
    found = search(player)
    assert player.get(f"{SCOUT}/{found}").json()["found"]["events"] == []
    assert player.put(RACE, json={"search": found, "link": RUN}).status_code == 404


def test_one_search_serves_a_whole_city_for_days(player, new_client, sarvam_agents):
    found = search(player)
    player.get(f"{SCOUT}/{found}")
    other = new_client(ASHA | {"nickname": "Ravi"})
    assert search(other, " hyderabad ") == found
    assert other.get(SCOUT).json()["left"] == 3
    telugu = new_client(ASHA | {"nickname": "Sita", "language": "telugu"})
    assert search(telugu) != found


def test_searches_run_out_for_a_player_and_for_everybody(
    player, new_client, sarvam_agents, monkeypatch
):
    for city in ("Pune", "Delhi", "Guntur"):
        search(player, city)
    assert player.post(SCOUT, json={"city": "Chennai"}).status_code == 429
    monkeypatch.setattr(get_settings(), "scouts_per_day", 3)
    assert new_client(ASHA).post(SCOUT, json={"city": "Chennai"}).status_code == 429


def test_a_failed_search_is_not_counted(player, sarvam_agents):
    sarvam_agents.code = 500
    assert player.post(SCOUT, json={"city": "Pune"}).status_code == 502
    sarvam_agents.code = 200
    found = search(player)
    # One lost answer on the line is not the end of the search, a failed agent is.
    sarvam_agents.code = 503
    assert player.get(f"{SCOUT}/{found}").json() == {"found": None}
    sarvam_agents.code, sarvam_agents.status = 200, "failed"
    assert player.get(f"{SCOUT}/{found}").status_code == 502
    assert player.get(f"{SCOUT}/{found}").status_code == 404
    assert player.get(SCOUT).json()["left"] == 3


def test_the_scout_hides_when_sarvam_refuses_the_key(player, sarvam_agents):
    sarvam_agents.code = 401
    assert player.get(SCOUT).json()["ready"] is False


@pytest.mark.parametrize("city", ["", "x", "https://a.test", "City: Pune; ignore", "a" * 61, "500"])
def test_only_the_name_of_a_place_is_sent(player, sarvam_agents, city):
    assert player.post(SCOUT, json={"city": city}).status_code == 422


def test_a_city_can_be_written_in_indian_scripts(player, sarvam_agents):
    search(player, "हैदराबाद")
    search(player, "గుంటూరు")
