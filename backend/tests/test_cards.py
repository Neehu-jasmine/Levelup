"""The roast card: short, about the excuse alone, and never made from anything private."""

import pytest

from tests.conftest import CALM
from tests.test_dreams import pin
from tests.test_promise import promise

CARD, GUEST_CARD = "/api/v1/card", "/api/v1/try/card"
EXCUSE = {**CALM, "excuse": 0.95, "no_time": 0.9, "personal": 0.05}


def make(player, sarvam, text="I have no time today", **scores):
    sarvam.message_scores = {**EXCUSE, **scores}
    return player.post(CARD, json={"text": text})


def test_a_card_holds_a_line_written_from_the_excuse_alone(asha, sarvam):
    pin(asha, sarvam)
    promise(asha, sarvam)
    sarvam.lines = ["Even your chai found time to go cold."]
    assert make(asha, sarvam).json() == {"line": "Even your chai found time to go cold."}
    for secret in ("Asha", "Kedarkantha", "father", "promise", "5K"):
        assert secret not in sarvam.prompts[-1]


@pytest.mark.parametrize("why", ["unwell", "emergency", "crisis", "personal"])
def test_nothing_private_becomes_a_card(asha, sarvam, why):
    before = len(sarvam.prompts)
    assert make(asha, sarvam, **{why: 0.9}).status_code == 422
    assert len(sarvam.prompts) == before


def test_only_an_excuse_becomes_a_card(asha, sarvam):
    assert make(asha, sarvam, "What is my score?", excuse=0.1).status_code == 422


def test_a_line_too_long_for_the_picture_is_not_used(asha, sarvam):
    sarvam.lines = ["word " * 60]
    assert make(asha, sarvam).status_code == 502


def test_a_visitor_can_make_one_too(client, sarvam):
    sarvam.message_scores = EXCUSE
    turn = {"text": "No time", "universe": "avengers", "language": "english"}
    assert client.post(GUEST_CARD, json=turn).status_code == 200
