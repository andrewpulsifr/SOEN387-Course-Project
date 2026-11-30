"""Proposal draft/read: Ch. 5 services and Ch. 2 schema conformance."""

import json

import psycopg
import pytest

from clearfolio.app import create_app
from clearfolio.auth import TokenAuth
from contract import validate_response
from test_auth import REJECTED_CASES, rejected_token
from test_db_fixture_unreachable import closed_port
from test_portfolio import get_portfolio, portfolio_db  # noqa: F401

CREATE_PATH = "/groups/{g}/proposals"
READ_PATH = CREATE_PATH + "/{p}"
TRADE = {"side": "BUY", "securityId": "B", "quantity": 1}


@pytest.fixture
def client(portfolio_db):
    return create_app({"DATABASE_URL": portfolio_db}).test_client()


def headers(subject="g1-member"):
    return {"Authorization": "Bearer " + TokenAuth.from_environment().mint(subject)}


def draft(client, body=TRADE, subject="g1-member", group=1):
    return client.post(f"/groups/{group}/proposals", json=body, headers=headers(subject))


def checked(response, method, status, code=None):
    assert response.status_code == status
    body = response.get_json()
    validate_response(method, CREATE_PATH if method == "post" else READ_PATH, status, body)
    if code:
        assert body["code"] == code
    return body


@pytest.mark.dod5
@pytest.mark.parametrize("subject", ["g1-member", "g1-approver1", "g1-approver2"])
@pytest.mark.parametrize("trade", [TRADE, {"side": "SELL", "securityId": "A", "quantity": 5},
                                       {"side": "BUY", "securityId": "C", "quantity": 100}])
def test_draft_and_read_without_reserving_cash_or_shares(client, subject, trade):
    before = get_portfolio(client).get_json()
    body = checked(draft(client, trade, subject), "post", 201)
    assert body == {"proposalId": body["proposalId"], "groupId": 1, **trade,
                    "state": "DRAFT", "draftVersion": 0, "author": subject,
                    "scenarios": [], "latestScenario": None,
                    "reviews": [], "reviewStatus": "UNREVIEWED"}
    # A separately constructed app must read persisted terms, not process memory.
    reader = create_app({"DATABASE_URL": client.application.config["DATABASE_URL"]}).test_client()
    response = reader.get(f"/groups/1/proposals/{body['proposalId']}", headers=headers(subject))
    assert checked(response, "get", 200) == body
    assert get_portfolio(client).get_json() == before


@pytest.mark.dod5
@pytest.mark.parametrize("body", [
    {**TRADE, "quantity": value} for value in (0, -1, 1.5, "3", True, None)
] + [{"securityId": "B", "quantity": 1}, {**TRADE, "side": "HOLD"},
     {"side": "BUY", "quantity": 1}, {"side": "BUY", "securityId": "B"},
     {**TRADE, "securityId": ""}, {**TRADE, "securityId": 1},
     {**TRADE, "extra": 1}, [], None])
def test_schema_invalid_requests_are_400_and_do_not_persist(client, portfolio_db, body):
    # Explicit JSON null must reach the schema validator too.
    response = client.post("/groups/1/proposals", data=json.dumps(body),
                           content_type="application/json", headers=headers())
    checked(response, "post", 400, "INVALID_REQUEST")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM proposals").fetchone()[0] == 0


@pytest.mark.dod5
@pytest.mark.parametrize("data,content_type", [("{bad", "application/json"),
                                               ("{}", "text/plain"), ("", "application/json")])
def test_malformed_or_non_json_body_is_400(client, data, content_type):
    checked(client.post("/groups/1/proposals", data=data, content_type=content_type,
                        headers=headers()), "post", 400, "INVALID_REQUEST")


@pytest.mark.dod5
def test_unknown_security_is_422_and_does_not_persist(client, portfolio_db):
    checked(draft(client, {**TRADE, "securityId": "ZZZ"}), "post", 422, "INVALID_TRADE")
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM proposals").fetchone()[0] == 0


@pytest.mark.dod5
@pytest.mark.parametrize("quantity,status", [(1.0, 201), (2**63 - 1, 201), (2**63, 422)])
def test_schema_integer_quantities_are_normalized_and_storage_overflow_is_invalid_trade(
        client, quantity, status):
    body = checked(draft(client, {**TRADE, "quantity": quantity}), "post", status,
                   "INVALID_TRADE" if status == 422 else None)
    if status == 201:
        assert body["quantity"] == quantity
        assert type(body["quantity"]) is int


@pytest.mark.dod4
@pytest.mark.parametrize("subject,group", [("g2-member", 1), ("g1-outsider", 1),
                                           ("unknown-subject", 1), ("g1-member", 999)])
def test_invisible_groups_reject_create_and_read(client, subject, group):
    proposal = checked(draft(client), "post", 201)["proposalId"]
    checked(draft(client, subject=subject, group=group), "post", 404, "NOT_FOUND")
    checked(client.get(f"/groups/{group}/proposals/{proposal}", headers=headers(subject)),
            "get", 404, "NOT_FOUND")


@pytest.mark.dod4
def test_proposal_id_must_belong_to_url_group_and_unknown_ids_are_hidden(client):
    proposal = checked(draft(client), "post", 201)["proposalId"]
    checked(client.get(f"/groups/2/proposals/{proposal}", headers=headers("g2-member")),
            "get", 404, "NOT_FOUND")
    checked(client.get("/groups/1/proposals/999", headers=headers()), "get", 404, "NOT_FOUND")


@pytest.mark.dod4
def test_service_authorization_applies_without_http(client):
    from clearfolio.services.errors import NotFound

    service = client.application.extensions["proposal_service"]
    for subject in ("g1-outsider", "unknown-subject", "g2-member"):
        with pytest.raises(NotFound):
            service.draft(1, subject, TRADE)
        with pytest.raises(NotFound):
            service.read(1, 1, subject)


@pytest.mark.dod4
def test_current_membership_controls_create_and_read(client, portfolio_db):
    proposal = checked(draft(client), "post", 201)["proposalId"]
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM memberships WHERE user_id = "
                     "(SELECT id FROM users WHERE subject = 'g1-member')")
    checked(draft(client), "post", 404, "NOT_FOUND")
    checked(client.get(f"/groups/1/proposals/{proposal}", headers=headers()),
            "get", 404, "NOT_FOUND")


@pytest.mark.dod4
@pytest.mark.parametrize("case", ["absent", *REJECTED_CASES])
def test_invalid_authentication_precedes_database_access(case):
    client = create_app({"DATABASE_URL": "not-a-database-url"}).test_client()
    auth = {} if case == "absent" else {"Authorization": "Bearer " + rejected_token(case)}
    checked(client.post("/groups/1/proposals", json=TRADE, headers=auth),
            "post", 401, "UNAUTHORIZED")
    checked(client.get("/groups/1/proposals/1", headers=auth), "get", 401, "UNAUTHORIZED")


@pytest.mark.dod5
def test_draft_captures_current_version_and_keeps_it_after_portfolio_changes(client, portfolio_db):
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version = 7 WHERE group_id = 1")
    body = checked(draft(client), "post", 201)
    assert body["draftVersion"] == 7
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET version = 8 WHERE group_id = 1")
    response = client.get(f"/groups/1/proposals/{body['proposalId']}", headers=headers())
    assert checked(response, "get", 200) == body


@pytest.mark.dod5
def test_database_unavailable_returns_503():
    client = create_app({"DATABASE_URL":
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable",
    }).test_client()
    checked(draft(client), "post", 503, "SERVICE_UNAVAILABLE")
    checked(client.get("/groups/1/proposals/1", headers=headers()),
            "get", 503, "SERVICE_UNAVAILABLE")
