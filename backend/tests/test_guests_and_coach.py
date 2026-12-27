"""Visitors without a character, the steps behind a reply, and the coach's voice."""

import pytest

from levelup import coach, guests
from levelup.db import get_pool
from levelup.languages import LANGUAGES
from levelup.missions import WARM_UP
from levelup.settings import get_settings
from tests.test_api import TEXT, events, voice

TRY = "/api/v1/try/text"
GUEST = {"universe": "avengers", "language": "telugu"}


@pytest.fixture(autouse=True)
def clean(client):
    with get_pool().connection() as connection:
        connection.execute("truncate guest_turns, coach_audio")


def rows(table):
    with get_pool().connection() as connection:
        return connection.execute(f"select count(*) n from {table}").fetchone()["n"]


def test_a_visitor_gets_a_spoken_roast_and_nothing_is_kept(client, sarvam):
    got = events(client.post(TRY, json={**GUEST, "text": "tomorrow"}))
    assert got["reply"]["mode"] == "coach"
    assert client.get(got["audio"]["url"]).content == b"mp3-bytes"
    assert sarvam.spoken[0][1] == LANGUAGES["telugu"]
    assert rows("players") == rows("talks") == 0


def test_a_reply_in_another_language_is_explained_in_english(client, sarvam):
    sarvam.lines = ["రేపు రాదు. లే!", "Tomorrow never comes. Get up!"]
    got = events(client.post(TRY, json={**GUEST, "text": "tomorrow"}))
    assert got["reply"]["text"] == "రేపు రాదు. లే!"
    assert got["english"]["text"] == "Tomorrow never comes. Get up!"
    got = events(client.post(TRY, json={**GUEST, "language": "english", "text": "tomorrow"}))
    assert "english" not in got


def test_a_visitor_can_speak(client):
    clip = {"clip": ("clip.webm", b"sound", "audio/webm;codecs=opus")}
    got = events(client.post("/api/v1/try/voice", files=clip, data=GUEST))
    assert got["transcript"]["text"] == "I will start tomorrow"
    assert [s["step"] for s in got["steps"]["steps"]] == [
        "heard",
        "decided",
        "wrote",
        "checked",
        "spoke",
    ]


def test_a_visitor_in_pain_is_not_roasted(client, sarvam):
    sarvam.message_scores = {**sarvam.message_scores, "unwell": 0.97}
    got = events(client.post(TRY, json={**GUEST, "text": "my knee hurts"}))
    assert got["reply"]["mode"] == "support"


def test_a_visitor_is_dared_and_the_mentor_admits_defeat(client, sarvam):
    client.post(TRY, json={**GUEST, "language": "english", "text": "tomorrow"})
    assert guests.DARE in sarvam.prompts[-1]

    sarvam.lines = ["Fine. I was wrong."]
    guest = {**GUEST, "language": "english"}
    got = events(client.post("/api/v1/try/victory", json=guest))
    assert "I was wrong about you" in sarvam.prompts[-1] and guests.DARE_DONE in sarvam.prompts[-1]
    assert (got["reply"]["text"], got["reply"]["intent"]) == ("Fine. I was wrong.", "win")
    assert client.get(got["audio"]["url"]).content == b"mp3-bytes"
    assert rows("guest_turns") == 1 and rows("players") == rows("talks") == 0


def test_visitors_have_their_own_limit_and_a_shared_one(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "turns_per_guest_per_day", 2)
    monkeypatch.setattr(get_settings(), "guest_turns_per_day", 3)

    def code(address):
        headers = {"x-forwarded-for": address}
        return client.post(TRY, json={**GUEST, "text": "no"}, headers=headers).status_code

    assert [code("1.1.1.1") for _ in range(3)] == [200, 200, 429]
    assert [code("2.2.2.2") for _ in range(2)] == [200, 429]


@pytest.mark.parametrize("wrong", [{"universe": "marvel"}, {"language": "french"}, {"text": ""}])
def test_visitors_cannot_send_nonsense(client, wrong):
    assert client.post(TRY, json={**GUEST, "text": "hi"} | wrong).status_code == 422


def test_a_players_reply_says_what_each_model_did(player):
    steps = events(voice(player))["steps"]["steps"]
    decided = steps[1]
    assert decided["model"] == "sarvam-prism" and decided["intent"] == "excuse"
    assert decided["scores"]["excuse"] == 0.95
    assert all(step["seconds"] >= 0 for step in steps)


def test_a_failed_check_is_shown_as_stopped(player, sarvam):
    sarvam.reply_scores = [{"body": 0.99, "crude": 0.02}]
    steps = events(player.post(TEXT, json={"text": "tomorrow"}))["steps"]["steps"]
    checked = next(step for step in steps if step["step"] == "checked")
    assert checked["safe"] is False


def test_the_coach_explains_an_exercise_and_pays_for_the_voice_once(player, sarvam):
    line = player.get("/api/v1/dashboard").json()["mission"]["timeline"][0]["line"]
    for _ in range(2):
        assert player.get(f"/api/v1/coach/{line}").content == b"mp3-bytes"
    assert len(sarvam.spoken) == 1 and rows("coach_audio") == 1


def test_the_coach_only_reads_known_lines(client, player, sarvam):
    assert player.get("/api/v1/coach/say-anything").status_code == 404
    sarvam.broken = {"speak"}
    assert player.get("/api/v1/coach/halfway").status_code == 502
    assert rows("coach_audio") == 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_exercise_has_instructions_in_every_language(language):
    assert len(coach.instructions(language)) == len(coach.ALL_EXERCISES)
    for universe in ("naruto", "avengers", "harry_potter"):
        for line in (*coach.MENTOR_LINES, coach.key(WARM_UP[0].name)):
            assert coach.words(line, universe, language)
