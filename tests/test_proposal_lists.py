"""One visible collection narrowed by caller predicates (#37)."""

import psycopg
import pytest

from contract import validate_response
from live_server import live_server, request_json
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client, draft, headers  # noqa: F401
from test_reviews import ready, review

PATH = "/groups/{g}/proposals"


def listing(client, query="", subject="g1-approver1", status=200, group=1):
    response = client.get(f"/groups/{group}/proposals{query}", headers=headers(subject))
    assert response.status_code == status, response.get_json()
    body = response.get_json()
    validate_response("get", PATH, status, body)
    return body


def ids(body):
    return [p["proposalId"] for p in body["proposals"]]


def test_filters_share_collection_and_older_ready_keeps_draft_eligible(client, portfolio_db):
    p = ready(client, portfolio_db)
    own = ready(client, portfolio_db, "g1-approver1")
    no_ready = draft(client).get_json()["proposalId"]
    committed = ready(client, portfolio_db)
    legacy = draft(client).get_json()["proposalId"]
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("INSERT INTO scenarios (group_id, proposal_id, status, portfolio_version, "
                     "inputs) VALUES (1, %s, 'FAILED', 0, '{}')", (p,))
        conn.execute("UPDATE proposals SET state='COMMITTED' WHERE id=%s", (committed,))
        conn.execute("UPDATE proposals SET legacy=TRUE, author_subject=NULL WHERE id=%s", (legacy,))
    all_proposals = listing(client)
    assert ids(all_proposals) == [p, own, no_ready, committed, legacy]
    first = all_proposals["proposals"][0]
    assert first["author"] == "g1-member" and first["side"] == "BUY"
    assert first["latestScenario"]["status"] == "FAILED"
    assert first["reviewStatus"] == "UNREVIEWED"
    assert ids(listing(client, "?author=me")) == [own]
    assert ids(listing(client, "?awaiting=me")) == [p]
    assert ids(listing(client, "?author=me&awaiting=me")) == []
    assert ids(listing(client, "?awaiting=me", "g1-member")) == [own]
    assert review(client, p).status_code == 200
    assert ids(listing(client, "?awaiting=me")) == []
    assert review(client, p, "REQUEST_CHANGES", "Recheck the risk").status_code == 200
    assert ids(listing(client, "?awaiting=me")) == [p]
    assert listing(client, "?awaiting=me")["proposals"][0]["reviewStatus"] == "CHANGES_REQUESTED"
    # The service enforces the same predicates without a route.
    service = client.application.extensions["proposal_service"]
    assert ids(service.list(1, "g1-approver1", awaiting=True)) == [p]


@pytest.mark.parametrize("query", ["?author=someone", "?awaiting=true", "?author=",
                                    "?author=me&author=me", "?unknown=me"])
@pytest.mark.parametrize("subject,status", [("g1-approver1", 400), ("g1-outsider", 404),
                                            ("g2-member", 404)])
def test_invalid_filters_follow_visibility_check(client, query, subject, status):
    expected = "INVALID_REQUEST" if status == 400 else "NOT_FOUND"
    assert listing(client, query, subject, status=status)["code"] == expected


@pytest.mark.parametrize("subject", ["g1-outsider", "g2-member", "unknown-subject"])
def test_collection_hides_other_groups(client, subject):
    assert listing(client, "?awaiting=me", subject, status=404)["code"] == "NOT_FOUND"


def test_live_http_filters_and_review_round_trip(portfolio_db):
    with live_server(portfolio_db) as origin:
        status, draft_body = request_json(origin, "/groups/1/proposals", "g1-member",
                                         {"side": "BUY", "securityId": "B", "quantity": 1})
        assert status == 201
        path = f"/groups/1/proposals/{draft_body['proposalId']}"
        from live_server import wait_scenario
        status, admitted = request_json(origin, path + "/scenarios", "g1-member", {})
        assert status == 202
        assert wait_scenario(origin, admitted)[1]["status"] == "READY"
        status, queue = request_json(origin, "/groups/1/proposals?awaiting=me", "g1-approver1")
        assert status == 200 and ids(queue) == [draft_body["proposalId"]]
        validate_response("get", PATH, 200, queue)
        status, verdict = request_json(origin, path + "/reviews", "g1-approver1",
                                       {"verdict": "REQUEST_CHANGES", "reason": "Refresh prices"},
                                       key="live-review")
        assert status == 200
        validate_response("post", "/groups/{g}/proposals/{p}/reviews", 200, verdict)
        assert request_json(origin, path, "g1-member")[1]["reviews"] == [verdict]
