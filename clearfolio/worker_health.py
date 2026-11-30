"""Compose probe: a progressing poll loop and the worker's core database."""

import os
from pathlib import Path
import time

from clearfolio.services.health import is_ready

HEARTBEAT_MAX_AGE = 15


def heartbeat_path():
    return Path(os.environ.get("CLEARFOLIO_WORKER_HEARTBEAT", "/tmp/clearfolio-worker-heartbeat"))


def healthy(conninfo, heartbeat):
    try:
        age = time.time() - heartbeat.stat().st_mtime
    except OSError:
        return False
    return 0 <= age < HEARTBEAT_MAX_AGE and is_ready(conninfo)


if __name__ == "__main__":
    raise SystemExit(0 if healthy(os.environ.get("CLEARFOLIO_DATABASE_URL"), heartbeat_path()) else 1)
