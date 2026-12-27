"""Feedback about the game: players send and delete their own, and only the maker reads it all."""

from datetime import timedelta

import pytest

from levelup import feedback
from levelup.db import get_pool
from levelup.settings import get_settings
from tests.conftest import ASHA, MONDAY

KEY = "a-long-key-made-by-render"
NOTE = {"about": "idea", "words": "Add a skipping rope mission", "may_quote": True}


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setattr(get_settings(), "feedback_key", KEY)


@pytest.fixture(autouse=True)
def clean(client):
    feedback.visitors.clear()
    with get_pool().connection() as connection:
        connection.execute("truncate feedback")


def write(client, address="1.2.3.4", **changes):
    """A note from somebody without a character."""
    note = {"about": "like", "words": "So cute", "language": "telugu", **changes}
    headers = {"x-forwarded-for": address}
    return client.post("/api/v1/feedback/visitor", json=note, headers=headers)


def send(client, **changes):
    return client.post("/api/v1/feedback", json={**NOTE, **changes})


def inbox(client, key=KEY):
    return client.get("/api/v1/inbox", headers={"Authorization": f"Bearer {key}"})


def test_the_maker_reads_what_a_player_wrote(player, key):
    assert send(player, words="  Love Captain Goro  ").json() == {"help": None}
    (one,) = inbox(player).json()
    assert one["words"] == "Love Captain Goro"
    assert (one["name"], one["about"], one["may_quote"]) == ("Asha", "idea", True)


def test_nobody_is_quoted_without_a_yes(player, key):
    player.post("/api/v1/feedback", json={"about": "like", "words": "Fun"})
    assert inbox(player).json()[0]["may_quote"] is False


def test_nobody_under_18_is_quoted(new_client, client, key):
    teen = new_client({**ASHA, "age_band": "teen"})
    send(teen)
    assert inbox(client).json()[0]["may_quote"] is False


def test_the_inbox_needs_the_key(player, key):
    send(player)
    assert player.get("/api/v1/inbox").status_code == 403
    assert inbox(player, "wrong").status_code == 403
    assert inbox(player).headers["cache-control"] == "no-store"


@pytest.mark.parametrize("weak", ["", "short"])
def test_without_a_good_key_the_inbox_stays_shut(player, monkeypatch, weak):
    monkeypatch.setattr(get_settings(), "feedback_key", weak)
    assert inbox(player, weak).status_code == 403


def test_players_see_and_delete_only_their_own(player, new_client):
    ravi = new_client({**ASHA, "nickname": "Ravi"})
    send(player)
    (mine,) = player.get("/api/v1/feedback").json()
    assert ravi.get("/api/v1/feedback").json() == []
    ravi.delete(f"/api/v1/feedback/{mine['id']}")
    assert len(player.get("/api/v1/feedback").json()) == 1
    player.delete(f"/api/v1/feedback/{mine['id']}")
    assert player.get("/api/v1/feedback").json() == []


def test_deleting_the_character_deletes_the_feedback(player, client, key):
    send(player)
    player.delete("/api/v1/players/me")
    assert inbox(client).json() == []


@pytest.mark.parametrize("words", ["", "   ", "x" * 1001])
def test_empty_and_endless_feedback_is_refused(player, words):
    assert send(player, words=words).status_code == 422


def test_a_day_has_a_limit(asha, clock):
    assert {send(asha).status_code for _ in range(feedback.A_DAY)} == {201}
    assert send(asha).status_code == 429
    clock(MONDAY + timedelta(days=1, minutes=1))
    assert send(asha).status_code == 201


def test_someone_in_danger_gets_help_at_once(player):
    assert "112" in send(player, about="problem", words="I have chest pain").json()["help"]


def test_strangers_have_no_feedback(client):
    assert send(client).status_code == 401


def test_visitors_write_without_a_character(client, key):
    assert write(client, name="  Meena   K ").status_code == 201
    assert write(client).json() == {"help": None}
    nameless, meena = inbox(client).json()
    assert (meena["name"], meena["language"], meena["plays"]) == ("Meena K", "telugu", False)
    assert nameless["name"] is None
    assert nameless["may_quote"] is False


def test_one_visitor_has_a_limit_and_so_do_all_of_them(client, monkeypatch):
    assert {write(client).status_code for _ in range(feedback.A_DAY)} == {201}
    assert write(client).status_code == 429
    assert write(client, address="5.6.7.8").status_code == 201
    monkeypatch.setattr(feedback, "FROM_VISITORS", feedback.A_DAY + 1)
    assert write(client, address="9.9.9.9").status_code == 429


def test_a_visitor_in_danger_gets_help_too(client):
    assert "112" in write(client, language="english", words="I have chest pain").json()["help"]


def show(client, feedback_id, shown=True, key=KEY):
    headers = {"Authorization": f"Bearer {key}"}
    return client.put(f"/api/v1/inbox/{feedback_id}", json={"shown": shown}, headers=headers)


def wall(client):
    return client.get("/api/v1/feedback/wall").json()


def test_the_main_page_shows_only_what_the_maker_picked(client, key):
    write(client, name="Meena", may_quote=True)
    assert wall(client) == []
    (note,) = inbox(client).json()
    assert show(client, note["id"], key="wrong").status_code == 403
    assert wall(client) == []
    assert show(client, note["id"]).status_code == 204
    (one,) = wall(client)
    assert set(one) == {"id", "about", "words", "language", "name"}
    assert (one["words"], one["name"]) == ("So cute", "Meena")
    assert inbox(client).json()[0]["shown"] is True
    show(client, note["id"], shown=False)
    assert wall(client) == []


def test_what_is_private_can_never_be_shown(client, key):
    write(client)
    (note,) = inbox(client).json()
    assert show(client, note["id"]).status_code == 409
    assert wall(client) == []


def test_a_player_who_deletes_a_message_takes_it_off_the_main_page(player, key):
    send(player)
    (note,) = inbox(player).json()
    show(player, note["id"])
    assert len(wall(player)) == 1
    player.delete(f"/api/v1/feedback/{note['id']}")
    assert wall(player) == []
