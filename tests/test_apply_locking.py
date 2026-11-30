"""Observe both lock orders through independent PostgreSQL sessions (#38)."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event
import time

import psycopg
import pytest

from clearfolio.db.proposals import ProposalSession
from test_analysis_worker import worker
from test_commit import checked, commit, prepared
from test_portfolio import portfolio_db  # noqa: F401
from test_price_provider import live_provider
from test_proposals import client, headers  # noqa: F401
from test_scenarios import request_scenario


def wait_for_lock(conninfo, blocker, query):
    """A PostgreSQL wait edge, not a scheduling delay, establishes the order."""
    deadline = time.monotonic() + 2
    with psycopg.connect(conninfo, autocommit=True) as observer:
        while time.monotonic() < deadline:
            row = observer.execute(
                "SELECT pid FROM pg_stat_activity WHERE datname=current_database() "
                "AND %s=ANY(pg_blocking_pids(pid)) AND query ILIKE %s",
                (blocker, "%" + query + "%"),
            ).fetchone()
            if row:
                assert row[0] != blocker
                return
            time.sleep(0.01)
    pytest.fail(f"No independent session waited on {query}")


def hold_write(monkeypatch, name, entered, release, pids):
    original = getattr(ProposalSession, name)

    def held(session, *args):
        pids.append(session.conn.info.backend_pid)
        entered.set()
        assert release.wait(5), "Lock owner was not released"
        return original(session, *args)

    monkeypatch.setattr(ProposalSession, name, held)


@pytest.mark.parametrize("apply_first", [False, True])
def test_review_and_apply_have_both_ordered_outcomes(client, portfolio_db, monkeypatch, apply_first):
    p, s = prepared(client)
    entered, release = Event(), Event()
    pids = []
    hold_write(monkeypatch, "record_trade" if apply_first else "save_review", entered, release, pids)

    def apply():
        return commit(client.application.test_client(), p, s)

    def changes():
        return client.application.test_client().post(f"/groups/2/proposals/{p}/reviews",
                    headers=headers("g2-approver2"),
                    json={"verdict": "REQUEST_CHANGES", "reason": "Check risk"})

    with ThreadPoolExecutor(max_workers=2) as pool:
        winner = pool.submit(apply if apply_first else changes)
        assert entered.wait(3)
        waiter = pool.submit(changes if apply_first else apply)
        try:
            wait_for_lock(portfolio_db, pids[0], "FOR UPDATE")
            assert not waiter.done()
        finally:
            release.set()
        first, second = winner.result(timeout=5), waiter.result(timeout=5)
    assert first.status_code == (201 if apply_first else 200)
    assert second.status_code == 409
    assert second.get_json()["code"] == ("PROPOSAL_ALREADY_COMMITTED" if apply_first
                                          else "CHANGES_REQUESTED")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone()[0] == int(apply_first)
        assert conn.execute("SELECT verdict FROM proposal_reviews WHERE reviewer='g2-approver2'").fetchall() == (
            [] if apply_first else [("REQUEST_CHANGES",)])


@pytest.mark.parametrize("apply_first", [False, True])
def test_capture_intent_share_lock_and_apply_both_orders(client, portfolio_db, monkeypatch, apply_first):
    p, s = prepared(client)
    accepted = request_scenario(client, p, group=2, subject="g2-member").get_json()
    pending = accepted["scenarioId"]
    entered, release, captured = Event(), Event(), Event()
    pids = []
    with live_provider() as url:
        runner = worker(portfolio_db, url)
        if apply_first:
            hold_write(monkeypatch, "record_trade", entered, release, pids)
        else:
            connect = runner.repository.connect

            @contextmanager
            def hold_intent_transaction():
                with connect() as conn:
                    yield conn
                    # Only save_intent writes this column; mark_running and claim
                    # pass through without a pause. FOR SHARE is still held here.
                    intent = conn.execute("SELECT capture_intent FROM scenarios WHERE id=%s",
                                          (pending,)).fetchone()["capture_intent"]
                    if intent is not None:
                        pids.append(conn.info.backend_pid)
                        entered.set()
                        assert release.wait(5)

            monkeypatch.setattr(runner.repository, "connect", hold_intent_transaction)
            capture = runner.provider.capture

            def capture_after_apply(scenario):
                assert captured.wait(5), "Apply must finish before publication"
                return capture(scenario)

            monkeypatch.setattr(runner.provider, "capture", capture_after_apply)

        # For Apply-first, pause the worker after snapshot so it must reach the
        # share lock after Apply has its proposal lock, without an early draft exit.
        fetched, fetch_release = Event(), Event()
        snapshot = runner.provider.snapshot

        def fetched_snapshot(scenario):
            result = snapshot(scenario)
            fetched.set()
            assert fetch_release.wait(5)
            return result

        monkeypatch.setattr(runner.provider, "snapshot", fetched_snapshot)
        with ThreadPoolExecutor(max_workers=2) as pool:
            work = pool.submit(runner.run_once)
            assert fetched.wait(3)
            if not apply_first:
                fetch_release.set()
                assert entered.wait(3)
            trade = pool.submit(commit, client.application.test_client(), p, s)
            if apply_first:
                assert entered.wait(3)
                fetch_release.set()
            try:
                wait_for_lock(portfolio_db, pids[0], "FOR SHARE" if apply_first else "FOR UPDATE")
            finally:
                release.set()
                fetch_release.set()
            checked(trade.result(timeout=5), 201)
            captured.set()
            assert work.result(timeout=5)
        if apply_first:
            # The first attempt schedules compensation; the next confirms void.
            assert runner.run_once()
        with psycopg.connect(portfolio_db) as conn:
            status, intent, result = conn.execute(
                "SELECT status, capture_intent, results FROM scenarios WHERE id=%s", (pending,),
            ).fetchone()
            assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone()[0] == 1
        if apply_first:
            assert (status, intent, result) == ("FAILED", None, None)
        else:
            assert status == "READY" and result == intent["result"]
