"""Authenticated portfolio reads (Ch. 8 p7 ownership, ADR-0004)."""

import pytest
import psycopg

from clearfolio.app import create_app
from clearfolio.auth import TokenAuth
from clearfolio.db.seed import seed
from contract import validate_response
from test_auth import REJECTED_CASES, rejected_token
from test_db_fixture_unreachable import closed_port
from test_app_skeleton import log_lines  # noqa: F401 (shared logging fixture)


@pytest.fixture
def portfolio_db(fresh_db):
    seed(fresh_db)
    return fresh_db


def get_portfolio(client, subject="g1-member", group=1):
    return client.get(f"/groups/{group}/portfolio", headers={
        "Authorization": "Bearer " + TokenAuth.from_environment().mint(subject),
    })


@pytest.mark.dod5
@pytest.mark.parametrize("subject", ["g1-member", "g1-approver1", "g1-approver2"])
def test_member_and_approvers_read_initial_portfolio(portfolio_db, subject):
    client = create_app({"DATABASE_URL": portfolio_db}).test_client()
    response = get_portfolio(client, subject)
    assert response.status_code == 200
    assert response.get_json() == {
        "groupId": 1, "cashCad": "100.00", "holdings": [{"securityId": "A", "quantity": 1}],
        "version": 0,
    }
    validate_response("get", "/groups/{g}/portfolio", 200, response.get_json())


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.get_json()["code"] == code
    validate_response("get", "/groups/{g}/portfolio", status, response.get_json())


@pytest.mark.dod4
@pytest.mark.parametrize("subject,group", [
    ("g1-outsider", 1), ("g2-member", 1), ("unknown-subject", 1), ("g1-member", 999),
])
def test_group_is_hidden_from_outsiders_and_unknown_subjects(portfolio_db, subject, group):
    client = create_app({"DATABASE_URL": portfolio_db}).test_client()
    assert_error(get_portfolio(client, subject, group), 404, "NOT_FOUND")


@pytest.mark.dod4
def test_service_denies_outsider_without_flask(portfolio_db):
    from clearfolio.services.errors import NotFound
    from clearfolio.services.portfolio import read_portfolio

    with pytest.raises(NotFound):
        read_portfolio(portfolio_db, 1, "g1-outsider")


@pytest.mark.dod4
def test_current_membership_is_required_even_while_token_is_valid(portfolio_db):
    client = create_app({"DATABASE_URL": portfolio_db}).test_client()
    token = TokenAuth.from_environment().mint("g1-member")
    headers = {"Authorization": "Bearer " + token}
    first = client.get("/groups/1/portfolio", headers=headers)
    assert first.status_code == 200
    validate_response("get", "/groups/{g}/portfolio", 200, first.get_json())
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM memberships WHERE user_id = "
                     "(SELECT id FROM users WHERE subject = 'g1-member')")
    assert_error(client.get("/groups/1/portfolio", headers=headers), 404, "NOT_FOUND")


@pytest.mark.dod4
@pytest.mark.parametrize("case", ["absent", "basic", *REJECTED_CASES])
def test_authentication_errors_are_401_before_database_access(case):
    # A broken URL also proves rejected requests never reach storage.
    client = create_app({"DATABASE_URL": "not-a-database-url"}).test_client()
    if case == "absent":
        headers = {}
    elif case == "basic":
        headers = {"Authorization": "Basic " + TokenAuth.from_environment().mint("g1-member")}
    else:
        headers = {"Authorization": "Bearer " + rejected_token(case)}
    assert_error(client.get("/groups/1/portfolio", headers=headers), 401, "UNAUTHORIZED")


@pytest.mark.dod5
def test_closed_database_port_is_service_unavailable():
    client = create_app({"DATABASE_URL":
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable",
    }).test_client()
    assert_error(get_portfolio(client), 503, "SERVICE_UNAVAILABLE")


@pytest.mark.dod8
def test_tokens_never_appear_in_logs_for_portfolio_requests(portfolio_db, log_lines, caplog):
    client = create_app({"DATABASE_URL": portfolio_db}).test_client()
    tokens = [TokenAuth.from_environment().mint(subject) for subject in (
        "g1-member", "g1-approver1", "g1-outsider", "g2-member", "unknown-subject",
    )]
    tokens += [rejected_token(case) for case in REJECTED_CASES]
    for token in tokens:
        response = client.get("/groups/1/portfolio", headers={"Authorization": "Bearer " + token})
        validate_response("get", "/groups/{g}/portfolio", response.status_code, response.get_json())
    client.get("/groups/1/portfolio")
    client.get("/groups/1/portfolio", headers={"Authorization": "Basic " + tokens[0]})
    get_portfolio(client, group=999)
    broken = create_app({"DATABASE_URL":
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable",
    }).test_client()
    assert_error(get_portfolio(broken), 503, "SERVICE_UNAVAILABLE")
    lines = log_lines()
    assert len(lines) == len(tokens) + 4
    output = "\n".join(lines) + caplog.text
    for token in tokens:
        assert token not in output
    assert "Authorization" not in output
    assert "Bearer" not in output
