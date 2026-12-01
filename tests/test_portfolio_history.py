"""Public current-allocation history: configured fixture, cash and snapshot integrity."""

from fractions import Fraction
from math import sqrt

import psycopg
import pytest
from jsonschema import ValidationError

from clearfolio.app import create_app
from clearfolio.db.seed import seed
from contract import validate_response
from live_server import live_server, request_json
from test_history import EXPECTED, TOL
from test_proposals import headers

PATH = "/groups/{g}/portfolio/history"


def effects(database):
    with psycopg.connect(database) as conn:
        return {table: conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                for table in ("scenarios", "outbox", "ledger_transactions",
                              "idempotency_outcomes")}


@pytest.mark.dod5
@pytest.mark.dod6
@pytest.mark.parametrize("fixture", ["prices-v1", "prices-demo-v2"])
def test_public_history_uses_configured_fixture_cash_and_no_writes(fresh_db, fixture):
    seed(fresh_db)
    before = effects(fresh_db)
    # No worker or provider exists: this read must work entirely locally.
    with live_server(fresh_db, config={"PRICE_FIXTURE": fixture}, analysis=False) as origin:
        status, body = request_json(origin, "/groups/1/portfolio/history", "g1-member")
        assert status == 200
        validate_response("get", PATH, status, body)
        assert body["snapshot"] == {"groupId": 1, "cashCad": "100.00", "version": 0,
                                    "holdings": [{"securityId": "A", "quantity": 1}]}
        assert body["fixtureVersion"] == fixture
        assert body["valuationDate"] == body["dateRange"]["end"]
        assert body["observationCount"] == 60
        points = body["history"]["points"]
        assert points[0]["date"] == body["dateRange"]["start"]
        assert points[-1]["date"] == body["dateRange"]["end"]
        assert points[0]["portfolio"]["growthIndex"] == 100
        assert [p["portfolio"]["rollingVolatility"] for p in points[:20]] == [None] * 20
        if fixture == "prices-demo-v2":
            growth, _, _, rolling = EXPECTED["current"]
        else:
            # Independent oracle: (+1/20, -1/22) repeated 30 times;
            # cash is half the allocation and earns zero.
            growth = float(100 * (Fraction(21, 20) * Fraction(21, 22)) ** 30)
            rolling = float(Fraction(21, 440)) * sqrt(20 / 19)
        assert points[-1]["portfolio"]["growthIndex"] == pytest.approx(growth, abs=TOL, rel=0)
        assert points[-1]["portfolio"]["rollingVolatility"] == pytest.approx(rolling, abs=TOL, rel=0)
        for subject, group, expected in ((None, 1, 401), ("g1-outsider", 1, 404),
                                          ("g2-member", 1, 404), ("g1-member", 999, 404)):
            status, error = request_json(origin, f"/groups/{group}/portfolio/history", subject)
            assert status == expected
            validate_response("get", PATH, status, error)
        status, cash = request_json(origin, "/groups/2/portfolio/history", "g2-member")
        assert status == 200
        validate_response("get", PATH, status, cash)
        assert {p["portfolio"]["growthIndex"] for p in cash["history"]["points"]} == {100}
        assert [p["portfolio"]["rollingVolatility"] for p in cash["history"]["points"][20:]] == [0] * 41
    assert effects(fresh_db) == before


def test_history_keeps_one_database_snapshot_during_a_concurrent_change(fresh_db, monkeypatch):
    """Change cash/version/holdings between the loader's SQL statements."""
    seed(fresh_db)
    from clearfolio.db import portfolio
    original = portfolio.membership_role

    def authorize_then_change(conn, group, subject):
        role = original(conn, group, subject)  # establishes the read snapshot
        with psycopg.connect(fresh_db) as writer:
            writer.execute("UPDATE portfolios SET cash_cents=20000, version=1 WHERE group_id=1")
            writer.execute("DELETE FROM holdings WHERE group_id=1")
        return role

    monkeypatch.setattr("clearfolio.services.portfolio.membership_role", authorize_then_change)
    client = create_app({"DATABASE_URL": fresh_db, "PRICE_FIXTURE": "prices-demo-v2"}).test_client()
    response = client.get("/groups/1/portfolio/history", headers=headers())
    assert response.status_code == 200
    body = response.json
    validate_response("get", PATH, 200, body)
    assert body["snapshot"]["version"] == 0
    assert body["snapshot"]["cashCad"] == "100.00"
    assert body["snapshot"]["holdings"] == [{"securityId": "A", "quantity": 1}]
    assert body["history"]["points"][-1]["portfolio"]["growthIndex"] == pytest.approx(
        EXPECTED["current"][0], abs=TOL, rel=0)
    monkeypatch.setattr("clearfolio.services.portfolio.membership_role", original)
    new = client.get("/groups/1/portfolio/history", headers=headers()).json
    assert new["snapshot"] == {"groupId": 1, "version": 1, "cashCad": "200.00", "holdings": []}
    assert {p["portfolio"]["growthIndex"] for p in new["history"]["points"]} == {100}


def test_history_rechecks_membership_and_reports_infrastructure_errors(fresh_db):
    from test_db_fixture_unreachable import closed_port
    seed(fresh_db)
    client = create_app({"DATABASE_URL": fresh_db}).test_client()
    with psycopg.connect(fresh_db) as conn:
        conn.execute("DELETE FROM memberships WHERE user_id="
                     "(SELECT id FROM users WHERE subject='g1-member')")
    response = client.get("/groups/1/portfolio/history", headers=headers())
    assert response.status_code == 404
    validate_response("get", PATH, 404, response.json)
    with psycopg.connect(fresh_db) as conn:
        conn.execute("ALTER TABLE portfolios RENAME TO unavailable_portfolios")
    response = client.get("/groups/1/portfolio/history", headers=headers("g1-approver1"))
    assert response.status_code == 500
    validate_response("get", PATH, 500, response.json)
    broken = create_app({"DATABASE_URL":
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable"}).test_client()
    response = broken.get("/groups/1/portfolio/history", headers=headers())
    assert response.status_code == 503
    validate_response("get", PATH, 503, response.json)
    response = broken.get("/groups/1/portfolio/history")
    assert response.status_code == 401
    validate_response("get", PATH, 401, response.json)


def test_zero_value_snapshot_remains_readable_without_undefined_weights(fresh_db):
    seed(fresh_db)
    with psycopg.connect(fresh_db) as conn:
        conn.execute("UPDATE portfolios SET cash_cents=0, version=1 WHERE group_id=1")
        conn.execute("DELETE FROM holdings WHERE group_id=1")
    before = effects(fresh_db)
    with live_server(fresh_db, config={"PRICE_FIXTURE": "prices-demo-v2"}, analysis=False) as origin:
        status, body = request_json(origin, "/groups/1/portfolio/history", "g1-member")
        assert status == 200
        validate_response("get", PATH, 200, body)
        assert body["snapshot"] == {"groupId": 1, "version": 1, "cashCad": "0.00", "holdings": []}
        assert body["fixtureVersion"] == "prices-demo-v2"
        assert body["history"] is None
        assert body["unavailableReason"] == "ZERO_PORTFOLIO_VALUE"
        for malformed in (
            {k: v for k, v in body.items() if k != "unavailableReason"},
            {**body, "unavailableReason": "UNKNOWN"},
            {**body, "snapshot": {**body["snapshot"], "cashCad": "100.00"}},
        ):
            with pytest.raises(ValidationError):
                validate_response("get", PATH, 200, malformed)
        assert request_json(origin, "/groups/1/portfolio", "g1-member")[1] == body["snapshot"]
    assert effects(fresh_db) == before
