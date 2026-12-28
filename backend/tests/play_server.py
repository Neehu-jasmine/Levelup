"""The whole game with a stand-in for Sarvam, for the browser tests in frontend/tests.

Run from backend/: python -m tests.play_server
"""

import asyncio
import json
import os

import httpx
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
        # Browsers play at the same time, so nothing may be remembered between two calls.
        if "unwell" not in questions:
            return super().judge(text, questions)
        if "promise" in text or self.wanted(text):
            return CALM
        return {**CALM, "excuse": 0.95, "later": 0.9}

    def pick_tools(self, system, user, tools, earlier=()):
        return [(name, json.dumps(arguments)) for name, arguments in self.wanted(user)]

    @staticmethod
    def wanted(text):
        picks = {
            "glasses": ("log_habit", {"habit": "water", "amount": 3}),
            "wrong": ("undo", {}),
            "Start my workout": ("start_workout", {"which": "mission"}),
        }
        return [pick for word, pick in picks.items() if word in text]


def fresh_database() -> str:
    home = os.environ.get("TEST_DATABASE_URL", get_settings().database_url)
    with psycopg.connect(home, autocommit=True) as admin:
        admin.execute("drop database if exists levelup_browser with (force)")
        admin.execute("create database levelup_browser")
    return psycopg.conninfo.make_conninfo(home, dbname="levelup_browser")


def start_mission(call_key: str) -> None:
    body = {"call_key": call_key, "which": "mission", "said": "Start my workout"}
    address = f"http://localhost:{PORT}/api/v1/call-tools/start_workout"
    httpx.post(address, json=body).raise_for_status()


async def phone_line(socket: WebSocket) -> None:
    """Sarvam's end of a mentor call. A player called Nobody loses the line before it
    connects, and one called Starter asks for the mission."""
    await socket.accept()
    start = await socket.receive_text()
    if "Nobody" in start:
        return await socket.close()
    await socket.send_json({"type": "server.action.interaction_connected", "interaction_id": "one"})
    line = {"role": "bot", "content": "You called. Shoes on."}
    await socket.send_json({"type": "server.event.transcription", **line})
    if "Starter" in start:
        # The agent asks our server to start the mission, and then hangs up.
        await asyncio.to_thread(start_mission, json.loads(start)["agent_variables"]["call_key"])
        return await socket.close()
    async for _ in socket.iter_text():
        pass


if __name__ == "__main__":
    get_settings().database_url = fresh_database()
    get_settings().calls_per_day = 1000
    get_settings().characters_per_address_per_day = 1000
    get_settings().feedback_key = "the-key-of-the-browser-tests"
    companion = Companion(Sarvam())
    main.app.dependency_overrides[main.get_companion] = lambda: companion
    calls.address = lambda settings: {
        "url": f"ws://localhost:{PORT}/phone-line",
        "reference_id": "one",
    }
    main.app.router.routes.insert(0, WebSocketRoute("/phone-line", phone_line))
    uvicorn.run(main.app, port=PORT, log_level="warning")
