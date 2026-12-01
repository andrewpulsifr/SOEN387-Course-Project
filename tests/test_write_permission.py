"""Shared Write upgrade and public authorization outcomes (#48)."""

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
import pytest
from hashlib import sha256
import json

from clearfolio.db.migrate import MIGRATIONS_DIR, migrate
from clearfolio.db.seed import seed
from live_server import live_server, request_json, wait_scenario
from test_portfolio import portfolio_db  # noqa: F401
from test_contract import READY_SCENARIO


@pytest.mark.dod7
def test_write_upgrade_preserves_existing_memberships_and_authored_data(empty_database, tmp_path,
                                                                      monkeypatch):
    old = tmp_path / "before_write"
    old.mkdir()
    for source in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if source.name < "006":
            (old / source.name).write_bytes(source.read_bytes())
    migrate(empty_database, old)
    with monkeypatch.context() as historical:
        historical.setattr("clearfolio.db.seed.SUBJECT_ROLES", (
            ("member", "member"), ("approver1", "approver"),
            ("approver2", "approver"), ("outsider", None)))
        seed(empty_database)
    with psycopg.connect(empty_database) as conn:
        conn.execute("INSERT INTO groups (id,name) VALUES (3,'Existing custom group')")
        conn.execute("INSERT INTO users (subject) VALUES ('custom-writer')")
        conn.execute("INSERT INTO memberships (group_id,user_id,role) "
                     "SELECT 3,id,'member' FROM users WHERE subject='custom-writer'")
        conn.execute("INSERT INTO portfolios (group_id,cash_cents,version) VALUES (3,50000,0)")
    # Populate the actual old schema without running the new revision-aware binary
    # against it. Saved shapes model the responses already published before upgrade.
    trade = {"side": "BUY", "securityId": "B", "quantity": 1}
    proposal = {"proposalId": 1, "groupId": 1, **trade, "state": "DRAFT", "draftVersion": 0,
                "author": "g1-approver1", "scenarios": [], "latestScenario": None,
                "reviews": [], "reviewStatus": "UNREVIEWED"}
    with psycopg.connect(empty_database) as conn:
        conn.execute("INSERT INTO proposals (id, group_id, author_subject, side, security_id, "
                     "quantity, draft_version, state) VALUES (1,1,'g1-approver1','BUY','B',1,0,'COMMITTED')")
        conn.execute("INSERT INTO scenarios (id, group_id, proposal_id, status, portfolio_version, "
                     "inputs, results) VALUES (1,1,1,'READY',0,'{}',%s)",
                     (Jsonb({**READY_SCENARIO, "proposalId": 1, "scenarioId": 1}),))
        conn.execute("INSERT INTO proposal_reviews VALUES (1,'g1-approver2','APPROVE',NULL)")
        conn.execute("INSERT INTO ledger_transactions (group_id, proposal_id, scenario_id, side, "
                     "security_id, quantity, price_cents, amount_cents, portfolio_version) "
                     "VALUES (1,1,1,'BUY','B',1,10000,10000,1)")
        conn.execute("INSERT INTO idempotency_outcomes (group_id, idempotency_key, method, path, "
                     "request_hash, status_code, response_body, subject) "
                     "VALUES (1,'before-upgrade','POST','/groups/1/proposals',%s,201,%s,'g1-approver1')",
                     (sha256(json.dumps(trade).encode()).hexdigest(), Jsonb(proposal)))
    tables = ("users", "groups", "portfolios", "holdings", "proposals", "scenarios",
              "proposal_reviews", "idempotency_outcomes", "ledger_transactions", "outbox")
    def snapshot(conn):
        return {table: conn.execute(sql.SQL(
            "SELECT to_jsonb(t) - 'current_revision' - 'proposal_revision' FROM {} t ORDER BY 1").format(
            sql.Identifier(table))).fetchall() for table in tables}
    with psycopg.connect(empty_database) as conn:
        before = snapshot(conn)
        memberships = conn.execute(
            "SELECT group_id, user_id FROM memberships ORDER BY 1,2").fetchall()
    assert migrate(empty_database) == ["006_shared_write.sql", "007_proposal_revisions.sql"]
    assert migrate(empty_database) == []
    with psycopg.connect(empty_database) as conn:
        assert snapshot(conn) == before
        assert conn.execute("SELECT group_id, user_id FROM memberships ORDER BY 1,2").fetchall() == memberships
        assert conn.execute("SELECT DISTINCT role FROM memberships").fetchall() == [("write",)]
    assert seed(empty_database) is False
    with live_server(empty_database) as origin:
        status, replay = request_json(origin, "/groups/1/proposals", "g1-approver1",
            {"side": "BUY", "securityId": "B", "quantity": 1}, key="before-upgrade")
        assert status == 201 and replay == proposal


@pytest.mark.dod4
@pytest.mark.parametrize("author,reviewer", [("g1-member", "g1-approver1"),
                                            ("g1-approver1", "g1-member")])
def test_either_writer_reviews_but_only_author_applies_and_replays(portfolio_db, author, reviewer):
    with live_server(portfolio_db) as origin:
        status, proposal = request_json(origin, "/groups/1/proposals", author,
            {"side": "BUY", "securityId": "B", "quantity": 1})
        assert status == 201
        p = proposal["proposalId"]
        path = f"/groups/1/proposals/{p}"
        status, admitted = request_json(origin, path + "/scenarios", author, {})
        assert status == 202
        assert wait_scenario(origin, admitted, author)[1]["status"] == "READY"
        status, queue = request_json(origin, "/groups/1/proposals?awaiting=me", reviewer)
        assert status == 200 and [row["proposalId"] for row in queue["proposals"]] == [p]
        assert request_json(origin, path + "/reviews", author, {"verdict": "APPROVE"})[0] == 403
        assert request_json(origin, path, None)[0] == 401
        assert request_json(origin, path, "g2-member")[0] == 404
        status, verdict = request_json(origin, path + "/reviews", reviewer,
            {"verdict": "APPROVE"}, key="review")
        assert status == 200 and verdict["reviewer"] == reviewer
        assert request_json(origin, "/groups/1/proposals?awaiting=me", reviewer)[1] == {"proposals": []}
        terms = {"scenarioId": admitted["scenarioId"], "expectedVersion": 0}
        assert request_json(origin, path + "/commit", reviewer, terms, key="apply")[0] == 403
        status, receipt = request_json(origin, path + "/commit", author, terms, key="apply")
        assert status == 201
        assert request_json(origin, path + "/commit", author, terms, key="apply") == (201, receipt)
        assert request_json(origin, path + "/commit", reviewer, terms, key="apply")[0] == 403
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("DELETE FROM memberships WHERE user_id=(SELECT id FROM users WHERE subject=%s)",
                         (author,))
            conn.execute("DELETE FROM memberships WHERE user_id=(SELECT id FROM users WHERE subject=%s)",
                         (reviewer,))
        assert request_json(origin, path + "/commit", author, terms, key="apply")[0] == 404
        assert request_json(origin, path + "/reviews", reviewer,
                            {"verdict": "APPROVE"}, key="review")[0] == 404
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (1,)
