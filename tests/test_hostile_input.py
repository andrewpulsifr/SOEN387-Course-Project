"""Hostile group requests: Ch. 3 §3.6 errors and Ch. 8 §8.4 verification.

No course hostile-input example applies. D-0029 maps framework failures to
the locked catalog; schema-valid trade failures retain their existing 422.
"""

import json

import psycopg
import pytest
from psycopg import sql

from clearfolio.app import DEFAULT_MAX_CONTENT_LENGTH
from contract import validate_response
from test_app_skeleton import assert_error
from test_commit import prepared
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import TRADE, client, headers  # noqa: F401

pytestmark = pytest.mark.dod8

OPERATIONS = [
    ("get", "/groups/{g}/portfolio"),
    ("post", "/groups/{g}/proposals"),
    ("get", "/groups/{g}/proposals/{p}"),
    ("post", "/groups/{g}/proposals/{p}/scenarios"),
    ("get", "/groups/{g}/scenarios/{s}"),
    ("post", "/groups/{g}/proposals/{p}/commit"),
]
POST_PATHS = [path for method, path in OPERATIONS if method == "post"]
SQL_INPUT = "BUY'); DROP TABLE portfolios; --"


def database_state(url):
    """Compare all application rows, including auth, ledger and key outcomes."""
    with psycopg.connect(url) as conn:
        tables = conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename",
        ).fetchall()
        return {
            table: conn.execute(sql.SQL("SELECT * FROM {} ORDER BY 1").format(
                sql.Identifier(table),
            )).fetchall()
            for (table,) in tables
        }


def checked(response, method, path, status):
    body = assert_error(response, status, "INVALID_REQUEST" if status == 400 else "NOT_FOUND")
    validate_response(method, path, status, body)
    # Exact public text also rules out echoed payloads, paths or exception names.
    assert body == {
        "code": "INVALID_REQUEST" if status == 400 else "NOT_FOUND",
        "message": "The request is invalid." if status == 400 else "Not found.",
    }


@pytest.mark.parametrize("path", POST_PATHS)
@pytest.mark.parametrize("data,content_type", [
    pytest.param('{"broken":', "application/json", id="invalid-json"),
    pytest.param(b'\xff', "application/json", id="invalid-utf8"),
    pytest.param("{}", "text/plain", id="wrong-content-type"),
    pytest.param("{}", None, id="missing-content-type"),
    pytest.param("x" * (DEFAULT_MAX_CONTENT_LENGTH + 1), "application/json", id="oversized"),
    pytest.param("null", "application/json", id="null"),
    pytest.param('{"quantity":' + "9" * 10000 + '}', "application/json", id="huge-json-number"),
    pytest.param(json.dumps({"extra": SQL_INPUT}), "application/json", id="sql-extra-field"),
    pytest.param(json.dumps({"extra": "雪💼"}), "application/json", id="unicode-extra-field"),
    pytest.param("[" * 12000 + "0" + "]" * 12000, "application/json", id="deep-json"),
])
def test_bad_bodies_on_every_group_post(client, portfolio_db, path, data, content_type):
    proposal, _ = prepared(client, group=1)
    before = database_state(portfolio_db)
    response = client.post(
        path.format(g=1, p=proposal), data=data, content_type=content_type,
        headers={**headers("g1-approver1"), "Idempotency-Key": "hostile"},
    )
    checked(response, "post", path, 400)
    assert database_state(portfolio_db) == before


@pytest.mark.parametrize("field,value", [
    ("side", SQL_INPUT), ("side", "買う💼"),
    ("securityId", SQL_INPUT * 2), ("securityId", "雪" * 33),
    ("securityId", "x" * 10000), ("quantity", -1),
    ("quantity", "9" * 10000), ("quantity", SQL_INPUT),
])
def test_hostile_proposal_fields_are_plain_data(client, portfolio_db, field, value):
    before = database_state(portfolio_db)
    response = client.post("/groups/1/proposals", json={**TRADE, field: value}, headers=headers())
    checked(response, "post", "/groups/{g}/proposals", 400)
    assert database_state(portfolio_db) == before


@pytest.mark.parametrize("field,value", [
    ("scenarioId", -1), ("expectedVersion", -1),
    ("scenarioId", "9" * 10000), ("expectedVersion", SQL_INPUT),
])
def test_hostile_commit_fields_leave_key_and_database_unchanged(client, portfolio_db, field, value):
    proposal, scenario = prepared(client, group=1)
    before = database_state(portfolio_db)
    response = client.post(
        f"/groups/1/proposals/{proposal}/commit",
        json={"scenarioId": scenario, "expectedVersion": 0, field: value},
        headers={**headers("g1-approver1"), "Idempotency-Key": "hostile"},
    )
    checked(response, "post", "/groups/{g}/proposals/{p}/commit", 400)
    assert database_state(portfolio_db) == before


@pytest.mark.parametrize("method,path", OPERATIONS)
@pytest.mark.parametrize("invalid_id", ["wrong-type", "1.5", "-1", "雪", "1' OR '1'='1", "9" * 5000],
                         ids=["text", "float", "negative", "unicode", "sql", "huge"])
def test_malformed_path_ids_on_all_operations(client, method, path, invalid_id):
    for name in (name for name in ("g", "p", "s") if "{" + name + "}" in path):
        ids = dict(g=1, p=1, s=1)
        ids[name] = invalid_id
        response = client.open(path.format(**ids), method=method.upper(),
                               headers=headers("g1-approver1"))
        checked(response, method, path, 404)


@pytest.mark.parametrize("method,path", OPERATIONS)
def test_wrong_method_on_every_group_operation(client, method, path):
    # DELETE is unsupported by all six routes, avoiding Flask's automatic OPTIONS.
    response = client.delete(path.format(g=1, p=1, s=1), headers=headers("g1-approver1"))
    checked(response, method, path, 404)
