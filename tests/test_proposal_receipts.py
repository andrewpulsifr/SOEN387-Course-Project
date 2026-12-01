"""Saved Apply receipts remain readable without executing the command again."""

import psycopg
import pytest

from contract import validate_response
from live_server import live_server, request_json
from test_portfolio import portfolio_db  # noqa: F401
from test_revisions import analyze, apply, call, create, origin, review  # noqa: F401


def test_saved_receipt_survives_reopen_and_portfolio_change(origin, portfolio_db):
    p = create(origin)
    call(origin, p, "/receipt", status=404, code="NOT_FOUND")
    s = analyze(origin, p)
    review(origin, p)
    receipt = apply(origin, p, s, status=201)
    expected = {"receipt": receipt, "scenarioId": s}
    assert call(origin, p, "/receipt", subject="g1-approver1") == expected
    with psycopg.connect(portfolio_db) as conn:
        before = conn.execute("SELECT count(*) FROM idempotency_outcomes").fetchone()
        conn.execute("UPDATE portfolios SET cash_cents=12345, version=2 WHERE group_id=1")
    with live_server(portfolio_db) as reopened:
        assert call(reopened, p, "/receipt") == expected
        for subject, status in ((None, 401), ("g1-outsider", 404), ("g2-member", 404)):
            call(reopened, p, "/receipt", subject=subject, status=status)
        call(reopened, 999999, "/receipt", status=404)
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM idempotency_outcomes").fetchone() == before
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (1,)
        conn.execute("DELETE FROM memberships WHERE user_id="
                     "(SELECT id FROM users WHERE subject='g1-member')")
    call(origin, p, "/receipt", status=404)


def test_historical_missing_outcome_is_not_reconstructed_from_live_holdings(origin, portfolio_db):
    p = create(origin)
    s = analyze(origin, p)
    review(origin, p)
    apply(origin, p, s, status=201)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM idempotency_outcomes WHERE status_code=201")
    call(origin, p, "/receipt", status=404)


def test_receipt_internal_failure_is_json(origin, portfolio_db):
    p = create(origin)
    s = analyze(origin, p)
    review(origin, p)
    apply(origin, p, s, status=201)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("ALTER TABLE ledger_transactions RENAME TO unavailable_ledger")
    call(origin, p, "/receipt", status=500, code="INTERNAL_ERROR")


def test_receipt_database_unavailable_is_json():
    from clearfolio.app import create_app
    from test_db_fixture_unreachable import closed_port
    from test_proposals import headers

    client = create_app({"DATABASE_URL":
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable"}).test_client()
    response = client.get("/groups/1/proposals/1/receipt", headers=headers())
    assert response.status_code == 503
    validate_response("get", "/groups/{g}/proposals/{p}/receipt", 503, response.json)
