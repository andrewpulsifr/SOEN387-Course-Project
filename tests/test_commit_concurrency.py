"""Portfolio locking and whole-transaction deadlock retry (ticket #15)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
import time

import psycopg
from psycopg import sql
import pytest

from clearfolio.db.proposals import ProposalSession
from test_commit import checked, commit, prepared, stored_state
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client  # noqa: F401


@pytest.mark.dod1
@pytest.mark.parametrize("same_proposal", [False, True])
def test_waiter_reloads_proposal_and_version_after_portfolio_lock(
    client, portfolio_db, monkeypatch, same_proposal,
):
    first = prepared(client)
    second = first if same_proposal else prepared(client)
    entered, release = Event(), Event()
    original = ProposalSession.record_trade
    blocker = []

    def hold_first(session, *args):
        if not entered.is_set():
            blocker.append(session.conn.info.backend_pid)
            entered.set()
            assert release.wait(5), "Test did not release the portfolio owner"
        return original(session, *args)

    monkeypatch.setattr(ProposalSession, "record_trade", hold_first)
    with ThreadPoolExecutor(max_workers=2) as pool:
        winner = pool.submit(commit, client.application.test_client(), *first, key="first")
        assert entered.wait(3)
        waiter = pool.submit(commit, client.application.test_client(), *second, key="second")
        try:
            deadline = time.monotonic() + 3
            with psycopg.connect(portfolio_db, autocommit=True) as conn:
                while time.monotonic() < deadline:
                    waiting = conn.execute(
                        "SELECT 1 FROM pg_stat_activity WHERE datname = current_database() "
                        "AND %s = ANY(pg_blocking_pids(pid)) AND query ILIKE '%%FOR UPDATE%%'",
                        (blocker[0],),
                    ).fetchone()
                    if waiting:
                        break
                    time.sleep(0.01)
            assert waiting, "Second commit did not wait on the portfolio FOR UPDATE"
            assert not waiter.done()
        finally:
            release.set()
        checked(winner.result(timeout=5), 201)
        code = "PROPOSAL_ALREADY_COMMITTED" if same_proposal else "STALE_PORTFOLIO"
        body = checked(waiter.result(timeout=5), 409, code)
        if not same_proposal:
            assert body["currentVersion"] == 1
    state = stored_state(portfolio_db)
    assert len(state["ledger_transactions"]) == 1
    assert len(state["idempotency_outcomes"]) == 2


def inject_abort(conninfo, failures, code):
    """Abort after every command write; sequence counts survive rollback."""
    with psycopg.connect(conninfo) as conn:
        conn.execute("CREATE SEQUENCE abort_attempts")
        conn.execute(sql.SQL("""
            CREATE FUNCTION abort_outcome() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF current_setting('transaction_isolation') <> 'read committed' THEN
                    RAISE EXCEPTION 'wrong isolation';
                END IF;
                IF NOT EXISTS (SELECT 1 FROM ledger_transactions WHERE group_id = NEW.group_id)
                    OR NOT EXISTS (SELECT 1 FROM portfolios
                                   WHERE group_id = NEW.group_id AND version = 1)
                    OR NOT EXISTS (SELECT 1 FROM proposals
                                   WHERE group_id = NEW.group_id AND state = 'COMMITTED') THEN
                    RAISE EXCEPTION 'missing command writes';
                END IF;
                IF nextval('abort_attempts') <= {failures} THEN
                    RAISE EXCEPTION 'injected transaction abort' USING ERRCODE = {code};
                END IF;
                RETURN NEW;
            END $$;
            CREATE TRIGGER abort_outcome AFTER UPDATE ON idempotency_outcomes
            FOR EACH ROW EXECUTE FUNCTION abort_outcome();
        """).format(failures=sql.Literal(failures), code=sql.Literal(code)))


def attempts(conninfo):
    with psycopg.connect(conninfo) as conn:
        return conn.execute("SELECT last_value FROM abort_attempts").fetchone()[0]


@pytest.mark.dod1
@pytest.mark.parametrize("failures", [1, 2, 3])
def test_deadlock_retries_whole_commit_up_to_three_attempts(client, portfolio_db, failures):
    proposal, scenario = prepared(client)
    before = stored_state(portfolio_db)
    inject_abort(portfolio_db, failures, "40P01")
    response = commit(client, proposal, scenario)
    assert attempts(portfolio_db) == min(failures + 1, 3)
    if failures == 3:
        checked(response, 503, "SERVICE_UNAVAILABLE")
        assert stored_state(portfolio_db) == before  # Includes the unbound key.
        checked(commit(client, proposal, scenario), 201)  # Same key can now succeed.
        assert attempts(portfolio_db) == 4
    else:
        checked(response, 201)
    state = stored_state(portfolio_db)
    assert len(state["ledger_transactions"]) == len(state["idempotency_outcomes"]) == 1
    assert state["holdings"][-1] == (2, "C", 8)
    assert state["portfolios"][-1][1:3] == (2000, 1)


@pytest.mark.dod1
@pytest.mark.parametrize("code,status", [("40001", 503), ("08006", 503), ("23514", 500)])
def test_other_database_errors_are_not_retried(client, portfolio_db, code, status):
    proposal, scenario = prepared(client)
    before = stored_state(portfolio_db)
    inject_abort(portfolio_db, 1, code)
    checked(commit(client, proposal, scenario), status,
            "SERVICE_UNAVAILABLE" if status == 503 else "INTERNAL_ERROR")
    assert attempts(portfolio_db) == 1
    assert stored_state(portfolio_db) == before
    checked(commit(client, proposal, scenario), 201)
