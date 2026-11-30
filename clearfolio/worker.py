"""Separate worker process: python3 -m clearfolio.worker (ADR-0009)."""

import logging
import math
import os
import signal
import threading

import psycopg

from clearfolio.db.analysis import AnalysisRepository
from clearfolio.db.migrate import migrate
from clearfolio.integrations.prices import PriceProvider
from clearfolio.services.analysis import AnalysisWorker, RetryPolicy
from clearfolio.worker_health import heartbeat_path
from service_logging import configure_logger, emit


def setting(name, default):
    value = float(os.environ.get(name, default))
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return value


def build_worker():
    timeout = setting("CLEARFOLIO_PROVIDER_TIMEOUT", 2)
    idle = setting("CLEARFOLIO_WORKER_IDLE_TIMEOUT", 10)
    if idle < 3 * timeout + 4:
        raise ValueError("Worker idle timeout must allow three calls plus four seconds margin")
    url = os.environ["CLEARFOLIO_PROVIDER_URL"]
    key = os.environ["PRICE_PROVIDER_API_KEY"]
    if not url.startswith(("http://", "https://")) or not key:
        raise ValueError("Provider URL and API key are required")
    return AnalysisWorker(
        AnalysisRepository(os.environ["CLEARFOLIO_DATABASE_URL"], idle_timeout=idle),
        PriceProvider(url, key, timeout=timeout),
        policy=RetryPolicy(setting("CLEARFOLIO_RETRY_BASE", 0.5),
                           setting("CLEARFOLIO_RETRY_FACTOR", 2),
                           setting("CLEARFOLIO_RETRY_CAP", 4)),
    )


def run(worker, stopped, *, poll_interval=0.1, heartbeat=None):
    while not stopped.is_set():
        try:
            found = worker.run_once()
            if heartbeat is not None:
                heartbeat.write_text("")
        except (psycopg.OperationalError, psycopg.InterfaceError,
                psycopg.errors.IdleInTransactionSessionTimeout):
            # Dead attempt: no second-connection write or provider call follows.
            emit(logging.getLogger("clearfolio.worker"), "worker.database_unavailable", level=logging.WARNING)
            if heartbeat is not None:
                heartbeat.unlink(missing_ok=True)
            found = False
        if not found:
            stopped.wait(poll_interval)  # outside the claim transaction


def main():
    configure_logger("clearfolio.worker")
    heartbeat = heartbeat_path()
    heartbeat.unlink(missing_ok=True)
    worker = build_worker()
    migrate(worker.repository.conninfo)
    stopped = threading.Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: stopped.set())
    try:
        run(worker, stopped, heartbeat=heartbeat)
    finally:
        heartbeat.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
