import time

from levelup.db import get_pool
from tests.conftest import ASHA


def test_the_app_survives_the_database_dropping_its_connections(client):
    client.post("/api/v1/players", json=ASHA)
    with get_pool().connection() as connection:
        connection.autocommit = True
        connection.execute(
            "select pg_terminate_backend(pid) from pg_stat_activity"
            " where datname = current_database() and pid <> pg_backend_pid()"
        )
        # Closing the last one from the server's side ends this connection too.
        connection.execute("set idle_session_timeout = 1")
    time.sleep(0.05)
    assert client.get("/api/v1/dashboard").status_code == 200
