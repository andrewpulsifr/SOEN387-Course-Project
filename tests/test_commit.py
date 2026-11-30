"""Sequential commits: HTTP contract and atomic PostgreSQL state (ticket #12)."""

import psycopg
import pytest

from contract import validate_response
from clearfolio.app import create_app
from test_auth import REJECTED_CASES, rejected_token
from test_proposals import client, draft, headers  # noqa: F401
from test_portfolio import get_portfolio, portfolio_db  # noqa: F401
from test_scenarios import ready
from test_scenarios import checked as checked_scenario, request_scenario

COMMIT_PATH = "/groups/{g}/proposals/{p}/commit"
BUY_C = {"side": "BUY", "securityId": "C", "quantity": 8}


def prepared(client, trade=BUY_C, group=2):
    proposal = draft(client, trade, f"g{group}-member", group).get_json()
    accepted, _ = ready(client, proposal["proposalId"], group, f"g{group}-member")
    assert client.post(f"/groups/{group}/proposals/{proposal['proposalId']}/reviews",
                       headers=headers(f"g{group}-approver1"),
                       json={"verdict": "APPROVE"}).status_code == 200
    return proposal["proposalId"], accepted["scenarioId"]


def commit(client, proposal, scenario, version=0, group=2, subject=None, key="commit-1"):
    auth = headers(subject or f"g{group}-member")
    if key is not None:
        auth["Idempotency-Key"] = key
    return client.post(f"/groups/{group}/proposals/{proposal}/commit", headers=auth,
                       json={"scenarioId": scenario, "expectedVersion": version})


def checked(response, status, code=None):
    assert response.status_code == status, response.get_data(as_text=True)
    body = response.get_json()
    validate_response("post", COMMIT_PATH, status, body)
    if code:
        assert body["code"] == code
    return body


@pytest.mark.dod5
def test_buy_commit_persists_portfolio_proposal_and_one_complete_ledger_row(client, portfolio_db):
    proposal, scenario = prepared(client)
    body = checked(commit(client, proposal, scenario), 201)
    assert body == {"transactionId": body["transactionId"], "proposalId": proposal,
                    "portfolioVersion": 1, "cashCad": "20.00",
                    "holdings": [{"securityId": "C", "quantity": 8}]}
    assert get_portfolio(client, "g2-member", 2).get_json() == {
        "groupId": 2, "version": 1, "cashCad": "20.00", "holdings": body["holdings"],
    }
    response = client.get(f"/groups/2/proposals/{proposal}", headers=headers("g2-member"))
    validate_response("get", "/groups/{g}/proposals/{p}", 200, response.get_json())
    assert {k: response.get_json()[k] for k in (*BUY_C, "state", "draftVersion")} == {
        **BUY_C, "state": "COMMITTED", "draftVersion": 0,
    }
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute(
            "SELECT id, group_id, proposal_id, scenario_id, side, security_id, quantity, "
            "price_cents, amount_cents, portfolio_version FROM ledger_transactions",
        ).fetchall() == [(body["transactionId"], 2, proposal, scenario, "BUY", "C", 8,
                         1000, 8000, 1)]
        assert conn.execute("SELECT status_code, response_body FROM idempotency_outcomes").fetchall() == [
            (201, body),
        ]


@pytest.mark.dod4
@pytest.mark.parametrize("subject,status,code", [
    ("g1-member", 404, "NOT_FOUND"), ("g1-outsider", 404, "NOT_FOUND"),
    ("g2-approver1", 404, "NOT_FOUND"), ("unknown-subject", 404, "NOT_FOUND"),
])
def test_authorization_precedes_invalid_request(client, subject, status, code):
    # No key and malformed JSON must not mask current membership and role.
    response = client.post("/groups/1/proposals/999/commit", headers=headers(subject),
                           data="{bad", content_type="application/json")
    checked(response, status, code)


@pytest.mark.dod4
@pytest.mark.parametrize("case", ["absent", *REJECTED_CASES])
def test_commit_authentication_precedes_database_access(case):
    client = create_app({"DATABASE_URL": "not-a-database-url"}).test_client()
    auth = {} if case == "absent" else {"Authorization": "Bearer " + rejected_token(case)}
    checked(client.post("/groups/1/proposals/1/commit", headers=auth), 401, "UNAUTHORIZED")


@pytest.mark.dod4
def test_non_author_cannot_apply_even_with_approver_role(client, portfolio_db):
    from clearfolio.services.errors import Forbidden

    proposal, scenario = prepared(client, group=1)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE memberships SET role = 'member' WHERE user_id = "
                     "(SELECT id FROM users WHERE subject = 'g1-approver1')")
    checked(commit(client, proposal, scenario, group=1, subject="g1-approver1"), 403, "FORBIDDEN")
    with pytest.raises(Forbidden):
        client.application.extensions["proposal_service"].commit(
            1, proposal, "g1-approver2", {"scenarioId": scenario, "expectedVersion": 0},
            key="direct", method="POST", path=f"/groups/1/proposals/{proposal}/commit",
            raw_body=b"{}",
        )


@pytest.mark.dod5
@pytest.mark.parametrize("key", [None, "", "a" * 129, "has space", "has/slash"])
def test_missing_or_malformed_key_is_invalid_request(client, key):
    proposal, scenario = prepared(client)
    checked(commit(client, proposal, scenario, key=key), 400, "INVALID_REQUEST")
    assert get_portfolio(client, "g2-member", 2).get_json()["version"] == 0


@pytest.mark.dod5
@pytest.mark.parametrize("field,value", [("scenarioId", 2**63), ("expectedVersion", 2**31)])
def test_unrepresentable_commit_integers_are_422_without_binding_key(
        client, portfolio_db, field, value):
    proposal, scenario = prepared(client)
    terms = {"scenarioId": scenario, "expectedVersion": 0, field: value}
    checked(client.post(f"/groups/2/proposals/{proposal}/commit", json=terms,
                        headers={**headers("g2-member"), "Idempotency-Key": "range"}),
            422, "INVALID_TRADE")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM idempotency_outcomes").fetchone()[0] == 0
    checked(commit(client, proposal, scenario, key="range"), 201)


@pytest.mark.dod5
@pytest.mark.parametrize("field,value,code", [
    ("scenarioId", 2**63 - 1, "SCENARIO_MISMATCH"),
    ("expectedVersion", 2**31 - 1, "STALE_PORTFOLIO"),
])
def test_representable_commit_boundaries_reach_business_checks(client, field, value, code):
    proposal, scenario = prepared(client)
    terms = {"scenarioId": scenario, "expectedVersion": 0, field: value}
    checked(client.post(f"/groups/2/proposals/{proposal}/commit", json=terms,
                        headers={**headers("g2-member"), "Idempotency-Key": "boundary"}),
            409, code)


@pytest.mark.dod5
def test_maximum_length_key_with_all_allowed_character_classes(client):
    proposal, scenario = prepared(client)
    checked(commit(client, proposal, scenario, key="Az09_-" + "a" * 122), 201)


@pytest.mark.dod5
@pytest.mark.parametrize("body", [
    {"scenarioId": 1}, {"expectedVersion": 0}, {}, [], None,
    {"scenarioId": 1, "expectedVersion": True},
    {"scenarioId": True, "expectedVersion": 0},
    {"scenarioId": 0, "expectedVersion": 0},
    {"scenarioId": 1, "expectedVersion": -1},
    {"scenarioId": 1, "expectedVersion": "0"},
    {"scenarioId": 1, "expectedVersion": 0, "extra": 1},
])
def test_commit_body_must_match_schema(client, body):
    import json

    proposal, _ = prepared(client)
    checked(client.post(f"/groups/2/proposals/{proposal}/commit", data=json.dumps(body),
                        content_type="application/json",
                        headers={**headers("g2-member"), "Idempotency-Key": "key"}),
            400, "INVALID_REQUEST")


@pytest.mark.dod5
@pytest.mark.parametrize("data,content_type", [("{bad", "application/json"),
                                             ("{}", "text/plain"), ("", "application/json")])
def test_commit_rejects_unparseable_or_non_json_body(client, data, content_type):
    proposal, _ = prepared(client)
    checked(client.post(f"/groups/2/proposals/{proposal}/commit", data=data, content_type=content_type,
                        headers={**headers("g2-member"), "Idempotency-Key": "key"}),
            400, "INVALID_REQUEST")


@pytest.mark.dod5
def test_already_committed_precedes_stale_portfolio(client):
    proposal, scenario = prepared(client)
    checked(commit(client, proposal, scenario), 201)
    checked(commit(client, proposal, scenario, key="second"),
            409, "PROPOSAL_ALREADY_COMMITTED")


@pytest.mark.dod5
def test_stale_portfolio_reports_real_current_version_before_scenario_checks(client, portfolio_db):
    proposal, scenario = prepared(client)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version = 7 WHERE group_id = 2")
    body = checked(commit(client, proposal, scenario + 999), 409, "STALE_PORTFOLIO")
    assert body["currentVersion"] == 7


@pytest.mark.dod5
@pytest.mark.parametrize("source", ["other-proposal", "other-group", "missing"])
def test_scenario_must_belong_to_proposal(client, source):
    proposal, scenario = prepared(client)
    if source == "missing":
        scenario += 999
    else:
        _, scenario = prepared(client, group=1 if source == "other-group" else 2)
    checked(commit(client, proposal, scenario), 409, "SCENARIO_MISMATCH")


@pytest.mark.dod5
@pytest.mark.parametrize("status", ["QUEUED", "RUNNING", "FAILED"])
def test_scenario_not_ready_precedes_stale_scenario(client, portfolio_db, status):
    proposal, scenario = prepared(client)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE scenarios SET status = %s, results = NULL, portfolio_version = 3 "
                     "WHERE id = %s", (status, scenario))
    checked(commit(client, proposal, scenario), 409, "SCENARIO_NOT_READY")


@pytest.mark.dod5
def test_stale_scenario_precedes_feasibility(client, portfolio_db):
    proposal, scenario = prepared(client)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version = 1, cash_cents = 0 WHERE group_id = 2")
    checked(commit(client, proposal, scenario, version=1), 409, "STALE_SCENARIO")


@pytest.mark.dod5
def test_insufficient_cash_rechecked_at_commit(client, portfolio_db):
    proposal, scenario = prepared(client)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET cash_cents = 7999 WHERE group_id = 2")
    checked(commit(client, proposal, scenario), 409, "INSUFFICIENT_CASH")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone()[0] == 0


@pytest.mark.dod5
def test_insufficient_shares_rechecked_at_commit(client, portfolio_db):
    proposal, scenario = prepared(client, {"side": "SELL", "securityId": "A", "quantity": 1}, 1)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM holdings WHERE group_id = 1")
    checked(commit(client, proposal, scenario, group=1), 409, "INSUFFICIENT_SHARES")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone()[0] == 0


@pytest.mark.dod5
def test_older_ready_scenario_at_current_version_is_accepted(client):
    proposal, first = prepared(client)
    latest, _ = ready(client, proposal, 2, "g2-member")
    assert latest["scenarioId"] != first
    checked(commit(client, proposal, first), 201)


@pytest.mark.dod5
def test_stale_approver_refreshes_scenario_then_commits_original_draft(client):
    trade = {**BUY_C, "quantity": 1}
    first, first_scenario = prepared(client, trade)
    second, old_scenario = prepared(client, trade)
    checked(commit(client, first, first_scenario, key="first"), 201)
    stale = checked(commit(client, second, old_scenario, key="stale"), 409, "STALE_PORTFOLIO")
    assert stale["currentVersion"] == 1
    fresh, result = ready(client, second, 2, "g2-approver1")
    assert result["portfolioVersion"] == 1
    assert fresh["scenarioId"] != old_scenario
    committed = checked(commit(client, second, fresh["scenarioId"], version=1, key="fresh"), 201)
    assert committed["cashCad"] == "80.00"
    assert committed["holdings"] == [{"securityId": "C", "quantity": 2}]
    assert committed["portfolioVersion"] == 2
    proposal = client.get(f"/groups/2/proposals/{second}", headers=headers("g2-member")).get_json()
    assert proposal["draftVersion"] == 0
    assert {k: proposal[k] for k in trade} == trade


@pytest.mark.dod5
def test_committed_proposal_rejects_scenario_request(client):
    proposal, scenario = prepared(client)
    checked(commit(client, proposal, scenario), 201)
    checked_scenario(request_scenario(client, proposal, 2, "g2-member"),
                     "post", 409, "PROPOSAL_ALREADY_COMMITTED")


@pytest.mark.dod5
def test_sell_commit_credits_cash_and_removes_fully_sold_holding(client, portfolio_db):
    proposal, scenario = prepared(client, {"side": "SELL", "securityId": "A", "quantity": 1}, 1)
    body = checked(commit(client, proposal, scenario, group=1), 201)
    assert body["cashCad"] == "200.00"
    assert body["holdings"] == []
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT side, price_cents, amount_cents FROM ledger_transactions").fetchall() == [
            ("SELL", 10000, 10000),
        ]
        assert conn.execute("SELECT * FROM holdings WHERE group_id = 1").fetchall() == []


@pytest.mark.dod5
@pytest.mark.dod8
def test_failure_after_all_commit_writes_rolls_back_every_change(client, portfolio_db, caplog):
    proposal, scenario = prepared(client)
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("""
            CREATE SEQUENCE commit_failure_checkpoint;
            CREATE FUNCTION fail_commit() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF NEW.state = 'COMMITTED' THEN
                    IF current_setting('transaction_isolation') <> 'read committed' THEN
                        RAISE EXCEPTION 'wrong isolation';
                    END IF;
                    IF NOT EXISTS (SELECT 1 FROM ledger_transactions WHERE proposal_id = NEW.id) THEN
                        RAISE EXCEPTION 'missing ledger write';
                    END IF;
                    PERFORM nextval('commit_failure_checkpoint');
                    RAISE EXCEPTION 'injected failure after ledger and portfolio writes';
                END IF;
                RETURN NEW;
            END $$;
            CREATE TRIGGER fail_commit AFTER UPDATE ON proposals
            FOR EACH ROW EXECUTE FUNCTION fail_commit();
        """)
    before = stored_state(portfolio_db)
    checked(commit(client, proposal, scenario), 500, "INTERNAL_ERROR")
    assert "injected failure after ledger and portfolio writes" not in caplog.text
    # Sequence increments survive rollback: prove the trigger reached the
    # failure after its isolation/ledger checks without exposing SQL in logs.
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT last_value, is_called FROM commit_failure_checkpoint").fetchone() == (1, True)
    assert stored_state(portfolio_db) == before


def stored_state(conninfo):
    with psycopg.connect(conninfo) as conn:
        return {table: conn.execute(f"SELECT * FROM {table} ORDER BY 1, 2").fetchall()
                for table in ("portfolios", "holdings", "proposals", "scenarios",
                              "ledger_transactions", "idempotency_outcomes", "proposal_reviews")}
