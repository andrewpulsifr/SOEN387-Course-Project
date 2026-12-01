"""Order public HTTP writes with observable PostgreSQL wait edges."""

from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from live_server import request_json
from test_apply_locking import wait_for_lock
from test_portfolio import portfolio_db  # noqa: F401
from test_revisions import (  # noqa: F401
    BASE, CHANGED, ORIGINAL, analyze, apply, create, edit, history, origin, review,
)


@pytest.mark.parametrize("suffix,subject,body", [
    ("/reviews", "g1-approver1", {"verdict": "APPROVE", "expectedRevision": 1}),
    ("/scenarios", "g1-member", {"expectedRevision": 1}),
])
def test_write_waiting_across_an_edit_rechecks_revision(origin, portfolio_db, suffix, subject, body):
    p = create(origin)
    analyze(origin, p)
    with psycopg.connect(portfolio_db) as winner, ThreadPoolExecutor(max_workers=1) as pool:
        # Simulate an edit paused immediately before commit, using its exact writes.
        winner.execute("SELECT id FROM proposals WHERE id=%s FOR UPDATE", (p,))
        waiter = pool.submit(request_json, origin, f"{BASE}/{p}{suffix}", subject, body, "waiter")
        try:
            wait_for_lock(portfolio_db, winner.info.backend_pid, "FOR UPDATE")
            winner.execute("INSERT INTO proposal_revisions VALUES (%s,2,'SELL','A',1)", (p,))
            winner.execute("UPDATE proposals SET current_revision=2, side='SELL', security_id='A' "
                           "WHERE id=%s", (p,))
        finally:
            winner.commit()
        status, result = waiter.result(timeout=5)
    assert status == 409 and result["code"] == "STALE_REVISION"
    # Retrying that recorded refusal after analysis must not perform the write.
    analyze(origin, p, revision=2)
    assert request_json(origin, f"{BASE}/{p}{suffix}", subject, body, "waiter") == (status, result)
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM proposal_reviews").fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM scenarios").fetchone() == (2,)


@pytest.mark.parametrize("apply_first", [False, True])
def test_edit_and_apply_both_lock_orderings(origin, portfolio_db, apply_first):
    p = create(origin)
    s = analyze(origin, p)
    review(origin, p)
    edit_body = {"expectedRevision": 1, **CHANGED}
    apply_body = {"expectedRevision": 1, "scenarioId": s, "expectedVersion": 0}
    # Queue the first real HTTP command on the proposal, observe its wait, then
    # queue the other command. PostgreSQL's lock queue determines the ordering.
    with psycopg.connect(portfolio_db) as blocker, ThreadPoolExecutor(max_workers=2) as pool:
        blocker.execute("SELECT id FROM proposals WHERE id=%s FOR UPDATE", (p,))
        first = pool.submit(request_json, origin, f"{BASE}/{p}" + ("/commit" if apply_first else "/revisions"),
                            "g1-member", apply_body if apply_first else edit_body, "first")
        try:
            wait_for_lock(portfolio_db, blocker.info.backend_pid, "FOR UPDATE")
            second = pool.submit(request_json, origin, f"{BASE}/{p}" + ("/revisions" if apply_first else "/commit"),
                                 "g1-member", edit_body if apply_first else apply_body, "second")
            # Both requests must be in the lock graph before releasing the blocker.
            wait_for_two_proposal_waiters(portfolio_db)
        finally:
            blocker.commit()
        first_status, _ = first.result(timeout=5)
        second_status, refusal = second.result(timeout=5)
    assert first_status == (201 if apply_first else 200)
    assert second_status == 409
    assert refusal["code"] == ("PROPOSAL_ALREADY_COMMITTED" if apply_first else "STALE_REVISION")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (int(apply_first),)
        assert conn.execute("SELECT cash_cents FROM portfolios WHERE group_id=1").fetchone()[0] >= 0
        assert conn.execute("SELECT count(*) FROM holdings WHERE quantity < 0").fetchone() == (0,)
    assert history(origin, p)["currentRevision"] == (1 if apply_first else 2)


def wait_for_two_proposal_waiters(conninfo):
    import time

    deadline = time.monotonic() + 2
    with psycopg.connect(conninfo, autocommit=True) as observer:
        while time.monotonic() < deadline:
            count = observer.execute(
                "SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() "
                "AND wait_event_type='Lock' AND query ILIKE 'SELECT %% FROM proposals %%FOR UPDATE'",
            ).fetchone()[0]
            if count == 2:
                return
            time.sleep(0.01)
    pytest.fail("Both HTTP commands must wait on the proposal before release")
