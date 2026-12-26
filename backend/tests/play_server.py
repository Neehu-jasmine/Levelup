"""The whole game with a stand-in for Sarvam, for the browser tests in frontend/tests.

Run from backend/: python -m tests.play_server
"""

import os

import psycopg
import uvicorn
from fastapi import WebSocket
from starlette.routing import WebSocketRoute

from levelup import calls, main
from levelup.companion import Companion
from levelup.settings import get_settings
from tests.conftest import CALM, FakeSarvam

PORT = 8765


class Sarvam(FakeSarvam):
    """Unlike in the server's own tests, what it understands follows what the player says."""

    def judge(self, text, questions):
        self.message_scores = CALM if "promise" in text else {**CALM, "excuse": 0.95, "later": 0.9}
        return super().judge(text, questions)


def fresh_database() -> str:
    home = os.environ.get("TEST_DATABASE_URL", get_settings().database_url)
    with psycopg.connect(home, autocommit=True) as admin:
        admin.execute("drop database if exists levelup_browser with (force)")
        admin.execute("create database levelup_browser")
    return psycopg.conninfo.make_conninfo(home, dbname="levelup_browser")


async def dead_line(socket: WebSocket) -> None:
    """A phone line that opens and closes before anybody speaks."""
    await socket.accept()
    await socket.close()


if __name__ == "__main__":
    get_settings().database_url = fresh_database()
    companion = Companion(Sarvam())
    main.app.dependency_overrides[main.get_companion] = lambda: companion
    calls.address = lambda settings: {
        "url": f"ws://localhost:{PORT}/dead-line",
        "reference_id": "dead",
    }
    main.app.router.routes.insert(0, WebSocketRoute("/dead-line", dead_line))
    uvicorn.run(main.app, port=PORT, log_level="warning")
