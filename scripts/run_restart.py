"""DoD 7 restart evidence: python3 scripts/run_restart.py (Compose must be up).

Course: Chapter 6 durability, Chapter 7 transactions, and <A2>/tests/run_restart.py.
Only the database container is restarted. All writes target a disposable DB;
the demo database is read only. This command is deliberately outside pytest.

Ticket #23 adds a saved scenario history: the service before the restart runs
on prices-demo-v2, saves a group 1 BUY 1 B scenario and commits it (a portfolio
change). The service after the restart runs on the default prices-v1, so an
unchanged readback proves GET returns the stored history and never recomputes.
Ticket #30 adds a legacy scenario (its history removed with SQL) committed as
a second portfolio change: it must read back unchanged, still without history.
"""

from pathlib import Path
import json
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

import psycopg
import pytest

from clearfolio.db.migrate import migrate
from clearfolio.db.seed import seed
from contract import validate_response
from dbfixtures import disposable_database
from live_server import approve_proposal, live_server, request_json, wait_scenario
from race_harness import demo_snapshot, prepare_case, require

DEMO_FIXTURE = {"PRICE_FIXTURE": "prices-demo-v2"}
# Ticket #23 literals for BUY 1 B under prices-demo-v2 (not computed here).
HISTORY_FINAL = {"current": (102.03675505890406504774, 0.0071130860785114424615924),
                 "proposed": (104.12526543335814410642, 0.0054607465988065103163374)}


def prepare_history_case(url, conninfo):
    """Save a demo-fixture scenario with history, commit it, then save and commit a legacy one.

    Ticket #30: the second scenario's stored history is removed with SQL, as an
    analysis saved before histories were recorded; it is then committed, so the
    first scenario must also survive another portfolio commit unchanged.
    """
    status, proposal = request_json(url, "/groups/1/proposals", "g1-member",
                                    {"side": "BUY", "securityId": "B", "quantity": 1})
    require(status == 201, f"History draft failed: HTTP {status} {proposal}")
    path = f"/groups/1/proposals/{proposal['proposalId']}"
    status, accepted = request_json(url, path + "/scenarios", "g1-member", {})
    require(status == 202, f"History scenario failed: HTTP {status} {accepted}")
    wait_scenario(url, accepted)
    scenario = read_scenario(url, accepted["statusUrl"])
    approve_proposal(url, proposal["proposalId"])
    status, committed = request_json(
        url, path + "/commit", "g1-member",
        {"scenarioId": accepted["scenarioId"], "expectedVersion": 0}, key="restart-history")
    require(status == 201 and committed["portfolioVersion"] == 1,
            f"History commit failed: HTTP {status} {committed}")
    legacy = save_legacy_and_commit(url, conninfo)
    return {"statusUrl": accepted["statusUrl"], "saved": scenario, "legacy": legacy}


def save_legacy_and_commit(url, conninfo):
    """SELL 1 A analyzed at version 1, its history removed (legacy), then committed."""
    status, proposal = request_json(url, "/groups/1/proposals", "g1-member",
                                    {"side": "SELL", "securityId": "A", "quantity": 1})
    require(status == 201, f"Legacy draft failed: HTTP {status} {proposal}")
    path = f"/groups/1/proposals/{proposal['proposalId']}"
    status, accepted = request_json(url, path + "/scenarios", "g1-member", {})
    require(status == 202, f"Legacy scenario failed: HTTP {status} {accepted}")
    wait_scenario(url, accepted)
    with psycopg.connect(conninfo, connect_timeout=3) as conn:
        conn.execute("UPDATE scenarios SET results = results - 'history' WHERE id = %s",
                     (accepted["scenarioId"],))
    legacy = read_legacy(url, accepted["statusUrl"])
    approve_proposal(url, proposal["proposalId"])
    status, committed = request_json(
        url, path + "/commit", "g1-member",
        {"scenarioId": accepted["scenarioId"], "expectedVersion": 1}, key="restart-legacy")
    require(status == 201 and committed["portfolioVersion"] == 2,
            f"Legacy commit failed: HTTP {status} {committed}")
    return {"statusUrl": accepted["statusUrl"], "saved": legacy}


def read_legacy(url, status_url):
    """A legacy scenario reads back valid and without history; nothing is backfilled."""
    status, scenario = request_json(url, status_url, "g1-member")
    require(status == 200, f"Read legacy scenario failed: HTTP {status} {scenario}")
    validate_response("get", "/groups/{g}/scenarios/{s}", 200, scenario)
    require("history" not in scenario and scenario["status"] == "READY",
            f"Legacy scenario gained a history or changed state: {scenario}")
    return scenario


def read_scenario(url, status_url):
    """GET the scenario, validate it against the contract and check its history."""
    status, scenario = request_json(url, status_url, "g1-member")
    require(status == 200, f"Read scenario failed: HTTP {status} {scenario}")
    validate_response("get", "/groups/{g}/scenarios/{s}", 200, scenario)
    history = scenario.get("history")
    require(scenario["fixtureVersion"] == "prices-demo-v2" and history is not None
            and len(history["points"]) == 61, f"Scenario lacks demo history: {scenario}")
    for view, (index, rolling) in HISTORY_FINAL.items():
        last = history["points"][-1][view]
        require(abs(last["growthIndex"] - index) <= 1e-12
                and abs(last["rollingVolatility"] - rolling) <= 1e-12,
                f"{view} history differs from the independent expectation: {last}")
    return scenario


def restart_database():
    """Stop/start PostgreSQL without removing its volume or restarting the demo API."""
    subprocess.run(["docker", "compose", "restart", "db"], cwd=REPO,
                   check=True, timeout=90)
    subprocess.run(["docker", "compose", "up", "-d", "--wait", "--wait-timeout", "60",
                    "--no-recreate", "db"], cwd=REPO, check=True, timeout=90)


def wait_compose_ready():
    """Resolve the published API port (including API_PORT overrides); bounded poll."""
    result = subprocess.run(["docker", "compose", "port", "api", "8000"], cwd=REPO,
                            check=True, timeout=10, capture_output=True, text=True)
    url = "http://" + result.stdout.strip()
    deadline = time.monotonic() + 30
    last = "No response"
    while time.monotonic() < deadline:
        try:
            status, body = request_json(url, "/health/ready")
            if status == 200:
                print("Compose API /health/ready: HTTP 200", flush=True)
                return
            last = f"HTTP {status} {body}"
        except OSError as error:
            last = str(error)
        time.sleep(0.5)
    raise RuntimeError(f"Compose API did not recover readiness: {last}")


def read_evidence(url, conninfo, case, history_case):
    scenario = read_scenario(url, history_case["statusUrl"])
    require(scenario == history_case["saved"],
            "Saved scenario changed after the portfolio change")
    legacy = read_legacy(url, history_case["legacy"]["statusUrl"])
    require(legacy == history_case["legacy"]["saved"], "Legacy scenario changed")
    status, group1 = request_json(url, "/groups/1/portfolio", "g1-member")
    require(status == 200 and group1["version"] == 2,
            f"Group 1 portfolio did not change twice: HTTP {status} {group1}")
    status, portfolio = request_json(url, "/groups/2/portfolio", "g2-member")
    require(status == 200, f"Read portfolio failed: HTTP {status} {portfolio}")
    proposal_path = case["path"].removesuffix("/commit")
    status, proposal = request_json(url, proposal_path, "g2-member")
    require(status == 200 and proposal["state"] == "COMMITTED",
            f"Read committed proposal failed: HTTP {status} {proposal}")
    # No ledger GET is in the six-operation contract. Replay reads the stored
    # response through HTTP; the SQL read additionally verifies the full ledger row.
    status, transaction = request_json(url, case["path"], case["author"], case["body"],
                                       key="restart-durability")
    require(status == 201, f"Read stored commit failed: HTTP {status} {transaction}")
    with psycopg.connect(conninfo, connect_timeout=3) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        ledger = [row[0] for row in conn.execute(
            "SELECT to_jsonb(t) FROM ledger_transactions t WHERE group_id = 2 ORDER BY id",
        )]
    require(len(ledger) == 1 and ledger[0]["id"] == transaction["transactionId"],
            f"Expected exactly one matching ledger transaction: {ledger}")
    return {"portfolio": portfolio, "proposal": proposal, "transaction": transaction,
            "ledger": ledger, "scenario": scenario, "legacy": legacy}


def run_restart():
    demo_before = demo_snapshot()
    try:
        with disposable_database() as conninfo:
            migrate(conninfo)
            seed(conninfo)
            with live_server(conninfo, config=DEMO_FIXTURE) as url:
                history_case = prepare_history_case(url, conninfo)
                case = prepare_case(url, count=1)[0]
                status, committed = request_json(
                    url, case["path"], case["author"], case["body"], key="restart-durability",
                )
                require(status == 201, f"Commit failed: HTTP {status} {committed}")
                before = read_evidence(url, conninfo, case, history_case)
                require(before["portfolio"] == {
                    "groupId": 2, "cashCad": "20.00", "version": 1,
                    "holdings": [{"securityId": "C", "quantity": 8}],
                }, f"Unexpected committed portfolio: {before}")
                print("Before restart: " + json.dumps(before, sort_keys=True), flush=True)
            restart_database()
            # Default fixture after the restart: a recomputing GET would differ.
            with live_server(conninfo) as url:
                after = read_evidence(url, conninfo, case, history_case)
                print("After restart: " + json.dumps(after, sort_keys=True), flush=True)
                require(after == before, "Restart state changed (before/after differ)")
    finally:
        # The disposable database context has already dropped its database here.
        require(demo_snapshot() == demo_before, "Demo database changed during restart run")
        print("Demo seed rows unchanged", flush=True)
        wait_compose_ready()
    print("Restart durability PASS; disposable database dropped", flush=True)


def main():
    # Match the other standalone harnesses, including spawned server identities.
    import conftest  # noqa: F401

    try:
        run_restart()
    except (Exception, pytest.fail.Exception) as error:
        print(f"Restart harness FAILED: {error}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
