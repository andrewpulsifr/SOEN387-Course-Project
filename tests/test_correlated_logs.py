"""Correlation survives database reclaims and crosses a real HTTP provider hop."""

from contextlib import contextmanager
import io
import json
import logging
import threading

import pytest
from werkzeug.serving import make_server

from clearfolio.app import create_app
from price_provider.app import create_app as provider_app
from test_analysis_worker import CONTROL, due, job_row, worker
from test_async_admission import admit
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client, draft  # noqa: F401


@contextmanager
def records(*names):
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    loggers = [logging.getLogger(name) for name in names]
    levels = [logger.level for logger in loggers]
    for logger in loggers:
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
    try:
        yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    finally:
        for logger, level in zip(loggers, levels):
            logger.removeHandler(handler)
            logger.setLevel(level)


@pytest.mark.parametrize("outcome", ["ready", "failed", "dead"])
def test_reclaimed_attempts_and_provider_http_share_saved_request_id(client, portfolio_db, outcome):
    accepted = admit(client, draft(client).json["proposalId"]).json
    app = provider_app(CONTROL)
    with make_server("127.0.0.1", 0, app, threaded=True) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            control = app.test_client()
            if outcome != "ready":
                control.post("/_control", json={"mode": "503" if outcome == "dead" else "malformed",
                                              "times": 3 if outcome == "dead" else 1},
                             headers={"X-Control-Key": "test-control"})
            if outcome == "dead":
                control.post("/_control", json={"mode": "503", "operation": "void", "times": 3},
                             headers={"X-Control-Key": "test-control"})
            url = f"http://127.0.0.1:{server.server_port}"
            with records("clearfolio.worker", "price_provider.request") as read:
                for _ in range(8):
                    # A new worker restores correlation from PostgreSQL on each attempt.
                    worker(portfolio_db, url).run_once()
                    if job_row(portfolio_db)[3] != "pending":
                        break
                    due(portfolio_db)
                events = read()
        finally:
            server.shutdown()
            thread.join(timeout=5)
    assert events
    assert all(event["requestId"] == "admission-original" for event in events)
    worker_events = [event for event in events if event["event"] != "http.request"]
    for event in worker_events:
        assert event["scenarioId"] == accepted["scenarioId"]
        assert event["jobId"] > 0 and event["attempt"] > 0
    calls = [event for event in events if event["event"] == "provider.call"]
    assert calls and all(event["durationMs"] >= 0 for event in calls)
    assert calls[0]["operation"] == "snapshots"
    assert calls[0]["status"] == (503 if outcome == "dead" else 200)
    names = [event["event"] for event in events]
    assert "job.claimed" in names
    assert ("job.ready" if outcome == "ready" else "job.failed") in names
    if outcome == "dead":
        assert "job.dead_letter" in names
        assert job_row(portfolio_db)[:2] == (3, 3)
    assert "test-plan" not in json.dumps(events)
    assert "g1-member" not in json.dumps(events)


def test_hostile_paths_bodies_headers_and_exception_values_are_not_logged():
    secret = "private-member-credential"
    app = create_app({"TESTING": True})

    @app.get("/test/exception")
    def exception():
        raise RuntimeError(secret)

    provider = provider_app(CONTROL)

    @provider.get("/test/exception")
    def provider_exception():
        raise RuntimeError(secret)

    with records("clearfolio.request", "clearfolio.app", "price_provider.request", "price_provider.app") as read:
        for application in (app, provider):
            client = application.test_client()
            for path in ("/unknown/" + secret, "/test/exception", "/snapshots"):
                response = client.post(path, data=secret, headers={
                    "Authorization": "Bearer " + secret, "X-Api-Key": secret,
                    "X-Subject": secret, "X-Personal-Information": secret,
                }) if path == "/snapshots" else client.get(path + "?token=" + secret)
                assert response.status_code >= 400
                assert secret not in response.get_data(as_text=True)
        events = read()
    assert secret not in json.dumps(events)
    assert all("Traceback" not in json.dumps(event) for event in events)
