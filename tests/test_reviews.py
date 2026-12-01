"""Latest proposal verdicts and authorized exact-byte replay (#37)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest

from contract import validate_response
from clearfolio.db.proposals import ProposalSession
from clearfolio.services.errors import Forbidden
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client, draft, headers  # noqa: F401

TEMPLATE = "/groups/{g}/proposals/{p}/reviews"


def review(client, proposal, verdict="APPROVE", reason=None, subject="g1-approver1",
           key=None, raw=None):
    body = {"verdict": verdict}
    if reason is not None:
        body["reason"] = reason
    auth = headers(subject)
    if key is not None:
        auth["Idempotency-Key"] = key
    return client.post(f"/groups/1/proposals/{proposal}/reviews", headers=auth,
                       **({"data": raw, "content_type": "application/json"}
                          if raw is not None else {"json": body}))


def checked(response, status=200, code=None):
    body = response.get_json()
    assert response.status_code == status, body
    validate_response("post", TEMPLATE, status, body)
    if code:
        assert body["code"] == code
    return body


def ready(client, conninfo, author="g1-member"):
    proposal = draft(client, subject=author).get_json()["proposalId"]
    with psycopg.connect(conninfo) as conn:
        conn.execute("INSERT INTO scenarios (group_id, proposal_id, status, portfolio_version, "
                     "inputs, results) VALUES (1, %s, 'READY', 0, '{}', '{}')", (proposal,))
    return proposal


def detail(client, proposal):
    return client.get(f"/groups/1/proposals/{proposal}", headers=headers()).get_json()


def test_latest_verdict_per_approver_and_delayed_replay(client, portfolio_db):
    p = ready(client, portfolio_db)
    approval = checked(review(client, p, key="approval"))
    assert approval == {"proposalId": p, "reviewer": "g1-approver1",
                        "verdict": "APPROVE", "reason": None}
    checked(review(client, p, "REQUEST_CHANGES", "Reduce risk", key="changes"))
    checked(review(client, p, "REQUEST_CHANGES", "Check quantity", subject="g1-approver2"))
    assert checked(review(client, p, key="approval")) == approval
    assert detail(client, p)["reviewStatus"] == "CHANGES_REQUESTED"
    assert len(detail(client, p)["reviews"]) == 2
    checked(review(client, p))
    assert detail(client, p)["reviewStatus"] == "CHANGES_REQUESTED"
    checked(review(client, p, subject="g1-approver2"))
    assert detail(client, p)["reviewStatus"] == "APPROVED"
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE proposals SET state='COMMITTED' WHERE id=%s", (p,))
    assert checked(review(client, p, key="approval")) == approval
    checked(review(client, p), 409, "PROPOSAL_ALREADY_COMMITTED")


@pytest.mark.parametrize("reason", [None, "", " \n\t", "x" * 501])
def test_change_request_needs_bounded_nonblank_reason(client, portfolio_db, reason):
    checked(review(client, ready(client, portfolio_db), "REQUEST_CHANGES", reason),
            400, "INVALID_REQUEST")


def test_authorization_precedes_input_and_replay(client, portfolio_db):
    p = ready(client, portfolio_db, author="g1-approver2")
    checked(review(client, p, key="saved"))
    checked(review(client, p, subject="g1-approver2", key="saved", raw="{bad"), 403, "FORBIDDEN")
    checked(review(client, p, subject="g1-member", raw="{bad"), 400, "INVALID_REQUEST")
    checked(review(client, p, subject="g1-member", key="saved"), 409, "IDEMPOTENCY_KEY_REUSED")
    checked(review(client, p, subject="g1-outsider"), 404, "NOT_FOUND")
    service = client.application.extensions["proposal_service"]
    with pytest.raises(Forbidden):
        service.review(1, p, "g1-approver2", {"verdict": "APPROVE"})
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM memberships WHERE user_id="
                     "(SELECT id FROM users WHERE subject='g1-approver1')")
    checked(review(client, p, key="saved"), 404, "NOT_FOUND")


def test_review_conflicts_and_committed_precedence(client, portfolio_db):
    p = draft(client).get_json()["proposalId"]
    checked(review(client, p, key="not-ready"), 409, "SCENARIO_NOT_READY")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE proposals SET state='COMMITTED' WHERE id=%s", (p,))
    checked(review(client, p), 409, "PROPOSAL_ALREADY_COMMITTED")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE proposals SET legacy=TRUE, author_subject=NULL, state='DRAFT' "
                     "WHERE id=%s", (p,))
    checked(review(client, p, subject="g1-member"), 409, "PROPOSAL_AUTHOR_UNKNOWN")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE proposals SET state='COMMITTED' WHERE id=%s", (p,))
    checked(review(client, p), 409, "PROPOSAL_ALREADY_COMMITTED")


def test_key_owner_exact_bytes_path_and_concurrency(client, portfolio_db):
    p, other = ready(client, portfolio_db), ready(client, portfolio_db)
    barrier = Barrier(2)

    def send(_):
        barrier.wait(timeout=5)
        return checked(review(client.application.test_client(), p, key="same"))

    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(send, range(2)))
    assert replies[0] == replies[1]
    checked(review(client, other, key="same"), 409, "IDEMPOTENCY_KEY_REUSED")
    checked(review(client, p, key="same", raw='{"verdict":"APPROVE"}'),
            409, "IDEMPOTENCY_KEY_REUSED")
    checked(review(client, p, key="same", subject="g1-approver2"),
            409, "IDEMPOTENCY_KEY_REUSED")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM proposal_reviews").fetchone()[0] == 1


def test_review_only_locks_proposal_and_rechecks_state(client, portfolio_db, monkeypatch):
    p = ready(client, portfolio_db)
    def no_portfolio_lock(*args):
        pytest.fail("Review must not acquire the portfolio lock")
    monkeypatch.setattr(ProposalSession, "lock_portfolio", no_portfolio_lock)
    original = ProposalSession.lock_proposal
    def changed_before_lock(session, group, proposal):
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("UPDATE proposals SET state='COMMITTED' WHERE id=%s", (proposal,))
        return original(session, group, proposal)
    monkeypatch.setattr(ProposalSession, "lock_proposal", changed_before_lock)
    checked(review(client, p), 409, "PROPOSAL_ALREADY_COMMITTED")


def test_failed_outcome_rolls_back_verdict_and_key(client, portfolio_db):
    p = ready(client, portfolio_db)
    checked(review(client, p, "REQUEST_CHANGES", "Check risk"))
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("""
            CREATE FUNCTION fail_review_outcome() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'injected outcome failure'; END $$;
            CREATE TRIGGER fail_review_outcome BEFORE UPDATE ON idempotency_outcomes
            FOR EACH ROW EXECUTE FUNCTION fail_review_outcome();
        """)
    checked(review(client, p, key="rolled-back"), 500, "INTERNAL_ERROR")
    assert detail(client, p)["reviewStatus"] == "CHANGES_REQUESTED"
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM idempotency_outcomes").fetchone()[0] == 0
        conn.execute("DROP TRIGGER fail_review_outcome ON idempotency_outcomes")
    checked(review(client, p, key="rolled-back"))
    assert detail(client, p)["reviewStatus"] == "APPROVED"


@pytest.mark.parametrize("body", [b'{"verdict":"APPROVE","reason":" "}',
                                 b'{"verdict":"approve"}', b'{}', b'{bad'])
def test_invalid_approval_and_malformed_input_bind_no_key(client, portfolio_db, body):
    p = ready(client, portfolio_db)
    checked(review(client, p, key="unbound", raw=body), 400, "INVALID_REQUEST")
    checked(review(client, p, key="unbound"))
