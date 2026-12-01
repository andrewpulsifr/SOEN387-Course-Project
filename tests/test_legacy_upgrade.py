"""Populated milestone upgrade and live historical reads (issue #33)."""

from hashlib import sha256
import json

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
import pytest

from clearfolio.db.migrate import MIGRATIONS_DIR, migrate
from clearfolio.db.seed import seed
from contract import validate_response
from live_server import live_server, request_json
from test_contract import READY_SCENARIO


@pytest.fixture
def milestone_db(empty_database, tmp_path, monkeypatch):
    # Apply the actual milestone steps, populate them, then run the pending upgrade.
    old = tmp_path / "milestone"
    old.mkdir()
    for name in ("001_core.sql", "002_scenarios_idempotency.sql"):
        (old / name).write_bytes((MIGRATIONS_DIR / name).read_bytes())
    migrate(empty_database, old)
    with monkeypatch.context() as historical:
        historical.setattr("clearfolio.db.seed.SUBJECT_ROLES", (
            ("member", "member"), ("approver1", "approver"),
            ("approver2", "approver"), ("outsider", None)))
        seed(empty_database)
    with psycopg.connect(empty_database) as conn:
        conn.execute("INSERT INTO proposals (id, group_id, side, security_id, quantity, "
                     "state, draft_version) VALUES "
                     "(1,1,'BUY','B',1,'DRAFT',0), (2,1,'SELL','A',1,'COMMITTED',0)")
        conn.execute("ALTER SEQUENCE proposals_id_seq RESTART WITH 3")
        for proposal in (1, 2):
            saved = {k: v for k, v in READY_SCENARIO.items() if k != "scenarioId"}
            saved["proposalId"] = proposal
            conn.execute("INSERT INTO scenarios (id, group_id, proposal_id, status, "
                         "portfolio_version, inputs, results) VALUES (%s,1,%s,'READY',0,%s,%s)",
                         (proposal, proposal, Jsonb({"milestone": True}), Jsonb(saved)))
        conn.execute("ALTER SEQUENCE scenarios_id_seq RESTART WITH 3")
        conn.execute("INSERT INTO ledger_transactions (group_id, proposal_id, scenario_id, "
                     "side, security_id, quantity, price_cents, amount_cents, portfolio_version) "
                     "VALUES (1,2,2,'SELL','A',1,10000,10000,1)")
        conn.execute("UPDATE portfolios SET cash_cents=20000, version=1 WHERE group_id=1")
        conn.execute("DELETE FROM holdings WHERE group_id=1")
        for proposal, status, body in (
            (1, 409, {"code": "STALE_PORTFOLIO", "message": "old refusal", "currentVersion": 1}),
            (2, 201, {"transactionId": 1, "proposalId": 2, "portfolioVersion": 1,
                      "cashCad": "200.00", "holdings": []}),
        ):
            conn.execute("INSERT INTO idempotency_outcomes (group_id, idempotency_key, method, "
                         "path, request_hash, status_code, response_body) "
                         "VALUES (1,%s,'POST',%s,%s,%s,%s)",
                         (f"old-{proposal}", f"/groups/1/proposals/{proposal}/commit",
                          sha256(json.dumps({"scenarioId": proposal,
                                             "expectedVersion": 0}).encode()).hexdigest(),
                          status, Jsonb(body)))
    before = historical_rows(empty_database)
    assert migrate(empty_database) == ["003_owned_records.sql", "004_analysis_outbox.sql",
                                       "005_proposal_reviews.sql", "006_shared_write.sql",
                                       "007_proposal_revisions.sql"]
    assert migrate(empty_database) == []
    return empty_database, before


def historical_rows(url):
    columns = {
        "proposals": "id, group_id, side, security_id, quantity, state, draft_version, created_at",
        "idempotency_outcomes": "id, group_id, idempotency_key, method, path, request_hash, "
                                "status_code, response_body, created_at",
        "scenarios": "id, group_id, proposal_id, status, portfolio_version, inputs, results, created_at",
        "ledger_transactions": "*", "portfolios": "*", "holdings": "*",
    }
    with psycopg.connect(url) as conn:
        return {table: conn.execute(sql.SQL("SELECT {} FROM {} ORDER BY 1").format(
            sql.SQL(fields), sql.Identifier(table))).fetchall()
                for table, fields in columns.items()}


@pytest.mark.dod7
@pytest.mark.dod4
def test_populated_upgrade_preserves_history_and_owned_copy(milestone_db):
    url, before = milestone_db
    assert historical_rows(url) == before
    with psycopg.connect(url) as conn:
        assert conn.execute("SELECT legacy, author_subject FROM proposals ORDER BY id").fetchall() == [
            (True, None), (True, None)]
        assert conn.execute("SELECT legacy, subject FROM idempotency_outcomes ORDER BY id").fetchall() == [
            (True, None), (True, None)]
    with live_server(url) as origin:
        for proposal, state in ((1, "DRAFT"), (2, "COMMITTED")):
            path = f"/groups/1/proposals/{proposal}"
            status, body = request_json(origin, path, "g1-member")
            assert status == 200 and body["author"] is None and body["state"] == state
            validate_response("get", "/groups/{g}/proposals/{p}", status, body)
            status, saved = request_json(origin, f"/groups/1/scenarios/{proposal}", "g1-member")
            assert status == 200
            validate_response("get", "/groups/{g}/scenarios/{s}", status, saved)
            assert saved == {"scenarioId": proposal, **before["scenarios"][proposal - 1][6]}
            assert request_json(origin, path, "g1-outsider")[0] == 404
            assert request_json(origin, f"/groups/1/scenarios/{proposal}", "g1-outsider")[0] == 404
        status, copy = request_json(origin, "/groups/1/proposals", "g1-member",
                                    {"side": "BUY", "securityId": "B", "quantity": 1})
        assert status == 201 and copy["author"] == "g1-member" and copy["proposalId"] == 3
        assert copy["draftVersion"] == 1 and copy["scenarios"] == []
    after = historical_rows(url)
    assert after["proposals"][:2] == before["proposals"]
    assert {k: v for k, v in after.items() if k != "proposals"} == {
        k: v for k, v in before.items() if k != "proposals"}


@pytest.mark.parametrize("table,statement", [
    ("proposal", "INSERT INTO proposals (group_id, side, security_id, quantity, draft_version) "
                 "VALUES (1,'BUY','B',1,0)"),
    ("outcome", "INSERT INTO idempotency_outcomes (group_id, idempotency_key, method, path, "
                "request_hash) VALUES (1,'new','POST','/groups/1/proposals','hash')"),
])
def test_new_records_require_identity(milestone_db, table, statement):
    url, _ = milestone_db
    with psycopg.connect(url) as conn:
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(statement)


@pytest.mark.dod3
@pytest.mark.dod4
@pytest.mark.parametrize("proposal", [1, 2])
@pytest.mark.parametrize("subject", ["g1-member", "g1-approver1"])
@pytest.mark.parametrize("version", [0, 1])
def test_legacy_apply_key_never_discloses_or_changes_old_outcome(
        milestone_db, proposal, subject, version):
    url, before = milestone_db
    with live_server(url) as origin:
        status, body = request_json(origin, f"/groups/1/proposals/{proposal}/commit", subject,
                                    {"scenarioId": proposal, "expectedVersion": version},
                                    key=f"old-{proposal}")
        assert status == 409 and body == {
            "code": "IDEMPOTENCY_KEY_REUSED",
            "message": "The idempotency key was used for a different request."}
        validate_response("post", "/groups/{g}/proposals/{p}/commit", status, body)
    assert historical_rows(url) == before


@pytest.mark.parametrize("subject,proposal,key,status,code", [
    (None, 1, "old-1", 401, "UNAUTHORIZED"),
    ("g1-outsider", 1, "old-1", 404, "NOT_FOUND"),
    ("g2-member", 1, "old-1", 404, "NOT_FOUND"),
    ("g1-member", 999, "old-1", 404, "NOT_FOUND"),
    ("g1-member", 1, "fresh", 409, "PROPOSAL_AUTHOR_UNKNOWN"),
    ("g1-member", 2, "fresh", 409, "PROPOSAL_ALREADY_COMMITTED"),
    ("g1-member", 1, "old-2", 409, "IDEMPOTENCY_KEY_REUSED"),
    ("g1-member", 1, "bad key", 400, "INVALID_REQUEST"),
])
def test_legacy_apply_checks_identity_visibility_and_fresh_command(
        milestone_db, subject, proposal, key, status, code):
    url, _ = milestone_db
    with live_server(url) as origin:
        actual, body = request_json(origin, f"/groups/1/proposals/{proposal}/commit", subject,
                                    {"scenarioId": 1, "expectedVersion": 1}, key=key)
        assert actual == status and body["code"] == code


def test_legacy_draft_cannot_start_new_analysis(milestone_db):
    url, before = milestone_db
    with live_server(url) as origin:
        status, body = request_json(origin, "/groups/1/proposals/1/scenarios", "g1-member", {})
        assert status == 409 and body["code"] == "PROPOSAL_AUTHOR_UNKNOWN"
    assert historical_rows(url) == before
