"""DoD 7 restart evidence: python3 scripts/run_restart.py (Compose must be up).

Course: Chapter 6 durability, Chapter 7 transactions, and <A2>/tests/run_restart.py.
Only the database container is restarted. All writes target a disposable DB;
the demo database is read only. This command is deliberately outside pytest.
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
from dbfixtures import disposable_database
from live_server import live_server, request_json
from race_harness import demo_snapshot, prepare_case, require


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


def read_evidence(url, conninfo, case):
    status, portfolio = request_json(url, "/groups/2/portfolio", "g2-member")
    require(status == 200, f"Read portfolio failed: HTTP {status} {portfolio}")
    proposal_path = case["path"].removesuffix("/commit")
    status, proposal = request_json(url, proposal_path, "g2-member")
    require(status == 200 and proposal["state"] == "COMMITTED",
            f"Read committed proposal failed: HTTP {status} {proposal}")
    # No ledger GET is in the six-operation contract. Replay reads the stored
    # response through HTTP; the SQL read additionally verifies the full ledger row.
    status, transaction = request_json(url, case["path"], "g2-approver1", case["body"],
                                       key="restart-durability")
    require(status == 201, f"Read stored commit failed: HTTP {status} {transaction}")
    with psycopg.connect(conninfo, connect_timeout=3) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        ledger = [row[0] for row in conn.execute(
            "SELECT to_jsonb(t) FROM ledger_transactions t WHERE group_id = 2 ORDER BY id",
        )]
    require(len(ledger) == 1 and ledger[0]["id"] == transaction["transactionId"],
            f"Expected exactly one matching ledger transaction: {ledger}")
    return {"portfolio": portfolio, "proposal": proposal,
            "transaction": transaction, "ledger": ledger}


def run_restart():
    demo_before = demo_snapshot()
    try:
        with disposable_database() as conninfo:
            migrate(conninfo)
            seed(conninfo)
            with live_server(conninfo) as url:
                case = prepare_case(url, count=1)[0]
                status, committed = request_json(
                    url, case["path"], "g2-approver1", case["body"], key="restart-durability",
                )
                require(status == 201, f"Commit failed: HTTP {status} {committed}")
                before = read_evidence(url, conninfo, case)
                require(before["portfolio"] == {
                    "groupId": 2, "cashCad": "20.00", "version": 1,
                    "holdings": [{"securityId": "C", "quantity": 8}],
                }, f"Unexpected committed portfolio: {before}")
                print("Before restart: " + json.dumps(before, sort_keys=True), flush=True)
            restart_database()
            with live_server(conninfo) as url:
                after = read_evidence(url, conninfo, case)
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
