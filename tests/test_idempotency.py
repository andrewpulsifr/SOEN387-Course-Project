"""Durable, group-scoped atomic commit replay (ticket #14, ADR-0005)."""

from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier, Event

import psycopg
from psycopg.types.json import Jsonb
import pytest

from clearfolio.app import create_app
from clearfolio.db.proposals import ProposalSession
from live_server import live_server, request_json
from race_harness import prepare_case, read_state
from test_commit import BUY_C, checked, commit, prepared, stored_state
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client, headers  # noqa: F401


@pytest.mark.dod3
def test_success_replays_byte_for_byte_from_another_app(client, portfolio_db):
    proposal, scenario = prepared(client)
    first = commit(client, proposal, scenario)
    checked(first, 201)
    before = stored_state(portfolio_db)
    restarted = create_app({"DATABASE_URL": portfolio_db}).test_client()
    replay = commit(restarted, proposal, scenario)
    checked(replay, 201)
    assert replay.data == first.data
    assert stored_state(portfolio_db) == before
    assert len(before["ledger_transactions"]) == 1
    assert len(before["idempotency_outcomes"]) == 1
    stored = before["idempotency_outcomes"][0]
    assert stored[6:8] == (201, first.get_json())


@pytest.mark.dod3
def test_stored_stale_outcome_survives_later_portfolio_versions(client, portfolio_db):
    proposal, scenario = prepared(client)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version = 7 WHERE group_id = 2")
    first = commit(client, proposal, scenario)
    assert checked(first, 409, "STALE_PORTFOLIO")["currentVersion"] == 7
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version = 9 WHERE group_id = 2")
    replay = commit(client, proposal, scenario)
    assert checked(replay, 409, "STALE_PORTFOLIO")["currentVersion"] == 7
    assert replay.data == first.data


@pytest.mark.dod3
@pytest.mark.parametrize("change", ["body", "raw-bytes", "proposal-path"])
def test_existing_key_rejects_any_changed_request_identity(client, portfolio_db, change):
    proposal, scenario = prepared(client)
    other, _ = prepared(client)
    body = {"scenarioId": scenario, "expectedVersion": 0}
    raw = json.dumps(body)
    auth = {**headers("g2-approver1"), "Idempotency-Key": "commit-1"}
    first = client.post(f"/groups/2/proposals/{proposal}/commit", data=raw,
                        content_type="application/json", headers=auth)
    checked(first, 201)
    before = stored_state(portfolio_db)
    path = f"/groups/2/proposals/{other if change == 'proposal-path' else proposal}/commit"
    if change == "body":
        body["expectedVersion"] = 1
        raw = json.dumps(body)
    elif change == "raw-bytes":
        raw = json.dumps(body, indent=2)
    response = client.post(path, data=raw, content_type="application/json", headers=auth)
    checked(response, 409, "IDEMPOTENCY_KEY_REUSED")
    assert stored_state(portfolio_db) == before
    assert client.post(f"/groups/2/proposals/{proposal}/commit", data=json.dumps(
        {"scenarioId": scenario, "expectedVersion": 0}),
        content_type="application/json", headers=auth).data == first.data


@pytest.mark.dod3
def test_key_namespace_is_per_group(client, portfolio_db):
    for group in (1, 2):
        proposal, scenario = prepared(client, {**BUY_C, "quantity": 1}, group)
        checked(commit(client, proposal, scenario, group=group), 201)
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT group_id, idempotency_key FROM idempotency_outcomes "
                            "ORDER BY group_id").fetchall() == [(1, "commit-1"), (2, "commit-1")]


@pytest.mark.dod3
@pytest.mark.parametrize("failure", [400, 401, 403, 404, 500])
def test_non_business_failure_does_not_bind_key(client, portfolio_db, failure):
    proposal, scenario = prepared(client)
    path = f"/groups/2/proposals/{proposal}/commit"
    if failure == 500:
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("""
                CREATE FUNCTION fail_outcome() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'injected outcome storage failure'; END $$;
                CREATE TRIGGER fail_outcome BEFORE UPDATE ON idempotency_outcomes
                FOR EACH ROW EXECUTE FUNCTION fail_outcome();
            """)
    before = stored_state(portfolio_db)
    auth = headers("g2-member" if failure == 403 else "g2-approver1")
    auth["Idempotency-Key"] = "commit-1"
    if failure == 401:
        auth.pop("Authorization")
    response = client.post(path.replace(f"/{proposal}/", "/999999/") if failure == 404 else path,
                           headers=auth, data="{bad" if failure == 400 else json.dumps(
                               {"scenarioId": scenario, "expectedVersion": 0}),
                           content_type="application/json")
    checked(response, failure)
    assert stored_state(portfolio_db) == before
    if failure == 500:
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("DROP TRIGGER fail_outcome ON idempotency_outcomes")
    checked(commit(client, proposal, scenario), 201)
    assert len(stored_state(portfolio_db)["ledger_transactions"]) == 1


@pytest.mark.dod3
@pytest.mark.dod4
def test_revoked_approver_cannot_replay_and_colleague_cannot_reuse_owned_key(client, portfolio_db):
    proposal, scenario = prepared(client)
    other, other_scenario = prepared(client)
    first = commit(client, proposal, scenario)
    checked(first, 201)
    # Mint the original token before revocation and keep using those exact bytes.
    auth = {**headers("g2-approver1"), "Idempotency-Key": "commit-1"}
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE memberships SET role = 'member' WHERE user_id = "
                     "(SELECT id FROM users WHERE subject = 'g2-approver1')")
    for p, s, key in ((proposal, scenario, "commit-1"), (other, other_scenario, "new")):
        checked(client.post(f"/groups/2/proposals/{p}/commit",
                            headers={**auth, "Idempotency-Key": key},
                            json={"scenarioId": s, "expectedVersion": 0}), 403, "FORBIDDEN")
    replay = commit(client, proposal, scenario, subject="g2-approver2")
    checked(replay, 409, "IDEMPOTENCY_KEY_REUSED")


@pytest.mark.dod3
def test_new_key_on_committed_proposal_stores_business_conflict(client, portfolio_db):
    proposal, scenario = prepared(client)
    checked(commit(client, proposal, scenario), 201)
    first = commit(client, proposal, scenario, key="new")
    checked(first, 409, "PROPOSAL_ALREADY_COMMITTED")
    assert commit(client, proposal, scenario, key="new").data == first.data
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT status_code, response_body FROM idempotency_outcomes "
                            "WHERE idempotency_key = 'new'").fetchone() == (409, first.get_json())


@pytest.mark.dod3
@pytest.mark.parametrize("code", ["SCENARIO_MISMATCH", "SCENARIO_NOT_READY", "STALE_SCENARIO",
                                  "INSUFFICIENT_CASH", "INSUFFICIENT_SHARES"])
def test_remaining_business_failures_stay_bound_after_repair(client, portfolio_db, code):
    group = 1 if code == "INSUFFICIENT_SHARES" else 2
    trade = {"side": "SELL", "securityId": "A", "quantity": 1} if group == 1 else BUY_C
    proposal, scenario = prepared(client, trade, group)
    with psycopg.connect(portfolio_db) as conn:
        original = conn.execute("SELECT * FROM scenarios WHERE id = %s", (scenario,)).fetchone()
        if code == "SCENARIO_MISMATCH":
            conn.execute("DELETE FROM outbox WHERE scenario_id = %s", (scenario,))
            conn.execute("DELETE FROM scenarios WHERE id = %s", (scenario,))
        elif code == "SCENARIO_NOT_READY":
            conn.execute("UPDATE scenarios SET status = 'RUNNING', results = NULL WHERE id = %s",
                         (scenario,))
        elif code == "STALE_SCENARIO":
            conn.execute("UPDATE scenarios SET portfolio_version = 1 WHERE id = %s", (scenario,))
        elif code == "INSUFFICIENT_CASH":
            conn.execute("UPDATE portfolios SET cash_cents = 0 WHERE group_id = 2")
        else:
            conn.execute("DELETE FROM holdings WHERE group_id = 1")
    first = commit(client, proposal, scenario, group=group)
    checked(first, 409, code)
    with psycopg.connect(portfolio_db) as conn:
        if code == "SCENARIO_MISMATCH":
            values = (*original[:5], Jsonb(original[5]), Jsonb(original[6]), original[7])
            conn.execute("INSERT INTO scenarios (id, group_id, proposal_id, status, portfolio_version, "
                         "inputs, results, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", values)
        elif code in {"SCENARIO_NOT_READY", "STALE_SCENARIO"}:
            conn.execute("UPDATE scenarios SET status = 'READY', portfolio_version = 0, "
                         "results = %s WHERE id = %s", (Jsonb(original[6]), scenario))
        elif code == "INSUFFICIENT_CASH":
            conn.execute("UPDATE portfolios SET cash_cents = 10000 WHERE group_id = 2")
        else:
            conn.execute("INSERT INTO holdings VALUES (1, 'A', 1)")
    replay = commit(client, proposal, scenario, group=group)
    checked(replay, 409, code)
    assert replay.data == first.data
    checked(commit(client, proposal, scenario, group=group, key="repaired"), 201)


@pytest.mark.dod3
def test_same_key_concurrent_http_requests_write_one_trade(portfolio_db):
    with live_server(portfolio_db) as url:
        case = prepare_case(url)[0]
        barrier = Barrier(2, timeout=5)

        def send():
            barrier.wait()
            return request_json(url, case["path"], "g2-approver1", case["body"], key="shared")

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda _: send(), range(2)))
        assert responses[0] == responses[1]
        assert responses[0][0] == 201
    state = read_state(portfolio_db)
    assert len(state["ledger"]) == 1
    assert state["cashCents"] == 2000
    assert state["holdings"] == [("C", 8)]
    assert state["version"] == 1


@pytest.mark.dod3
def test_waiting_claim_proceeds_when_first_command_rolls_back(client, portfolio_db, monkeypatch):
    proposal, scenario = prepared(client)
    original = ProposalSession.record_trade
    entered, release, second_entered = Event(), Event(), Event()
    original_claim = ProposalSession.claim_key

    def observe_claim(session, *args):
        if entered.is_set():
            second_entered.set()
        return original_claim(session, *args)

    def fail_first(session, *args):
        if not entered.is_set():
            entered.set()
            assert release.wait(2)
            raise RuntimeError("injected first claimant rollback")
        return original(session, *args)

    monkeypatch.setattr(ProposalSession, "claim_key", observe_claim)
    monkeypatch.setattr(ProposalSession, "record_trade", fail_first)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(commit, client.application.test_client(), proposal, scenario)
        assert entered.wait(2)
        second = pool.submit(commit, client.application.test_client(), proposal, scenario)
        try:
            assert second_entered.wait(2)
            assert not second.done()
        finally:
            release.set()
        checked(first.result(timeout=5), 500, "INTERNAL_ERROR")
        checked(second.result(timeout=5), 201)
    assert len(stored_state(portfolio_db)["ledger_transactions"]) == 1
