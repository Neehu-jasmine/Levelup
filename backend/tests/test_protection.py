"""Limits on new characters, and the headers every answer carries."""

from datetime import timedelta

from levelup.settings import get_settings
from tests.conftest import ASHA, MONDAY


def join(client, address="1.2.3.4"):
    return client.post("/api/v1/players", json=ASHA, headers={"x-forwarded-for": address})


def test_one_address_cannot_make_characters_without_end(client, clock, monkeypatch):
    monkeypatch.setattr(get_settings(), "characters_per_address_per_day", 2)
    assert [join(client).status_code for _ in range(3)] == [201, 201, 429]
    assert join(client, "5.6.7.8").status_code == 201
    clock(MONDAY + timedelta(days=1))
    assert join(client).status_code == 201


def test_everybody_together_has_a_limit_too(client, clock, monkeypatch):
    monkeypatch.setattr(get_settings(), "characters_per_day", 2)
    assert [join(client, f"9.9.9.{n}").status_code for n in range(3)] == [201, 201, 429]


def test_every_answer_protects_the_browser(client, monkeypatch):
    for path in ("/api/v1/health", "/api/v1/dashboard"):
        headers = client.get(path).headers
        assert headers["x-content-type-options"] == "nosniff"
        assert "frame-ancestors 'self'" in headers["content-security-policy"]
        assert "strict-transport-security" not in headers
    monkeypatch.setattr(get_settings(), "secure_cookies", True)
    assert "strict-transport-security" in client.get("/api/v1/health").headers
