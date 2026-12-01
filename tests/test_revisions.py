"""Revision commands and retained evidence at the real HTTP/PostgreSQL boundary."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest

from contract import validate_response
from live_server import live_server, request_json, wait_scenario
from test_portfolio import portfolio_db  # noqa: F401

BASE = "/groups/1/proposals"
TEMPLATE = "/groups/{g}/proposals/{p}"
ORIGINAL = {"side": "BUY", "securityId": "B", "quantity": 1}
CHANGED = {"side": "SELL", "securityId": "A", "quantity": 1}


@pytest.fixture
def origin(portfolio_db):
    with live_server(portfolio_db) as url:
        yield url


def call(origin, proposal=None, suffix="", body=None, *, subject="g1-member", key=None,
         status=200, code=None):
    path = BASE + (f"/{proposal}" if proposal is not None else "") + suffix
    method = "post" if body is not None else "get"
    actual, result = request_json(origin, path, subject, body, key)
    assert actual == status, result
    validate_response(method, (TEMPLATE if proposal is not None else "/groups/{g}/proposals")
                      + suffix.split("?")[0], actual, result)
    if code:
        assert result["code"] == code
    return result


def create(origin):
    return call(origin, body=ORIGINAL, status=201)["proposalId"]


def edit(origin, proposal, revision=1, terms=CHANGED, **kwargs):
    return call(origin, proposal, "/revisions", {"expectedRevision": revision, **terms}, **kwargs)


def history(origin, proposal):
    return call(origin, proposal, "/revisions")


def analyze(origin, proposal, revision=1, **kwargs):
    admitted = call(origin, proposal, "/scenarios", {"expectedRevision": revision},
                    status=202, **kwargs)
    status, result = wait_scenario(origin, admitted)
    assert status == 200 and result["status"] == "READY", result
    validate_response("get", "/groups/{g}/scenarios/{s}", status, result)
    return admitted["scenarioId"]


def review(origin, proposal, revision=1, verdict="APPROVE", **kwargs):
    return call(origin, proposal, "/reviews", {
        "expectedRevision": revision, "verdict": verdict,
        **({"reason": "Revisit quantity"} if verdict == "REQUEST_CHANGES" else {}),
    }, subject=kwargs.pop("subject", "g1-approver1"), **kwargs)


def apply(origin, proposal, scenario, revision=1, version=0, key="apply", **kwargs):
    return call(origin, proposal, "/commit", {"expectedRevision": revision,
        "scenarioId": scenario, "expectedVersion": version}, key=key, **kwargs)


def test_same_identity_noop_and_retained_terms_evidence_and_draft_version(origin, portfolio_db):
    p = create(origin)
    s = analyze(origin, p)
    review(origin, p)
    assert edit(origin, p, terms=ORIGINAL)["revision"] == 1
    assert history(origin, p)["proposal"]["reviewStatus"] == "APPROVED"
    saved = edit(origin, p, key="edit")
    assert saved == {"proposalId": p, "revision": 2, **CHANGED}
    detail = history(origin, p)
    assert detail["proposal"]["draftVersion"] == 0
    assert detail["proposal"]["reviewStatus"] == "UNREVIEWED"
    assert detail["currentRevision"] == 2
    old, current = detail["revisions"]
    assert {k: old[k] for k in ORIGINAL} == ORIGINAL
    assert old["scenarios"][0]["scenarioId"] == s and old["reviews"][0]["verdict"] == "APPROVE"
    assert current == {"revision": 2, **CHANGED, "scenarios": [], "reviews": []}
    assert edit(origin, p, key="edit") == saved
    edit(origin, p, revision=2, terms=ORIGINAL, key="edit", status=409, code="IDEMPOTENCY_KEY_REUSED")
    assert history(origin, p) == detail
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (0,)


@pytest.mark.parametrize("suffix,body", [
    ("/scenarios", {}), ("/reviews", {"verdict": "APPROVE"}),
    ("/commit", {"scenarioId": 1, "expectedVersion": 0}),
])
def test_edited_terms_refuse_revision_unaware_and_stale_new_commands(origin, suffix, body):
    p = create(origin)
    analyze(origin, p)
    edit(origin, p)
    subject = "g1-approver1" if suffix == "/reviews" else "g1-member"
    call(origin, p, suffix, body, subject=subject, key="unaware",
         status=409, code="REVISION_REQUIRED")
    call(origin, p, suffix, {**body, "expectedRevision": 1}, subject=subject,
         key="stale", status=409, code="STALE_REVISION")
    assert history(origin, p)["currentRevision"] == 2


def test_requests_survive_edits_same_reviewer_clears_and_approval_survives_refresh(origin, portfolio_db):
    p = create(origin)
    old = analyze(origin, p)
    review(origin, p, verdict="REQUEST_CHANGES", key="request")
    edit(origin, p)
    apply(origin, p, old, revision=2, status=409, code="CHANGES_REQUESTED")
    review(origin, p, revision=2, status=409, code="SCENARIO_NOT_READY")
    current = analyze(origin, p, revision=2)
    review(origin, p, revision=2, subject="g1-approver2")
    apply(origin, p, current, revision=2, key="other-approved", status=409, code="CHANGES_REQUESTED")
    review(origin, p, revision=2)
    # A replay must not restore the older request or add another history event.
    review(origin, p, verdict="REQUEST_CHANGES", key="request")
    assert history(origin, p)["proposal"]["reviewStatus"] == "APPROVED"
    apply(origin, p, old, revision=2, key="old-scenario", status=409, code="SCENARIO_MISMATCH")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version=1 WHERE group_id=1")
    apply(origin, p, current, revision=2, version=1, key="stale", status=409, code="STALE_SCENARIO")
    fresh = analyze(origin, p, revision=2)
    assert history(origin, p)["proposal"]["reviewStatus"] == "APPROVED"
    receipt = apply(origin, p, fresh, revision=2, version=1, key="fresh", status=201)
    assert apply(origin, p, fresh, revision=2, version=1, key="fresh", status=201) == receipt
    edit(origin, p, revision=2, terms=ORIGINAL, status=409, code="PROPOSAL_ALREADY_COMMITTED")
    detail = history(origin, p)
    assert detail["proposal"]["state"] == "COMMITTED" and len(detail["revisions"]) == 2
    assert [r["verdict"] for r in detail["revisions"][0]["reviews"]] == ["REQUEST_CHANGES"]
    assert len(detail["revisions"][1]["reviews"]) == 2
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (1,)
        assert conn.execute("SELECT count(*) FROM holdings WHERE quantity < 0").fetchone() == (0,)


def test_queue_uses_current_revision_latest_verdict_and_any_ready(origin, portfolio_db):
    p = create(origin)
    analyze(origin, p)
    review(origin, p)
    assert call(origin, suffix="?awaiting=me", subject="g1-approver1")["proposals"] == []
    edit(origin, p)
    assert call(origin, suffix="?awaiting=me", subject="g1-approver1")["proposals"] == []
    analyze(origin, p, revision=2)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("INSERT INTO scenarios (group_id, proposal_id, proposal_revision, status, "
                     "portfolio_version, inputs) VALUES (1,%s,2,'FAILED',0,'{}')", (p,))
    assert [r["proposalId"] for r in call(origin, suffix="?awaiting=me",
                                        subject="g1-approver1")["proposals"]] == [p]
    review(origin, p, revision=2, verdict="REQUEST_CHANGES")
    assert len(call(origin, suffix="?awaiting=me", subject="g1-approver1")["proposals"]) == 1
    review(origin, p, revision=2)
    assert call(origin, suffix="?awaiting=me", subject="g1-approver1")["proposals"] == []
    assert len(history(origin, p)["revisions"][1]["reviews"]) == 2


def test_fresh_current_analysis_cannot_reuse_previous_revision_approval(origin):
    p = create(origin)
    analyze(origin, p)
    review(origin, p, key="old-approval")
    edit(origin, p)
    current = analyze(origin, p, revision=2)
    apply(origin, p, current, revision=2, key="old-approval-gate", status=409, code="APPROVAL_REQUIRED")
    review(origin, p, key="old-approval")  # exact replay still cannot approve revision 2
    apply(origin, p, current, revision=2, key="after-replay", status=409, code="APPROVAL_REQUIRED")
    review(origin, p, revision=2)
    apply(origin, p, current, revision=2, key="current-approved", status=201)


def test_late_worker_uses_original_revision_terms_without_opening_current_review(portfolio_db):
    from test_scenarios import process_analysis

    with live_server(portfolio_db, analysis=False) as url:
        p = create(url)
        admitted = call(url, p, "/scenarios", {"expectedRevision": 1}, status=202, key="job")
        edit(url, p)
        process_analysis(portfolio_db)
        status, result = wait_scenario(url, admitted)
        assert status == 200 and result["status"] == "READY"
        assert result["proposed"]["cashCad"] == "0.00"  # original BUY B, not new SELL A
        with psycopg.connect(portfolio_db) as conn:
            revision, inputs = conn.execute("SELECT proposal_revision, inputs FROM scenarios").fetchone()
            assert revision == inputs["proposalRevision"] == 1
            assert {k: inputs[k] for k in ORIGINAL} == ORIGINAL
            assert conn.execute("SELECT status FROM outbox").fetchone() == ("done",)
        review(url, p, revision=2, status=409, code="SCENARIO_NOT_READY")
        assert call(url, suffix="?awaiting=me", subject="g1-approver1")["proposals"] == []
        replay = call(url, p, "/scenarios", {"expectedRevision": 1}, status=202, key="job")
        assert replay == admitted
        assert history(url, p)["revisions"][0]["scenarios"][0]["status"] == "READY"


def test_simultaneous_edits_from_same_revision_have_one_stale_conflict(origin, portfolio_db):
    p = create(origin)
    barrier = Barrier(2)

    def send(terms):
        barrier.wait(timeout=5)
        return request_json(origin, f"{BASE}/{p}/revisions", "g1-member",
                            {"expectedRevision": 1, **terms})

    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(send, [CHANGED, {**ORIGINAL, "quantity": 2}]))
    assert sorted(status for status, _ in replies) == [200, 409]
    assert next(body for status, body in replies if status == 409)["code"] == "STALE_REVISION"
    assert len(history(origin, p)["revisions"]) == 2


@pytest.mark.parametrize("subject,status,code", [
    ("g1-approver1", 403, "FORBIDDEN"), ("g1-outsider", 404, "NOT_FOUND"),
    ("g2-member", 404, "NOT_FOUND"), (None, 401, "UNAUTHORIZED"),
])
def test_edit_authorization_precedes_malformed_input(origin, subject, status, code):
    p = create(origin)
    call(origin, p, "/revisions", b"{bad", subject=subject, key="bad key", status=status, code=code)
    assert request_json(origin, f"{BASE}/{p}/revisions", "g2-member")[0] == 404


@pytest.mark.parametrize("body,status,code", [
    ({**CHANGED}, 400, "INVALID_REQUEST"),
    ({**CHANGED, "expectedRevision": 0}, 400, "INVALID_REQUEST"),
    ({**CHANGED, "expectedRevision": True}, 400, "INVALID_REQUEST"),
    ({**CHANGED, "expectedRevision": 1, "quantity": 0}, 400, "INVALID_REQUEST"),
    ({**CHANGED, "expectedRevision": 1, "securityId": "ZZZ"}, 422, "INVALID_TRADE"),
    ({**CHANGED, "expectedRevision": 1, "quantity": 2**63}, 422, "INVALID_TRADE"),
])
def test_invalid_edit_never_binds_key_or_changes_terms(origin, body, status, code):
    p = create(origin)
    call(origin, p, "/revisions", body, key="valid-later", status=status, code=code)
    assert edit(origin, p, key="valid-later")["revision"] == 2


def test_edit_replay_rechecks_current_authorization_and_does_not_revert_later_terms(origin, portfolio_db):
    p = create(origin)
    saved = edit(origin, p, key="first")
    edit(origin, p, revision=2, terms=ORIGINAL)
    assert edit(origin, p, key="first") == saved
    assert history(origin, p)["currentRevision"] == 3
    edit(origin, p, subject="g1-approver1", key="first", status=403, code="FORBIDDEN")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM memberships WHERE user_id="
                     "(SELECT id FROM users WHERE subject='g1-member')")
    edit(origin, p, key="first", status=404, code="NOT_FOUND")


def test_legacy_commands_replay_after_edit_but_fresh_legacy_writes_refuse(origin):
    p = create(origin)
    accepted = call(origin, p, "/scenarios", {}, key="old-analysis", status=202)
    assert wait_scenario(origin, accepted)[1]["status"] == "READY"
    old_review = call(origin, p, "/reviews", {"verdict": "APPROVE"},
                      subject="g1-approver1", key="old-review")
    edit(origin, p)
    assert call(origin, p, "/scenarios", {}, key="old-analysis", status=202) == accepted
    assert call(origin, p, "/reviews", {"verdict": "APPROVE"}, subject="g1-approver1",
                key="old-review") == old_review
    assert history(origin, p)["proposal"]["reviewStatus"] == "UNREVIEWED"
    assert len(history(origin, p)["revisions"][0]["reviews"]) == 1


def test_edit_outcome_failure_rolls_back_terms_revision_and_key(origin, portfolio_db):
    p = create(origin)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("ALTER TABLE idempotency_outcomes ADD CHECK (status_code <> 200) NOT VALID")
    call(origin, p, "/revisions", {"expectedRevision": 1, **CHANGED}, key="rollback", status=500,
         code="INTERNAL_ERROR")
    assert history(origin, p)["currentRevision"] == 1
    assert len(history(origin, p)["revisions"]) == 1
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM idempotency_outcomes").fetchone() == (0,)


@pytest.mark.parametrize("changed", [{"securityId": "ZZZ"}, {"quantity": 2**63}])
def test_changed_revision_key_precedes_trade_eligibility(origin, changed):
    p = create(origin)
    edit(origin, p, key="bound-edit")
    call(origin, p, "/revisions", {"expectedRevision": 1, **CHANGED, **changed},
         key="bound-edit", status=409, code="IDEMPOTENCY_KEY_REUSED")
    assert history(origin, p)["currentRevision"] == 2


def test_revision_read_and_write_infrastructure_errors_use_json():
    # A refused local port supplies deterministic 503 evidence, without stopping db.
    from clearfolio.app import create_app
    from test_db_fixture_unreachable import closed_port
    from test_proposals import headers

    unavailable = create_app({"DATABASE_URL":
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable"}).test_client()
    for method in ("get", "post"):
        response = getattr(unavailable, method)(BASE + "/1/revisions", headers=headers())
        assert response.status_code == 503
        validate_response(method, TEMPLATE + "/revisions", 503, response.json)


def test_revision_read_internal_failure_uses_json(origin, portfolio_db):
    p = create(origin)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("ALTER TABLE proposal_revisions RENAME TO unavailable_revisions")
    call(origin, p, "/revisions", status=500, code="INTERNAL_ERROR")
