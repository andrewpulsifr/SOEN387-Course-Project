"""Worker health proves loop progress and database readiness, never provider access."""

import os
import threading
import time

import psycopg
import pytest

from clearfolio.worker import run
from clearfolio.worker_health import healthy


def test_health_requires_fresh_heartbeat_and_migrated_database(tmp_path, fresh_db, empty_database):
    heartbeat = tmp_path / "heartbeat"
    assert not healthy(fresh_db, heartbeat)
    heartbeat.write_text("")
    assert healthy(fresh_db, heartbeat)
    assert not healthy(empty_database, heartbeat)
    assert not healthy("postgresql://127.0.0.1:1/unreachable?connect_timeout=1", heartbeat)
    os.utime(heartbeat, (time.time() - 15.1,) * 2)
    assert not healthy(fresh_db, heartbeat)


@pytest.mark.parametrize("database_lost", [False, True])
def test_only_successful_poll_loops_refresh_heartbeat(tmp_path, database_lost):
    heartbeat = tmp_path / "heartbeat"
    heartbeat.write_text("")
    stopped = threading.Event()

    class OneLoop:
        def run_once(self):
            stopped.set()
            if database_lost:
                raise psycopg.OperationalError("database unavailable")
            return False

    run(OneLoop(), stopped, heartbeat=heartbeat)
    assert heartbeat.exists() is not database_lost
