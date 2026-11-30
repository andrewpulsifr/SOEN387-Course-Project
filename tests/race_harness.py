"""Isolated HTTP protected races and unsafe control with ledger reconciliation."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier

import psycopg
from psycopg import sql

from clearfolio.db.migrate import migrate
from clearfolio.db.seed import DATA_TABLES, seed
from contract import validate_response
from dbfixtures import database_url, disposable_database
from live_server import approve_proposal, live_server, request_json, wait_scenario


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def prepare_case(url, count=2):
    """Independent READY-at-v0 proposals, created through real routes."""
    cases = []
    for index in range(count):
        author = "g2-member" if index == 0 else "g2-approver2"
        status, proposal = request_json(url, "/groups/2/proposals", author,
                                       {"side": "BUY", "securityId": "C", "quantity": 8})
        require(status == 201, f"Draft failed: HTTP {status} {proposal}")
        path = f"/groups/2/proposals/{proposal['proposalId']}"
        status, accepted = request_json(url, path + "/scenarios", author, {})
        require(status == 202, f"Scenario failed: HTTP {status} {accepted}")
        status, scenario = wait_scenario(url, accepted, author)
        require(status == 200 and scenario["status"] == "READY"
                and scenario["portfolioVersion"] == 0,
                f"Expected READY at v0: HTTP {status} {scenario}")
        approve_proposal(url, proposal["proposalId"], group=2)
        cases.append({"author": author, "path": path + "/commit", "proposal": proposal["proposalId"],
                      "scenario": accepted["scenarioId"],
                      "body": {"scenarioId": accepted["scenarioId"], "expectedVersion": 0}})
    return cases


def read_state(conninfo, opening=None):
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
        outcomes = conn.execute(
            "SELECT idempotency_key, status_code, response_body FROM idempotency_outcomes "
            "WHERE group_id = 2 ORDER BY idempotency_key",
        ).fetchall()
    opening = opening or {"cashCents": 10000, "holdings": []}
    implied = opening["cashCents"] + sum(row[7] if row[3] == "SELL" else -row[7] for row in ledger)
    implied_holdings = Counter(dict(opening["holdings"]))
    for row in ledger:
        implied_holdings[row[4]] += row[5] if row[3] == "BUY" else -row[5]
    return {"cashCents": cash, "version": version, "holdings": holdings,
            "ledger": ledger, "ledgerImpliedCashCents": implied, "proposals": proposals,
            "ledgerImpliedHoldings": sorted((s, q) for s, q in implied_holdings.items() if q),
            "keyOutcomes": outcomes}


def run_protected_case(number):
    require(number in (1, 2, 3), f"Unknown protected case: {number}")
    before = demo_snapshot()
    print(f"Protected case {number}", flush=True)
    try:
        with disposable_database() as conninfo:
            migrate(conninfo)
            seed(conninfo)
            with live_server(conninfo) as url:
                cases = prepare_case(url, count=2 if number == 1 else 1)
                initial = read_state(conninfo)
                require(initial["cashCents"] == 10000 and initial["holdings"] == []
                        and initial["version"] == 0 and initial["ledger"] == []
                        and initial["keyOutcomes"] == [], f"Unexpected initial state: {initial}")
                requests = cases if number == 1 else [cases[0], cases[0]]
                keys = ["shared", "shared"] if number == 3 else ["race-1", "race-2"]
                # Encode once per proposal: cases 2 and 3 send identical raw bytes.
                bodies = {case["proposal"]: json.dumps(case["body"]).encode() for case in cases}
                barrier = Barrier(2, timeout=5)

                def send(index):
                    case = requests[index]
                    barrier.wait()
                    subject = case["author"]
                    return request_json(url, case["path"], subject,
                                        bodies[case["proposal"]], keys[index])

                with ThreadPoolExecutor(max_workers=2) as pool:
                    futures = [pool.submit(send, index) for index in range(2)]
                    responses = [future.result(timeout=15) for future in futures]
                for index, (status, body) in enumerate(responses, 1):
                    actor = 1 if number == 3 else index
                    print(f"Author {actor}: HTTP {status} {body} (attempt {index})", flush=True)
                state = read_state(conninfo, initial)
                print(f"Final state: {state}", flush=True)
                require(sorted(status for status, _ in responses)
                        == ([201, 201] if number == 3 else [201, 409]),
                        f"Unexpected protected responses: {responses}")
                for status, body in responses:
                    validate_response("post", "/groups/{g}/proposals/{p}/commit", status, body)
                    if status == 409:
                        code = "STALE_PORTFOLIO" if number == 1 else "PROPOSAL_ALREADY_COMMITTED"
                        require(body["code"] == code, f"Expected {code}: {body}")
                        if number == 1:
                            require(body.get("currentVersion") == 1, f"Wrong current version: {body}")
                if number == 3:
                    require(responses[0] == responses[1], "Same-key responses differ")
                require(state["cashCents"] == state["ledgerImpliedCashCents"] == 2000
                        and state["holdings"] == state["ledgerImpliedHoldings"] == [("C", 8)]
                        and state["version"] == 1 and len(state["ledger"]) == 1,
                        f"Portfolio and ledger do not reconcile: {state}")
                ledger = state["ledger"][0]
                require(ledger[3:] == ("BUY", "C", 8, 1000, 8000, 1),
                        f"Wrong ledger trade: {ledger}")
                for case, (status, body) in zip(requests, responses):
                    if status == 201:
                        require((ledger[1], ledger[2]) == (case["proposal"], case["scenario"])
                                and body == {"transactionId": ledger[0],
                                             "proposalId": case["proposal"], "portfolioVersion": 1,
                                             "cashCad": "20.00",
                                             "holdings": [{"securityId": "C", "quantity": 8}]},
                                f"Success does not match the ledger: {body}")
                require(state["proposals"] == [
                    (case["proposal"], "COMMITTED" if case["proposal"] == ledger[1] else "DRAFT")
                    for case in cases
                ], f"Wrong proposal states: {state['proposals']}")
                require(len(state["keyOutcomes"]) == (1 if number == 3 else 2)
                        and {key: (status, body) for key, status, body in state["keyOutcomes"]}
                        == dict(zip(keys, responses)), "Stored key outcomes do not match responses")
                status, displayed = request_json(url, "/groups/2/portfolio", "g2-member")
                print(f"Portfolio: HTTP {status} {displayed}", flush=True)
                require(status == 200 and displayed == {
                    "groupId": 2, "cashCad": "20.00", "version": 1,
                    "holdings": [{"securityId": "C", "quantity": 8}],
                }, f"Unexpected displayed portfolio: HTTP {status} {displayed}")
                print(f"Protected case {number} passed", flush=True)
                return {"responses": responses, "state": state}
    finally:
        require(demo_snapshot() == before, "Demo database changed during the harness run")
        print("Demo seed rows unchanged" + (" (demo not initialized)" if not before else ""),
              flush=True)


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
                                           case["author"], case["body"], f"race-{index}")
                               for index, case in enumerate(cases, 1)]
                    responses = [future.result(timeout=15) for future in futures]
                for index, (status, body) in enumerate(responses, 1):
                    print(f"Author {index}: HTTP {status} {body}", flush=True)
                state = read_state(conninfo, initial)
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
