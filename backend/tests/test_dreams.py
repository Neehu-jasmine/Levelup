"""The Dream Wall: private pictures, checked words, and the gear beside the avatar."""

from datetime import timedelta

import pytest

from levelup import dreams
from levelup.languages import LANGUAGES
from tests.conftest import ASHA, CALM, MONDAY
from tests.test_journey import board, train
from tests.test_promise import promise
from tests.test_rpg import excuse, say

DREAMS = "/api/v1/dreams"
JPEG = b"\xff\xd8\xff\xe0 a picture"


def pin(player, sarvam, scores=None, picture=JPEG, **changes):
    sarvam.message_scores = {**CALM, **(scores or {})}
    fields = {"words": "Climb Kedarkantha", "why": "My father did it at my age"} | changes
    return player.post(DREAMS, data=fields, files={"picture": ("p.jpg", picture, "image/jpeg")})


def test_a_dream_is_pinned_and_its_picture_opens(asha, sarvam, clock):
    body = pin(asha, sarvam).json()
    clock(MONDAY + timedelta(days=9))
    dream = board(asha)["dreams"][0]
    assert dream == body["dreams"][0] | {"days": 9}
    assert dream["words"] == "Climb Kedarkantha"
    picture = asha.get(f"{DREAMS}/{dream['id']}/picture")
    assert picture.content == JPEG and picture.headers["content-type"] == "image/jpeg"
    assert picture.headers["cache-control"] == "private, no-store"


def test_nobody_else_can_open_or_remove_it(asha, sarvam):
    dream = pin(asha, sarvam).json()["dreams"][0]["id"]
    mine = dict(asha.cookies)
    asha.cookies.clear()
    assert asha.get(f"{DREAMS}/{dream}/picture").status_code == 401
    asha.post("/api/v1/players", json=ASHA)
    assert asha.get(f"{DREAMS}/{dream}/picture").status_code == 404
    assert asha.delete(f"{DREAMS}/{dream}").status_code == 200
    asha.cookies.clear()
    asha.cookies.update(mine)
    assert asha.get(f"{DREAMS}/{dream}/picture").status_code == 200


def test_it_can_be_taken_down_or_forgotten_with_everything_else(asha, sarvam):
    first = pin(asha, sarvam).json()["dreams"][0]["id"]
    pin(asha, sarvam, words="Finish a 5K")
    left = asha.delete(f"{DREAMS}/{first}").json()["dreams"]
    assert [dream["words"] for dream in left] == ["Finish a 5K"]
    asha.delete("/api/v1/memory")
    assert board(asha)["dreams"] == []


def test_the_wall_holds_three(asha, sarvam):
    for _ in range(dreams.MOST_DREAMS):
        assert pin(asha, sarvam).status_code == 201
    assert pin(asha, sarvam).status_code == 409


def test_the_database_cannot_be_filled_with_pictures(asha, sarvam, monkeypatch):
    monkeypatch.setattr(dreams, "MOST_STORED_BYTES", len(JPEG))
    assert pin(asha, sarvam).status_code == 201
    assert pin(asha, sarvam).status_code == 409


def test_only_small_jpegs_are_taken(asha, sarvam):
    assert pin(asha, sarvam, picture=b"<script>").status_code == 415
    assert pin(asha, sarvam, picture=JPEG + b"x" * dreams.MAX_PICTURE_BYTES).status_code == 413
    assert pin(asha, sarvam, words="  ").status_code == 422


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("about_body", dreams.ABOUT_BODY),
        ("personal", dreams.PERSONAL),
        ("reckless", dreams.UNSAFE),
        ("crisis", LANGUAGES["english"].replies.crisis),
        ("emergency", LANGUAGES["english"].replies.emergency),
    ],
)
def test_words_about_looks_pain_or_danger_are_not_saved(asha, sarvam, name, message):
    response = pin(asha, sarvam, {name: 0.9})
    assert response.status_code == 422 and response.json()["detail"] == message
    assert board(asha)["dreams"] == []


def test_the_word_list_alone_stops_a_painful_reason(asha, sarvam):
    assert pin(asha, sarvam, why="My knee hurts every day").status_code == 422


def test_unchecked_words_are_not_saved(asha, sarvam):
    sarvam.broken = {"judge"}
    assert pin(asha, sarvam).status_code == 502


def test_an_excuse_brings_the_dream_back(asha, sarvam, clock):
    pin(asha, sarvam)
    clock(MONDAY + timedelta(days=9))
    excuse(asha, sarvam)
    prompt = sarvam.prompts[-1]
    assert "«Climb Kedarkantha». It has been waiting for 9 days." in prompt
    assert "father" not in prompt
    excuse(asha, sarvam)
    assert "Kedarkantha" not in sarvam.prompts[-1]


def test_the_app_shows_the_dream_beside_the_roast_only_when_it_was_thrown(asha, sarvam):
    pin(asha, sarvam)
    dream = board(asha)["dreams"][0]["id"]
    assert [excuse(asha, sarvam)["dream"] for _ in range(2)] == [dream, None]


def test_a_promise_and_a_dream_take_turns(asha, sarvam):
    pin(asha, sarvam)
    promise(asha, sarvam)
    seen = []
    for _ in range(4):
        excuse(asha, sarvam)
        seen.append("dream" if "Dream Wall" in sarvam.prompts[-1] else "promise")
    assert seen == ["promise", "dream", "promise", "dream"]


def test_a_dream_never_reaches_someone_in_pain(asha, sarvam):
    pin(asha, sarvam)
    say(asha, sarvam, "my back is killing me", unwell=0.95)
    assert "Kedarkantha" not in sarvam.prompts[-1]


def test_finishing_a_mission_is_a_step_towards_it(asha, sarvam, clock):
    pin(asha, sarvam)
    train(asha, clock)
    asha.post("/api/v1/companion/victory")
    assert "«Climb Kedarkantha»" in sarvam.prompts[-1]


def test_the_first_mission_earns_the_first_gear(asha, clock):
    assert not any(item["earned"] for item in board(asha)["progress"]["gear"])
    gear = train(asha, clock)["progress"]["gear"]
    assert [item["key"] for item in gear if item["earned"]] == ["shaker"]
