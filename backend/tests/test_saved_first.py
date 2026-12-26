"""The browser's next request can follow at once, so everything is saved before an answer leaves."""

from fastapi.testclient import TestClient

from levelup import main
from levelup.db import get_pool
from tests.conftest import ASHA


def test_a_new_player_exists_before_the_answer_leaves(client):
    found = []

    async def watched(scope, receive, send):
        async def leaving(message):
            if message["type"] == "http.response.start":
                with get_pool().connection() as connection:
                    found.append(connection.execute("select nickname from players").fetchone())
            await send(message)

        await main.app(scope, receive, leaving)

    assert TestClient(watched).post("/api/v1/players", json=ASHA).status_code == 201
    assert found == [{"nickname": "Asha"}]
