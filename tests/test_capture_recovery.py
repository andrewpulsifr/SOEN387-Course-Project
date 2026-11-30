"""Intent commits before capture, survives rollback and fences stale writes."""

import psycopg
import pytest
from contextlib import contextmanager
import threading
import time

from clearfolio.db.analysis import AnalysisRepository
from clearfolio.integrations.prices import PriceProvider
from clearfolio.services.analysis import AnalysisWorker
from clearfolio.worker import run
from test_analysis_worker import job_row, worker
from test_async_admission import admit
from test_price_provider import http, live_provider
from test_proposals import client, draft, headers  # noqa: F401
from test_portfolio import portfolio_db  # noqa: F401


def test_capture_observes_committed_intent_then_recovers_same_result(client, portfolio_db):
    proposal = draft(client).json["proposalId"]
    accepted = admit(client, proposal).json
    with live_provider() as url:
        provider = PriceProvider(url, "test-plan")
        original_capture = provider.capture
        observed = []
        def capture_then_crash(scenario):
            with psycopg.connect(portfolio_db) as other:
                row = other.execute("SELECT status, capture_intent, results FROM scenarios WHERE id = %s",
                                    (scenario,)).fetchone()
                assert row[0] == "RUNNING" and row[2] is None
                observed.append(row[1])
                other.execute("UPDATE proposals SET state = 'COMMITTED' WHERE id = %s", (proposal,))
            assert original_capture(scenario) == "CAPTURED"
            raise RuntimeError("worker lost before READY commit")
        provider.capture = capture_then_crash
        with pytest.raises(RuntimeError):
            AnalysisWorker(AnalysisRepository(portfolio_db), provider).run_once()
        assert job_row(portfolio_db)[0] == 0  # rolled-back processing budget
        assert client.get(accepted["statusUrl"], headers=headers()).json["status"] == "RUNNING"
        runner = worker(portfolio_db, url)
        runner.provider.snapshot = lambda _: pytest.fail("saved intent must bypass snapshot")
        assert runner.run_once()
        result = client.get(accepted["statusUrl"], headers=headers()).json
        assert result == {"scenarioId": accepted["scenarioId"], **observed[0]["result"]}
        assert job_row(portfolio_db)[3] == "done"
        hold = http(url, f"/holds/scenario-{accepted['scenarioId']}",
                    headers={"X-Inspection-Key": "test-inspection"})[1]
        assert hold["captureOutcome"]["status"] == "CAPTURED"
        assert hold["captureKey"] == f"capture-{accepted['scenarioId']}"
        assert hold["chargeCount"] == 1
        assert not runner.run_once()


def test_failed_intent_write_prevents_capture(client, portfolio_db, monkeypatch):
    admit(client, draft(client).json["proposalId"])
    with live_provider() as url:
        runner = worker(portfolio_db, url)
        def fail(*args):
            raise psycopg.OperationalError("intent connection failed")
        monkeypatch.setattr(runner.repository, "save_intent", fail)
        runner.provider.capture = lambda _: pytest.fail("intent did not commit")
        with pytest.raises(psycopg.OperationalError):
            runner.run_once()
        assert job_row(portfolio_db)[0] == 0


def test_conditional_intent_is_immutable_and_terminal_write_is_harmless(client, portfolio_db):
    accepted = admit(client, draft(client).json["proposalId"]).json
    scenario = accepted["scenarioId"]
    repo = AnalysisRepository(portfolio_db)
    repo.mark_running(scenario)
    first = repo.save_intent(scenario, 1, {"saved": "first"})
    assert repo.save_intent(scenario, 1, {"saved": "second"}) == first
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE scenarios SET status = 'FAILED' WHERE id = %s", (scenario,))
    assert repo.save_intent(scenario, 1, {}) is None
    with repo.claim() as attempt:
        assert not attempt.ready(first)
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT status, results, capture_intent FROM scenarios").fetchone() == (
            "FAILED", None, first)


def test_terminated_attempt_abandons_before_intent_and_capture(client, portfolio_db, monkeypatch):
    admit(client, draft(client).json["proposalId"])
    with live_provider() as url:
        runner = worker(portfolio_db, url)
        claim = runner.repository.claim
        pid = []
        @contextmanager
        def observed_claim():
            with claim() as attempt:
                pid.append(attempt.conn.info.backend_pid)
                yield attempt
        monkeypatch.setattr(runner.repository, "claim", observed_claim)
        snapshot = runner.provider.snapshot
        def lose_session(scenario):
            result = snapshot(scenario)
            with psycopg.connect(portfolio_db) as other:
                assert other.execute("SELECT pg_terminate_backend(%s)", (pid[0],)).fetchone() == (True,)
            return result
        runner.provider.snapshot = lose_session
        runner.provider.capture = lambda _: pytest.fail("dead attempt must abandon capture")
        with pytest.raises(psycopg.OperationalError):
            runner.run_once()
        assert job_row(portfolio_db)[0] == 0
        with psycopg.connect(portfolio_db) as conn:
            assert conn.execute("SELECT status, capture_intent FROM scenarios").fetchone() == ("RUNNING", None)


def test_idle_timeout_abandons_attempt_and_same_worker_continues(client, portfolio_db):
    accepted = admit(client, draft(client).json["proposalId"]).json
    with live_provider() as url:
        runner = AnalysisWorker(AnalysisRepository(portfolio_db, idle_timeout=0.3),
                                PriceProvider(url, "test-plan"))
        snapshot = runner.provider.snapshot
        calls = []
        def suspend_first_attempt(scenario):
            result = snapshot(scenario)
            calls.append(scenario)
            if len(calls) == 1:
                time.sleep(0.4)  # PostgreSQL terminates the idle attempt session.
            return result
        runner.provider.snapshot = suspend_first_attempt
        stopped = threading.Event()
        run_once = runner.run_once
        def stop_after_success():
            result = run_once()
            stopped.set()
            return result
        runner.run_once = stop_after_success
        run(runner, stopped, poll_interval=0.01)
        assert len(calls) == 2
        assert job_row(portfolio_db)[:4] == (1, 0, "processing", "done")
        assert client.get(accepted["statusUrl"], headers=headers()).json["status"] == "READY"
