"""The free server falls asleep without visits, so on Render the app visits itself."""

import asyncio

from fastapi.testclient import TestClient

from levelup import main
from levelup.settings import Settings


def run_with(monkeypatch, **settings) -> list[str]:
    visits = []
    monkeypatch.setattr(main, "AWAKE_SECONDS", 0)
    monkeypatch.setattr(main, "visit", visits.append)
    monkeypatch.setattr(main, "get_settings", lambda: Settings(**settings))
    with TestClient(main.app) as client:
        client.portal.call(asyncio.sleep, 0.05)
    return visits


def test_it_visits_its_own_public_address(monkeypatch, client):
    visits = run_with(monkeypatch, render_external_url="https://levelup.example")
    assert set(visits) == {"https://levelup.example/api/v1/health"}


def test_it_stays_quiet_anywhere_else_or_when_turned_off(monkeypatch, client):
    assert run_with(monkeypatch, render_external_url="") == []
    off = {"render_external_url": "https://levelup.example", "keep_awake": False}
    assert run_with(monkeypatch, **off) == []


def test_a_failed_visit_does_not_stop_the_next(monkeypatch, client):
    visits = []

    def visit(address):
        visits.append(address)
        raise OSError("offline")

    monkeypatch.setattr(main, "AWAKE_SECONDS", 0)
    monkeypatch.setattr(main, "visit", visit)
    monkeypatch.setattr(
        main, "get_settings", lambda: Settings(render_external_url="https://levelup.example")
    )
    with TestClient(main.app) as other:
        other.portal.call(asyncio.sleep, 0.05)
    assert len(visits) > 1
