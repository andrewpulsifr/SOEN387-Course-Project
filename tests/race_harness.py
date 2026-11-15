"""Isolated HTTP unsafe control with durable ledger reconciliation."""

from concurrent.futures import ThreadPoolExecutor

import psycopg
from psycopg import sql

from clearfolio.db.migrate import migrate
from clearfolio.db.seed import DATA_TABLES, seed
from contract import validate_response
from dbfixtures import database_url, disposable_database
from live_server import live_server, request_json


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def prepare_case(url):
    """Two independent READY-at-v0 proposals, created through real routes."""
    cases = []
    for _ in range(2):
        status, proposal = request_json(url, "/groups/2/proposals", "g2-member",
                                       {"side": "BUY", "securityId": "C", "quantity": 8})
        require(status == 201, f"Draft failed: HTTP {status} {proposal}")
        path = f"/groups/2/proposals/{proposal['proposalId']}"
        status, accepted = request_json(url, path + "/scenarios", "g2-member", {})
        require(status == 202, f"Scenario failed: HTTP {status} {accepted}")
        status, scenario = request_json(url, accepted["statusUrl"], "g2-member")
        require(status == 200 and scenario["status"] == "READY"
                and scenario["portfolioVersion"] == 0,
                f"Expected READY at v0: HTTP {status} {scenario}")
        cases.append({"path": path + "/commit", "proposal": proposal["proposalId"],
                      "scenario": accepted["scenarioId"],
                      "body": {"scenarioId": accepted["scenarioId"], "expectedVersion": 0}})
    return cases


def read_state(conninfo):
    with psycopg.connect(conninfo) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        cash, version = conn.execute(
            "SELECT cash_cents, version FROM portfolios WHERE group_id = 2",
        ).fetchone()
        holdings = conn.execute(
            "SELECT security_id, quantity FROM holdings WHERE group_id = 2 ORDER BY security_id",
        ).fetchall()
        ledger = conn.execute(
            "SELECT id, proposal_id, scenario_id, side, security_id, quantity, "
            "price_cents, amount_cents, portfolio_version "
            "FROM ledger_transactions WHERE group_id = 2 ORDER BY id",
        ).fetchall()
        proposals = conn.execute(
            "SELECT id, state FROM proposals WHERE group_id = 2 ORDER BY id",
        ).fetchall()
    implied = 10000 + sum(row[7] if row[3] == "SELL" else -row[7] for row in ledger)
    return {"cashCents": cash, "version": version, "holdings": holdings,
            "ledger": ledger, "ledgerImpliedCashCents": implied, "proposals": proposals}


def demo_snapshot():
    """Read only: never migrate, seed, reset or otherwise write the demo DB."""
    with psycopg.connect(database_url("clearfolio"), connect_timeout=3) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        tables = {row[0] for row in conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'",
        )}
        return {table: conn.execute(sql.SQL(
            "SELECT to_jsonb(t) FROM {} t ORDER BY to_jsonb(t)::text"
        ).format(sql.Identifier(table))).fetchall()
                for table in (*DATA_TABLES, "schema_migrations") if table in tables}


def run_unsafe_control():
    before = demo_snapshot()
    try:
        with disposable_database() as conninfo:
            migrate(conninfo)
            seed(conninfo)
            with live_server(conninfo, unsafe=True) as url:
                cases = prepare_case(url)
                initial = read_state(conninfo)
                require(initial["cashCents"] == 10000 and initial["holdings"] == []
                        and initial["version"] == 0 and initial["ledger"] == [],
                        f"Unexpected initial state: {initial}")
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futures = [pool.submit(request_json, url, case["path"],
                                           f"g2-approver{index}", case["body"], f"race-{index}")
                               for index, case in enumerate(cases, 1)]
                    responses = [future.result(timeout=15) for future in futures]
                for index, (status, body) in enumerate(responses, 1):
                    print(f"Approver {index}: HTTP {status} {body}", flush=True)
                state = read_state(conninfo)
                print(f"Final state: {state}", flush=True)
                spent = sum(row[7] for row in state["ledger"])
                print(f"Ledger spending: CAD{spent / 100:.2f}; displayed cash: "
                      f"CAD{state['cashCents'] / 100:.2f}; ledger-implied cash: "
                      f"{'-' if state['ledgerImpliedCashCents'] < 0 else ''}"
                      f"CAD{abs(state['ledgerImpliedCashCents']) / 100:.2f}", flush=True)
                require([status for status, _ in responses] == [201, 201],
                        "Unsafe control requires two HTTP 201 commits (check server barrier errors)")
                for case, (_, body) in zip(cases, responses):
                    validate_response("post", "/groups/{g}/proposals/{p}/commit", 201, body)
                    require(body == {"transactionId": body["transactionId"],
                                     "proposalId": case["proposal"], "portfolioVersion": 1,
                                     "cashCad": "20.00",
                                     "holdings": [{"securityId": "C", "quantity": 8}]},
                            f"Unexpected commit response: {body}")
                status, displayed = request_json(url, "/groups/2/portfolio", "g2-member")
                print(f"Portfolio: HTTP {status} {displayed}", flush=True)
                require(status == 200 and displayed == {
                    "groupId": 2, "cashCad": "20.00", "version": 1,
                    "holdings": [{"securityId": "C", "quantity": 8}],
                }, f"Unexpected displayed portfolio: HTTP {status} {displayed}")
                require(state["cashCents"] == 2000 and state["version"] == 1
                        and state["holdings"] == [("C", 8)], "Lost update was not reproduced")
                require(len(state["ledger"]) == 2 and spent == 16000
                        and state["ledgerImpliedCashCents"] == -6000,
                        "Expected two CAD80 ledger trades and -CAD60 implied cash")
                expected = {(case["proposal"], case["scenario"]) for case in cases}
                require({(row[1], row[2]) for row in state["ledger"]} == expected
                        and all(row[3:] == ("BUY", "C", 8, 1000, 8000, 1)
                                for row in state["ledger"]), "Unexpected ledger trade details")
                require(state["proposals"] == [(case["proposal"], "COMMITTED") for case in cases],
                        "Both proposals must be committed")
                require({body["transactionId"] for _, body in responses}
                        == {row[0] for row in state["ledger"]}, "Responses do not match ledger IDs")
                print("Unsafe control reproduced", flush=True)
                return {"responses": responses, "state": state}
    finally:
        require(demo_snapshot() == before, "Demo database changed during the harness run")
        print("Demo seed rows unchanged" + (" (demo not initialized)" if not before else ""),
              flush=True)
