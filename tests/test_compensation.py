"""Real-provider failures must reconcile once and preserve both durable budgets."""

from concurrent.futures import ThreadPoolExecutor
import time

import psycopg
import pytest

from consumer_readers import milestone_read
from contract import validate_response
from test_analysis_worker import CONTROL, due, job_row, worker
from test_async_admission import admit
from test_price_provider import http, live_provider
from test_proposals import client, draft, headers  # noqa: F401
from test_portfolio import portfolio_db  # noqa: F401


def assert_public_failure(body, code, action):
    validate_response("get", "/groups/{g}/scenarios/{s}", 200, body)
    assert body["status"] == "FAILED"
    assert body["failure"]["code"] == code
    assert body["failure"]["recommendedAction"] == action
    assert set(body["failure"]) == {"code", "message", "recommendedAction"}
    assert milestone_read(body) == milestone_read({k: v for k, v in body.items() if k != "failure"})


def arm(url, mode, *, operation="snapshot", times=1, delay=None):
    body = {"mode": mode, "times": times, "operation": operation}
    if delay is not None:
        body["delay"] = delay
    assert http(url, "/_control", body, {"X-Control-Key": "test-control"})[0] == 200


def drain(runner, db):
    for _ in range(8):
        due(db)
        if not runner.run_once():
            return
    pytest.fail("worker did not finish within the bounded budgets")


@pytest.mark.parametrize("mode,operation,times,status,reason,attempts", [
    ("503", "snapshot", 1, "READY", None, 2),
    ("timeout", "snapshot", 1, "READY", None, 2),
    ("malformed", "snapshot", 1, "FAILED", "INVALID_PROVIDER_DATA", 1),
    ("misaligned", "snapshot", 1, "FAILED", "MISALIGNED_DATES", 1),
    ("503", "capture", 3, "FAILED", "PROVIDER_UNAVAILABLE", 3),
    ("timeout", "capture", 3, "READY", None, 3),
])
def test_real_provider_reconciliation_and_no_asset_effects(
        client, portfolio_db, mode, operation, times, status, reason, attempts):
    accepted = admit(client, draft(client).json["proposalId"]).json
    with live_provider({**CONTROL, "PLAN_UNITS": 10}) as url:
        arm(url, mode, operation=operation, times=times, delay=0.25 if mode == "timeout" else None)
        runner = worker(portfolio_db, url)
        drain(runner, portfolio_db)
        body = client.get(accepted["statusUrl"], headers=headers()).json
        assert body["status"] == status
        row = job_row(portfolio_db)
        assert row[0] == attempts and row[3] == "done"
        if reason:
            assert row[5] == reason and row[1] == 1
            assert body["current"] is None and "history" not in body
            assert_public_failure(body, "PROVIDER_UNAVAILABLE" if operation == "capture"
                                  else "PRICE_DATA_INVALID",
                                  "REQUEST_NEW_SCENARIO" if operation == "capture" else "NONE")
        hold = http(url, f"/holds/scenario-{accepted['scenarioId']}",
                    headers={"X-Inspection-Key": "test-inspection"})[1]
        assert hold["status"] == ("CAPTURED" if status == "READY" else "VOIDED")
        with psycopg.connect(portfolio_db) as conn:
            assert conn.execute("SELECT cash_cents, version FROM portfolios WHERE group_id = 1").fetchone() == (10000, 0)
            assert conn.execute("SELECT security_id, quantity FROM holdings WHERE group_id = 1").fetchall() == [("A", 1)]
            assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (0,)


@pytest.mark.parametrize("capture", [False, True])
def test_dead_letter_retains_reason_and_counts_and_emits_error(client, portfolio_db, caplog, capture):
    accepted = admit(client, draft(client).json["proposalId"]).json
    with live_provider(CONTROL) as url:
        arm(url, "503" if capture else "malformed", operation="capture" if capture else "snapshot",
            times=3 if capture else 1)
        arm(url, "503", operation="void", times=3)
        drain(worker(portfolio_db, url), portfolio_db)
        row = job_row(portfolio_db)
        code = "CAPTURE_UNRESOLVED" if capture else "VOID_UNRESOLVED"
        assert row[:4] == (3 if capture else 1, 3, "compensating", "dead")
        assert row[6]["code"] == code and row[6]["originalReason"] == row[5]
        assert row[6]["processingAttempts"] == row[0] and row[6]["voidAttempts"] == 3
        assert row[6]["requestId"] == "admission-original"
        assert code in caplog.text
        body = client.get(accepted["statusUrl"], headers=headers()).json
        assert_public_failure(body, "ANALYSIS_REQUIRES_SUPPORT" if capture else "PRICE_DATA_INVALID", "NONE")
        assert body["failure"]["message"] == ("Analysis needs support review." if capture
                                              else "Prices could not be validated.")


def test_unconfirmed_first_void_reclaim_never_fetches_or_captures(client, portfolio_db):
    admit(client, draft(client).json["proposalId"])
    with live_provider(CONTROL) as url:
        arm(url, "malformed")
        arm(url, "503", operation="void")
        runner = worker(portfolio_db, url)
        runner.run_once()
        assert job_row(portfolio_db)[:3] == (1, 0, "compensating")
        runner.run_once()
        assert job_row(portfolio_db)[:3] == (1, 1, "compensating")
        # New service instance, no in-memory phase state.
        reclaimed = worker(portfolio_db, url)
        reclaimed.provider.snapshot = lambda _: pytest.fail("compensation cannot snapshot")
        reclaimed.provider.capture = lambda _: pytest.fail("compensation cannot capture")
        due(portfolio_db)
        reclaimed.run_once()
        assert job_row(portfolio_db)[:4] == (1, 2, "compensating", "done")


def test_commit_before_intent_recheck_prevents_capture(client, portfolio_db):
    proposal = draft(client).json["proposalId"]
    accepted = admit(client, proposal).json
    with live_provider(CONTROL) as url:
        runner = worker(portfolio_db, url)
        snapshot = runner.provider.snapshot
        def commit_after_fetch(scenario):
            result = snapshot(scenario)
            with psycopg.connect(portfolio_db) as conn:
                conn.execute("UPDATE proposals SET state = 'COMMITTED' WHERE id = %s", (proposal,))
            return result
        runner.provider.snapshot = commit_after_fetch
        runner.provider.capture = lambda _: pytest.fail("proposal committed before intent")
        drain(runner, portfolio_db)
        assert job_row(portfolio_db)[5] == "PROPOSAL_ALREADY_COMMITTED"
        assert_public_failure(client.get(accepted["statusUrl"], headers=headers()).json,
                              "PROPOSAL_ALREADY_COMMITTED", "NONE")
        with psycopg.connect(portfolio_db) as conn:
            assert conn.execute("SELECT status, capture_intent FROM scenarios").fetchone() == ("FAILED", None)


def test_provider_delay_leaves_reads_admission_and_independent_work_available(client, portfolio_db):
    first = admit(client, draft(client).json["proposalId"]).json
    with live_provider({**CONTROL, "PLAN_UNITS": 10}) as url:
        arm(url, "delay", delay=1)
        runner = worker(portfolio_db, url)
        runner.provider.timeout = 2
        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(runner.run_once)
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                if client.get(first["statusUrl"], headers=headers()).json["status"] == "RUNNING":
                    break
                time.sleep(0.01)
            assert client.get("/groups/1/portfolio", headers=headers()).status_code == 200
            assert admit(client, draft(client).json["proposalId"], key="independent").status_code == 202
            assert worker(portfolio_db, url).run_once()
            assert not pending.done()
            assert pending.result()


def test_decline_is_terminal_and_absent_void_retains_original_reason(client, portfolio_db):
    first = admit(client, draft(client).json["proposalId"]).json
    with live_provider({**CONTROL, "PLAN_UNITS": 1}) as url:
        runner = worker(portfolio_db, url)
        drain(runner, portfolio_db)
        other = admit(client, draft(client).json["proposalId"], key="declined").json
        drain(runner, portfolio_db)
        body = client.get(other["statusUrl"], headers=headers()).json
        assert_public_failure(body, "PRICES_TEMPORARILY_UNAVAILABLE", "REQUEST_LATER")
        assert client.get(first["statusUrl"], headers=headers()).json["status"] == "READY"
        with psycopg.connect(portfolio_db) as conn:
            assert conn.execute("SELECT attempts, void_attempts, original_reason FROM outbox "
                                "WHERE scenario_id = %s", (other["scenarioId"],)).fetchone() == (1, 1, "PROVIDER_DECLINED")


def test_expired_uncaptured_intent_fails_with_hold_expired(client, portfolio_db):
    accepted = admit(client, draft(client).json["proposalId"]).json
    with live_provider({**CONTROL, "HOLD_SECONDS": 1}) as url:
        runner = worker(portfolio_db, url)
        capture = runner.provider.capture
        def expire(scenario):
            time.sleep(1.1)
            return capture(scenario)
        runner.provider.capture = expire
        drain(runner, portfolio_db)
        assert job_row(portfolio_db)[5] == "HOLD_EXPIRED"
        assert_public_failure(client.get(accepted["statusUrl"], headers=headers()).json,
                              "PROVIDER_UNAVAILABLE", "REQUEST_NEW_SCENARIO")
