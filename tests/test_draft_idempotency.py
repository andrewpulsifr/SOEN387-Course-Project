"""Owned, exact-byte draft replay through real HTTP and PostgreSQL (#33)."""

from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier

import psycopg
import pytest

from contract import validate_response
from live_server import live_server, request_json
from test_commit import stored_state
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import TRADE

PATH = "/groups/1/proposals"
RAW = json.dumps(TRADE).encode()


def checked(result, status, code=None):
    actual, body = result
    assert actual == status, body
    validate_response("post", "/groups/{g}/proposals", status, body)
    if code:
        assert body["code"] == code
    return body


@pytest.mark.dod3
@pytest.mark.dod4
def test_owned_draft_replay_survives_restart_and_current_state_changes(portfolio_db):
    with live_server(portfolio_db) as origin:
        first = request_json(origin, PATH, "g1-member", RAW, key="draft-1")
        body = checked(first, 201)
        assert body["author"] == "g1-member"
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version=7 WHERE group_id=1")
    before = stored_state(portfolio_db)
    with live_server(portfolio_db) as origin:
        assert request_json(origin, PATH, "g1-member", RAW, key="draft-1") == first
        for subject, raw in (("g1-approver1", RAW),
                             ("g1-member", json.dumps(TRADE, indent=2).encode()),
                             ("g1-member", json.dumps({**TRADE, "quantity": 2}).encode())):
            checked(request_json(origin, PATH, subject, raw, key="draft-1"),
                    409, "IDEMPOTENCY_KEY_REUSED")
        assert stored_state(portfolio_db) == before
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("DELETE FROM memberships WHERE user_id="
                         "(SELECT id FROM users WHERE subject='g1-member')")
        checked(request_json(origin, PATH, "g1-member", RAW, key="draft-1"), 404, "NOT_FOUND")


@pytest.mark.dod3
def test_concurrent_draft_replay_creates_one_row_and_reserves_nothing(portfolio_db):
    before = stored_state(portfolio_db)
    with live_server(portfolio_db) as origin:
        barrier = Barrier(2, timeout=5)

        def send(_):
            barrier.wait()
            return request_json(origin, PATH, "g1-member", RAW, key="shared-draft")

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(send, range(2)))
        checked(responses[0], 201)
        assert responses[0] == responses[1]
    after = stored_state(portfolio_db)
    assert len(after["proposals"]) == len(after["idempotency_outcomes"]) == 1
    for table in ("portfolios", "holdings", "ledger_transactions", "scenarios"):
        assert after[table] == before[table]


@pytest.mark.dod3
@pytest.mark.parametrize("failure", [400, 401, 404, 422, 500])
def test_failed_draft_does_not_bind_key_or_leave_a_proposal(portfolio_db, failure):
    if failure == 500:
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("""
                CREATE FUNCTION fail_outcome() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'injected draft outcome failure'; END $$;
                CREATE TRIGGER fail_outcome BEFORE UPDATE ON idempotency_outcomes
                FOR EACH ROW EXECUTE FUNCTION fail_outcome();
            """)
    with live_server(portfolio_db) as origin:
        before = stored_state(portfolio_db)
        raw = b"{bad" if failure == 400 else (
            json.dumps({**TRADE, "securityId": "UNKNOWN"}).encode() if failure == 422 else RAW)
        subject = None if failure == 401 else "g1-outsider" if failure == 404 else "g1-member"
        checked(request_json(origin, PATH, subject, raw, key="unbound"), failure)
        assert stored_state(portfolio_db) == before
        if failure == 500:
            with psycopg.connect(portfolio_db) as conn:
                conn.execute("DROP TRIGGER fail_outcome ON idempotency_outcomes")
        checked(request_json(origin, PATH, "g1-member", RAW, key="unbound"), 201)


@pytest.mark.parametrize("key", ["", "bad key", "a" * 129])
def test_optional_key_must_be_valid_when_present(portfolio_db, key):
    from clearfolio.app import create_app
    from test_proposals import headers

    client = create_app({"DATABASE_URL": portfolio_db}).test_client()
    response = client.post(PATH, data=RAW, content_type="application/json",
                           headers={**headers(), "Idempotency-Key": key})
    checked((response.status_code, response.get_json()), 400, "INVALID_REQUEST")
    assert stored_state(portfolio_db)["idempotency_outcomes"] == []


def test_key_namespace_includes_operation_target_but_is_scoped_to_group(portfolio_db):
    with live_server(portfolio_db) as origin:
        first = checked(request_json(origin, PATH, "g1-approver1", RAW, key="target"), 201)
        checked(request_json(origin, f"{PATH}/{first['proposalId']}/commit", "g1-approver1",
                             {"scenarioId": 1, "expectedVersion": 0}, key="target"),
                409, "IDEMPOTENCY_KEY_REUSED")
        checked(request_json(origin, "/groups/2/proposals", "g2-member", RAW, key="target"), 201)
