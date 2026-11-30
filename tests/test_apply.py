"""Author Apply gates, precedence and durable outcomes (#38)."""

import psycopg
import pytest

from test_commit import checked, commit, stored_state
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client, draft, headers  # noqa: F401
from test_scenarios import ready


def analyzed(client, author="g2-member"):
    p = draft(client, {"side": "BUY", "securityId": "C", "quantity": 8}, author, 2)
    proposal = p.get_json()["proposalId"]
    accepted, _ = ready(client, proposal, 2, author)
    return proposal, accepted["scenarioId"]


def verdict(client, proposal, value="APPROVE", reviewer="g2-approver1", key=None):
    return client.post(f"/groups/2/proposals/{proposal}/reviews",
                       headers={**headers(reviewer), **({"Idempotency-Key": key} if key else {})},
                       json={"verdict": value, **({"reason": "Check risk"}
                                                if value == "REQUEST_CHANGES" else {})})


@pytest.mark.parametrize("subject", ["g2-approver1", "g2-approver2"])
def test_non_author_refusal_precedes_input_and_saved_replay(client, portfolio_db, subject):
    p, s = analyzed(client)
    assert verdict(client, p).status_code == 200
    receipt = checked(commit(client, p, s, subject="g2-member"), 201)
    before = stored_state(portfolio_db)
    for raw, key in (("{bad", "bad key"), ('{}', "commit-1")):
        checked(client.post(f"/groups/2/proposals/{p}/commit", headers={
            **headers(subject), "Idempotency-Key": key}, data=raw,
            content_type="application/json"), 403, "FORBIDDEN")
    assert checked(commit(client, p, s, subject="g2-member"), 201) == receipt
    assert stored_state(portfolio_db) == before


def test_changes_then_approval_then_version_gates_and_saved_conflict(client, portfolio_db):
    p, s = analyzed(client)
    checked(commit(client, p, s, subject="g2-member"), 409, "APPROVAL_REQUIRED")
    assert verdict(client, p).status_code == 200
    assert verdict(client, p, "REQUEST_CHANGES", "g2-approver2").status_code == 200
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version=7 WHERE group_id=2")
    blocked = checked(commit(client, p, s, subject="g2-member", key="blocked"),
                      409, "CHANGES_REQUESTED")
    assert verdict(client, p, reviewer="g2-approver2").status_code == 200
    assert checked(commit(client, p, s, subject="g2-member", key="blocked"), 409) == blocked
    stale = checked(commit(client, p, s, subject="g2-member", key="stale"),
                    409, "STALE_PORTFOLIO")
    assert stale["currentVersion"] == 7
    fresh, _ = ready(client, p, 2, "g2-member")
    checked(commit(client, p, fresh["scenarioId"], version=7, subject="g2-member", key="fresh"), 201)


def test_delayed_review_replay_after_apply_preserves_reviews_and_ledger(client, portfolio_db):
    p, s = analyzed(client)
    approval = verdict(client, p, key="approval")
    assert approval.status_code == 200
    checked(commit(client, p, s, subject="g2-member"), 201)
    before = stored_state(portfolio_db)
    assert verdict(client, p, key="approval").data == approval.data
    fresh = verdict(client, p)
    assert fresh.status_code == 409 and fresh.get_json()["code"] == "PROPOSAL_ALREADY_COMMITTED"
    assert stored_state(portfolio_db) == before


def test_current_author_membership_and_hidden_target_precede_input(client, portfolio_db):
    p, s = analyzed(client, author="g2-approver1")
    assert verdict(client, p, reviewer="g2-approver2").status_code == 200
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE memberships SET role='member' WHERE user_id="
                     "(SELECT id FROM users WHERE subject='g2-approver1')")
    checked(commit(client, p, s, subject="g2-approver1"), 201)
    before = stored_state(portfolio_db)
    for group, subject in ((1, "g1-member"), (2, "g1-member")):
        checked(client.post(f"/groups/{group}/proposals/{p}/commit",
                            headers=headers(subject), data="{bad",
                            content_type="application/json"), 404, "NOT_FOUND")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM memberships WHERE user_id="
                     "(SELECT id FROM users WHERE subject='g2-approver1')")
    checked(commit(client, p, s, subject="g2-approver1"), 404, "NOT_FOUND")
    assert stored_state(portfolio_db) == before
