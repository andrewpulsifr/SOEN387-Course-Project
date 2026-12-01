"""Upgrade a populated pre-revision database and read it across API restarts."""

from hashlib import sha256
import json

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
import pytest

from clearfolio.db.migrate import MIGRATIONS_DIR, migrate
from clearfolio.db.seed import seed
from live_server import live_server, request_json
from test_contract import READY_SCENARIO


@pytest.mark.dod7
def test_populated_revision_upgrade_preserves_ids_inputs_reviews_outcomes_and_restart(empty_database, tmp_path):
    old = tmp_path / "before_revisions"
    old.mkdir()
    for source in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if source.name < "007":
            (old / source.name).write_bytes(source.read_bytes())
    migrate(empty_database, old)
    seed(empty_database)
    response = {"proposalId": 1, "reviewer": "g1-approver1", "verdict": "APPROVE", "reason": None}
    saved = {**READY_SCENARIO, "scenarioId": 1, "proposalId": 1}
    with psycopg.connect(empty_database) as conn:
        conn.execute("INSERT INTO proposals (id,group_id,side,security_id,quantity,draft_version,author_subject) "
                     "VALUES (1,1,'BUY','B',1,7,'g1-member'), (2,1,'SELL','A',1,2,'g1-member')")
        conn.execute("INSERT INTO proposals (id,group_id,side,security_id,quantity,draft_version,legacy) "
                     "VALUES (3,1,'BUY','B',1,0,TRUE)")
        conn.execute("UPDATE proposals SET state='COMMITTED' WHERE id=2")
        conn.execute("INSERT INTO scenarios (id,group_id,proposal_id,status,portfolio_version,inputs,results) "
                     "VALUES (1,1,1,'READY',7,%s,%s), (2,1,2,'READY',2,%s,%s)",
                     (Jsonb({"old": "immutable inputs"}), Jsonb(saved), Jsonb({"old": "ledger inputs"}),
                      Jsonb({**saved, "scenarioId": 2, "proposalId": 2})))
        conn.execute("INSERT INTO proposal_reviews VALUES (1,'g1-approver1','APPROVE',NULL)")
        conn.execute("INSERT INTO ledger_transactions (id,group_id,proposal_id,scenario_id,side,security_id,"
                     "quantity,price_cents,amount_cents,portfolio_version) VALUES (9,1,2,2,'SELL','A',1,10000,10000,3)")
        conn.execute("INSERT INTO idempotency_outcomes (group_id,idempotency_key,method,path,request_hash,"
                     "status_code,response_body,subject) VALUES (1,'old-review','POST',"
                     "'/groups/1/proposals/1/reviews',%s,200,%s,'g1-approver1')",
                     (sha256(json.dumps({"verdict": "APPROVE"}).encode()).hexdigest(), Jsonb(response)))
        before = historical_snapshot(conn)
    assert migrate(empty_database) == ["007_proposal_revisions.sql"]
    assert migrate(empty_database) == []
    with psycopg.connect(empty_database) as conn:
        assert historical_snapshot(conn) == before
        assert conn.execute("SELECT proposal_id,revision,side,security_id,quantity FROM proposal_revisions "
                            "ORDER BY proposal_id").fetchall() == [
            (1, 1, "BUY", "B", 1), (2, 1, "SELL", "A", 1), (3, 1, "BUY", "B", 1)]
        assert conn.execute("SELECT proposal_revision FROM scenarios ORDER BY id").fetchall() == [(1,), (1,)]
    reads = []
    for _ in range(2):  # distinct API processes, persisted database
        with live_server(empty_database, analysis=False) as origin:
            status, detail = request_json(origin, "/groups/1/proposals/1/revisions", "g1-member")
            assert status == 200 and detail["proposal"]["draftVersion"] == 7
            assert detail["revisions"][0]["reviews"] == [response]
            assert request_json(origin, "/groups/1/scenarios/1", "g1-member") == (200, saved)
            assert request_json(origin, "/groups/1/proposals/1/reviews", "g1-approver1",
                                {"verdict": "APPROVE"}, key="old-review") == (200, response)
            assert request_json(origin, "/groups/1/proposals/3/revisions", "g1-member",
                                {"side": "BUY", "securityId": "B", "quantity": 1,
                                 "expectedRevision": 1})[1]["code"] == "PROPOSAL_AUTHOR_UNKNOWN"
            reads.append(detail)
    assert reads[0] == reads[1]
    with psycopg.connect(empty_database) as conn:
        assert historical_snapshot(conn) == before
        assert conn.execute("SELECT count(*) FROM proposal_review_history").fetchone() == (1,)


def historical_snapshot(conn):
    tables = ("proposals", "scenarios", "proposal_reviews", "ledger_transactions", "idempotency_outcomes")
    return {table: conn.execute(sql.SQL(
        "SELECT to_jsonb(t) - 'current_revision' - 'proposal_revision' FROM {} t ORDER BY 1"
    ).format(sql.Identifier(table))).fetchall() for table in tables}
