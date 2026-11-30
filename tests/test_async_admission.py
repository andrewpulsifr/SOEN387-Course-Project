"""Admission is local, atomic, member-bound and durable on PostgreSQL."""

from concurrent.futures import ThreadPoolExecutor

import psycopg

from clearfolio.app import create_app
from test_proposals import client, draft, headers  # noqa: F401
from test_portfolio import portfolio_db  # noqa: F401


def admit(client, proposal, *, key="analysis-1", subject="g1-member", body=b""):
    return client.post(f"/groups/1/proposals/{proposal}/scenarios", data=body,
                       content_type="application/json", headers={
                           **headers(subject), "Idempotency-Key": key,
                           "X-Request-ID": "admission-original"})


def test_queued_metadata_and_exact_keyed_replay(client, portfolio_db):
    proposal = draft(client).json["proposalId"]
    first = admit(client, proposal)
    assert first.status_code == 202
    queued = client.get(first.json["statusUrl"], headers=headers()).json
    assert queued["status"] == "QUEUED"
    assert queued["current"] is None and queued["proposed"] is None
    assert "history" not in queued
    with psycopg.connect(portfolio_db) as conn:
        saved = conn.execute("SELECT inputs FROM scenarios").fetchone()[0]
        assert saved["subject"] == "g1-member"
        assert saved["requestId"] == "admission-original"
        assert saved["valuationPrices"] == {"A": 10000, "B": 10000}
        assert len(saved["expectedDates"]) == 61
        assert conn.execute("SELECT count(*) FROM outbox").fetchone() == (1,)
        assert conn.execute("SELECT status_code FROM idempotency_outcomes").fetchone() == (202,)
        conn.execute("UPDATE proposals SET state = 'COMMITTED' WHERE id = %s", (proposal,))
    replay = client.post(f"/groups/1/proposals/{proposal}/scenarios", headers={
        **headers(), "Idempotency-Key": "analysis-1", "X-Request-ID": "later"})
    assert replay.status_code == 202
    assert replay.data == first.data and replay.headers == first.headers
    for subject, body in (("g1-approver1", b""), ("g1-member", b"{}")):
        assert admit(client, proposal, subject=subject, body=body).json["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert admit(client, proposal, subject="g1-outsider").status_code == 404
    assert admit(client, proposal, key="fresh").json["code"] == "PROPOSAL_ALREADY_COMMITTED"
    other = draft(client).json["proposalId"]
    assert admit(client, other).json["code"] == "IDEMPOTENCY_KEY_REUSED"


def test_simultaneous_key_admits_one_pair(client, portfolio_db):
    proposal = draft(client).json["proposalId"]
    def send(_):
        return admit(create_app({"DATABASE_URL": portfolio_db}).test_client(), proposal).json
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(send, range(6)))
    assert all(body == results[0] for body in results)
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM scenarios").fetchone() == (1,)
        assert conn.execute("SELECT count(*) FROM outbox").fetchone() == (1,)


def test_outbox_write_failure_rolls_back_scenario_and_key(client, portfolio_db):
    proposal = draft(client).json["proposalId"]
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("ALTER TABLE outbox ADD CHECK (false) NOT VALID")
    assert admit(client, proposal).status_code == 500
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM scenarios").fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM idempotency_outcomes").fetchone() == (0,)
