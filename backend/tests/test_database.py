import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from levelup.db import get_pool
from tests.conftest import ASHA


def use_together(count):
    """Makes the pool hold this many connections, as busy moments do."""
    everybody = Barrier(count)

    def use(_):
        with get_pool().connection():
            everybody.wait(timeout=10)

    with ThreadPoolExecutor(count) as people:
        list(people.map(use, range(count)))


@pytest.mark.parametrize("connections", [1, 5])
def test_the_app_survives_the_database_dropping_its_connections(client, connections):
    client.post("/api/v1/players", json=ASHA)
    use_together(connections)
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
