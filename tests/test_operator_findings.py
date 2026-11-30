"""An operator records evidence; terminal state and retry accounting stay fixed."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
import subprocess
import sys
import threading
import time

import psycopg
import pytest
from flask import Flask, Response, redirect
from werkzeug.serving import make_server

from clearfolio.db.operator_findings import OperatorFindingsRepository
from clearfolio.integrations.inspection import ProviderInspection
from clearfolio.integrations.inspection import validate_evidence
from clearfolio.services.operator_findings import OperatorFindings
from test_analysis_worker import CONTROL, job_row, worker
from test_async_admission import admit
from test_compensation import arm, drain
from test_price_provider import http, live_provider
from test_proposals import client, draft, headers  # noqa: F401
from test_portfolio import portfolio_db  # noqa: F401


def unresolved(client, db, url, *, captured=False):
    accepted = admit(client, draft(client).json["proposalId"]).json
    arm(url, "timeout" if captured else "503", operation="capture", times=3,
        delay=0.25 if captured else None)
    arm(url, "503", operation="void", times=3)
    drain(worker(db, url), db)
    assert job_row(db)[6]["code"] == "CAPTURE_UNRESOLVED"
    return accepted


def service(db, url, credential="test-inspection"):
    return OperatorFindings(OperatorFindingsRepository(db), ProviderInspection(url, credential))


@pytest.mark.parametrize("state,disposition", [
    ("CAPTURED", "CONFIRMED_CAPTURED"), ("VOIDED", "CONFIRMED_UNCHARGED"),
    ("EXPIRED", "CONFIRMED_UNCHARGED"), ("HELD", "UNKNOWN"),
])
def test_findings_are_durable_and_preserve_failure_and_counts(client, portfolio_db, state, disposition):
    with live_provider({**CONTROL, "HOLD_SECONDS": 1 if state == "EXPIRED" else 30}) as url:
        accepted = unresolved(client, portfolio_db, url, captured=state == "CAPTURED")
        scenario = accepted["scenarioId"]
        if state == "VOIDED":
            assert http(url, "/voids", {"snapshotKey": f"scenario-{scenario}"}, {
                "X-Api-Key": "test-plan", "Idempotency-Key": f"void-{scenario}"})[0] == 200
        if state == "EXPIRED":
            time.sleep(1.1)
        before = job_row(portfolio_db)
        public = client.get(accepted["statusUrl"], headers=headers()).json
        finding = service(portfolio_db, url).record(scenario, "demo-operator",
                                                    follow_up="Contact provider support")
        assert finding["disposition"] == disposition
        assert finding["scenarioId"] == scenario and finding["requestId"] == "admission-original"
        assert finding["operator"] == "demo-operator" and finding["recordedAt"]
        assert finding["evidence"]["status"] == state
        assert finding["followUpRequired"] == (disposition == "UNKNOWN")
        after = job_row(portfolio_db)
        assert after[:6] == before[:6]
        assert {k: v for k, v in after[6].items() if k not in {"operatorFinding", "operatorFindings"}} == {
            k: v for k, v in before[6].items() if k != "operatorFinding"}
        # A fresh connection reads the committed record, not service memory.
        with psycopg.connect(portfolio_db) as conn:
            letter = conn.execute("SELECT dead_letter FROM outbox WHERE scenario_id = %s",
                                  (scenario,)).fetchone()[0]
        assert letter["operatorFinding"] == finding and letter["operatorFindings"] == [finding]
        assert not worker(portfolio_db, url).run_once()
        assert client.get(accepted["statusUrl"], headers=headers()).json == public


def test_restart_missing_evidence_is_unknown_and_keeps_prior_finding(client, portfolio_db):
    with live_provider(CONTROL) as url:
        accepted = unresolved(client, portfolio_db, url, captured=True)
        scenario = accepted["scenarioId"]
        captured = service(portfolio_db, url).record(scenario, "first-operator")
    with live_provider(CONTROL) as url:
        runner = service(portfolio_db, url)
        with pytest.raises(ValueError, match="follow-up"):
            runner.record(scenario, "second-operator")
        missing = runner.record(scenario, "second-operator", follow_up="Escalate lost provider evidence")
        assert missing["disposition"] == "UNKNOWN" and missing["followUpRequired"]
        assert missing["evidence"]["status"] == "MISSING"
        assert missing["evidence"]["providerInstance"] != captured["evidence"]["providerInstance"]
        assert job_row(portfolio_db)[6]["operatorFindings"] == [captured, missing]


def test_concurrent_findings_append_without_lost_updates(client, portfolio_db):
    with live_provider(CONTROL) as url:
        accepted = unresolved(client, portfolio_db, url, captured=True)
        runner = service(portfolio_db, url)
        with ThreadPoolExecutor(max_workers=2) as pool:
            findings = list(pool.map(lambda name: runner.record(accepted["scenarioId"], name), ["one", "two"]))
        saved = job_row(portfolio_db)[6]["operatorFindings"]
        assert len(saved) == 2 and all(f in saved for f in findings)


def test_wrong_credentials_and_wrong_target_never_record(client, portfolio_db):
    with live_provider(CONTROL) as url:
        accepted = unresolved(client, portfolio_db, url)
        before = job_row(portfolio_db)
        with pytest.raises(ValueError, match="inspection"):
            service(portfolio_db, url, "test-plan").record(accepted["scenarioId"], "operator")
        with pytest.raises(ValueError, match="CAPTURE_UNRESOLVED"):
            service(portfolio_db, url).record(99999, "operator", follow_up="Investigate")
        assert job_row(portfolio_db) == before


def test_cli_inspect_is_read_only_and_record_commits_without_printing_credentials(client, portfolio_db):
    with live_provider(CONTROL) as url:
        accepted = unresolved(client, portfolio_db, url, captured=True)
        env = {**os.environ, "CLEARFOLIO_DATABASE_URL": portfolio_db,
               "CLEARFOLIO_PROVIDER_URL": url, "PRICE_PROVIDER_INSPECTION_KEY": "test-inspection"}
        command = [sys.executable, "-m", "clearfolio.operator"]
        before = job_row(portfolio_db)
        inspected = subprocess.run([*command, "inspect", str(accepted["scenarioId"])],
                                   env=env, capture_output=True, text=True, timeout=10)
        assert inspected.returncode == 0, inspected.stderr
        assert json.loads(inspected.stdout)["chargeCount"] == 1
        assert job_row(portfolio_db) == before
        recorded = subprocess.run([*command, "record", str(accepted["scenarioId"]),
                                   "--operator", "compose-operator"], env=env,
                                  capture_output=True, text=True, timeout=10)
        assert recorded.returncode == 0, recorded.stderr
        assert json.loads(recorded.stdout) == job_row(portfolio_db)[6]["operatorFinding"]
        assert "test-inspection" not in inspected.stdout + inspected.stderr + recorded.stdout + recorded.stderr


@pytest.mark.parametrize("change", [
    {"snapshotKey": "scenario-2"}, {"captureKey": "capture-2"},
    {"chargeCount": True}, {"chargeCount": 0}, {"captureOutcome": None},
    {"providerInstance": "unknown"}, {"extra": "untrusted"},
])
def test_inconsistent_or_unexpected_evidence_cannot_be_confirmed(change):
    body = {"snapshotKey": "scenario-1", "captureKey": "capture-1", "status": "CAPTURED",
            "chargeCount": 1, "providerInstance": "a" * 32,
            "captureOutcome": {"snapshotKey": "scenario-1", "status": "CAPTURED"}}
    with pytest.raises(ValueError, match="evidence"):
        validate_evidence({**body, **change}, 1, 200)


def test_pending_or_wrong_code_target_cannot_be_updated(client, portfolio_db):
    with live_provider(CONTROL) as url:
        accepted = admit(client, draft(client).json["proposalId"]).json
        runner = service(portfolio_db, url)
        before = job_row(portfolio_db)
        with pytest.raises(ValueError, match="CAPTURE_UNRESOLVED"):
            runner.record(accepted["scenarioId"], "operator", follow_up="Investigate")
        assert job_row(portfolio_db) == before
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("UPDATE scenarios SET status = 'FAILED'")
            conn.execute("UPDATE outbox SET status = 'dead', dead_letter = '{\"code\":\"VOID_UNRESOLVED\"}'")
        before = job_row(portfolio_db)
        with pytest.raises(ValueError, match="CAPTURE_UNRESOLVED"):
            runner.record(accepted["scenarioId"], "operator", follow_up="Investigate")
        assert job_row(portfolio_db) == before


@contextmanager
def inspection_server(payload, status):
    app = Flask(__name__)
    leaked = []
    app.add_url_rule("/holds/scenario-1", "hold", lambda: Response(payload, status=status))
    app.add_url_rule("/redirect", "leak", lambda: leaked.append(True) or "leaked")
    if status == 302:
        app.view_functions["hold"] = lambda: redirect("/redirect")
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", leaked
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


@pytest.mark.parametrize("payload,status", [
    ('{"error":"UNAUTHORIZED"}', 401), ('{"error":"UNAVAILABLE"}', 503),
    ('{"error":"NOT_FOUND"}', 404), ('[]', 200), ('{bad', 200), (" " * 4097, 200),
    ("", 302),
])
def test_lookup_rejects_errors_bad_evidence_and_redirects(payload, status):
    with inspection_server(payload, status) as (url, leaked):
        with pytest.raises(ValueError):
            ProviderInspection(url, "private-inspection-credential").inspect(1)
        assert leaked == []


@pytest.mark.parametrize("credential", ["private\nkey", "private\rkey", "private\x00key", "private€key"])
def test_invalid_environment_credential_fails_without_echoing_it(credential):
    with pytest.raises(ValueError) as failure:
        ProviderInspection("http://price-provider:8001", credential)
    assert "private" not in str(failure.value)
