"""Scenario HTTP contract, feasibility ordering and snapshot inputs (ADR-0006)."""

import math
import json
import io
from contextlib import contextmanager
from threading import Thread
from urllib.request import Request, urlopen

import psycopg
import pytest
from werkzeug.serving import make_server

from clearfolio.app import create_app
from contract import validate_response
from test_auth import REJECTED_CASES, rejected_token
from test_db_fixture_unreachable import closed_port
from test_proposals import client, draft, headers  # noqa: F401
from test_portfolio import get_portfolio, portfolio_db  # noqa: F401

REQUEST_PATH = "/groups/{g}/proposals/{p}/scenarios"
READ_PATH = "/groups/{g}/scenarios/{s}"


def checked(response, method, status, code=None):
    assert response.status_code == status, response.get_data(as_text=True)
    body = response.get_json()
    validate_response(method, REQUEST_PATH if method == "post" else READ_PATH, status, body)
    if code:
        assert body["code"] == code
    return body


def request_scenario(client, proposal_id, group=1, subject="g1-member", **kwargs):
    return client.post(f"/groups/{group}/proposals/{proposal_id}/scenarios",
                       headers=headers(subject), **kwargs)


def ready(client, proposal_id, group=1, subject="g1-member"):
    response = request_scenario(client, proposal_id, group, subject)
    accepted = checked(response, "post", 202)
    assert response.headers["Location"] == accepted["statusUrl"]
    process_analysis(client.application.config["DATABASE_URL"],
                     client.application.config["PRICE_FIXTURE"])
    body = checked(client.get(accepted["statusUrl"], headers=headers(subject)), "get", 200)
    assert body["scenarioId"] == accepted["scenarioId"]
    assert body["status"] == "READY"
    return accepted, body


def process_analysis(conninfo, fixture="prices-v1"):
    from clearfolio.db.analysis import AnalysisRepository
    from clearfolio.integrations.prices import PriceProvider
    from clearfolio.services.analysis import AnalysisWorker
    from test_price_provider import CONFIG, live_provider
    with live_provider({**CONFIG, "PLAN_UNITS": 10000, "FIXTURE": fixture}) as url:
        worker = AnalysisWorker(AnalysisRepository(conninfo), PriceProvider(url, "test-plan"))
        while worker.run_once():
            pass


@pytest.mark.dod5
@pytest.mark.dod6
@pytest.mark.parametrize("subject", ["g1-member", "g1-approver1", "g1-approver2"])
def test_first_poll_matches_oracle_and_includes_audit_fields(client, subject):
    before = get_portfolio(client).get_json()
    proposal_id = draft(client).get_json()["proposalId"]
    _, body = ready(client, proposal_id, subject=subject)
    assert body["proposalId"] == proposal_id
    assert body["portfolioVersion"] == 0
    assert body["valuationDate"] == "2026-10-31"
    assert body["dateRange"] == {"start": "2026-09-01", "end": "2026-10-31"}
    assert body["fixtureVersion"] == "prices-v1"
    assert body["calculationVersion"] == "fixed-weight-v1"
    assert body["observationCount"] == 60
    assert body["units"] == "daily decimal historical observations"
    for view, mean, volatility, cash, cash_weight, securities in (
        (body["current"], 1 / 440, (21 / 440) * math.sqrt(60 / 59), "100.00", 0.5, ["A"]),
        (body["proposed"], 1 / 198, (1 / 198) * math.sqrt(60 / 59), "0.00", 0.0, ["A", "B"]),
    ):
        assert view["meanDailyReturn"] == pytest.approx(mean, rel=0, abs=1e-12)
        assert view["volatility"] == pytest.approx(volatility, rel=0, abs=1e-12)
        assert view["totalValueCad"] == "200.00"
        assert view["cashCad"] == cash
        assert view["cashWeight"] == cash_weight
        assert view["holdings"] == [
            {"securityId": security, "quantity": 1, "valueCad": "100.00", "weight": 0.5}
            for security in securities
        ]
    assert get_portfolio(client).get_json() == before


@pytest.mark.dod5
@pytest.mark.dod6
def test_oracle_over_real_http(portfolio_db):
    server = make_server("127.0.0.1", 0, create_app({"DATABASE_URL": portfolio_db}))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    auth = {**headers(), "Content-Type": "application/json"}
    try:
        with urlopen(Request(base + "/groups/1/proposals", method="POST", headers=auth,
                             data=json.dumps({"side": "BUY", "securityId": "B", "quantity": 1}).encode()),
                     timeout=5) as response:
            assert response.status == 201
            proposal = json.load(response)
            validate_response("post", "/groups/{g}/proposals", 201, proposal)
        with urlopen(Request(base + f"/groups/1/proposals/{proposal['proposalId']}/scenarios",
                             method="POST", headers=headers()), timeout=5) as response:
            assert response.status == 202
            accepted = json.load(response)
            validate_response("post", REQUEST_PATH, 202, accepted)
            assert response.headers["Location"] == accepted["statusUrl"]
        process_analysis(portfolio_db)
        with urlopen(Request(base + accepted["statusUrl"], headers=headers()), timeout=5) as response:
            assert response.status == 200
            body = json.load(response)
            validate_response("get", READ_PATH, 200, body)
        assert body["status"] == "READY"
        for view, mean, volatility in (
            ("current", 1 / 440, (21 / 440) * math.sqrt(60 / 59)),
            ("proposed", 1 / 198, (1 / 198) * math.sqrt(60 / 59)),
        ):
            assert body[view]["meanDailyReturn"] == pytest.approx(mean, rel=0, abs=1e-12)
            assert body[view]["volatility"] == pytest.approx(volatility, rel=0, abs=1e-12)
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


@pytest.mark.dod5
@pytest.mark.parametrize("group,side,security,quantity,code", [
    (2, "BUY", "C", 11, "INSUFFICIENT_CASH"),
    (1, "SELL", "A", 2, "INSUFFICIENT_SHARES"),
])
def test_infeasible_requests_do_not_calculate_or_persist(
        client, portfolio_db, monkeypatch, group, side, security, quantity, code):
    subject = f"g{group}-member"
    proposal_id = draft(client, {"side": side, "securityId": security, "quantity": quantity},
                        subject, group).get_json()["proposalId"]

    def forbidden(*args):
        pytest.fail("An infeasible trade reached risk calculation")

    monkeypatch.setattr("clearfolio.risk.calculate_risk", forbidden)
    checked(request_scenario(client, proposal_id, group, subject), "post", 409, code)
    with psycopg.connect(portfolio_db) as conn:
        assert conn.execute("SELECT count(*) FROM scenarios").fetchone()[0] == 0


@pytest.mark.dod5
def test_zero_value_sell_returns_insufficient_shares(client, portfolio_db):
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET cash_cents = 0 WHERE group_id = 1")
        conn.execute("DELETE FROM holdings WHERE group_id = 1")
    proposal_id = draft(client, {"side": "SELL", "securityId": "A", "quantity": 1}).get_json()["proposalId"]
    checked(request_scenario(client, proposal_id), "post", 409, "INSUFFICIENT_SHARES")


@pytest.mark.dod5
def test_committed_proposal_is_rejected_before_feasibility(client, portfolio_db):
    proposal_id = draft(client, {"side": "SELL", "securityId": "A", "quantity": 2}).get_json()["proposalId"]
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE proposals SET state = 'COMMITTED' WHERE id = %s", (proposal_id,))
    checked(request_scenario(client, proposal_id), "post", 409, "PROPOSAL_ALREADY_COMMITTED")


@pytest.mark.dod5
def test_multiple_scenarios_persist_and_latest_has_stable_tie_break(client, portfolio_db):
    proposal_id = draft(client).get_json()["proposalId"]
    accepted1, body1 = ready(client, proposal_id)
    accepted2, body2 = ready(client, proposal_id)
    assert body1["scenarioId"] != body2["scenarioId"]
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE scenarios SET created_at = '2026-11-01T00:00:00Z'")
    reader = create_app({"DATABASE_URL": portfolio_db}).test_client()
    for accepted, expected in ((accepted1, body1), (accepted2, body2)):
        assert checked(reader.get(accepted["statusUrl"], headers=headers()), "get", 200) == expected
    summaries = [{**accepted, "status": "READY", "portfolioVersion": 0}
                 for accepted in (accepted2, accepted1)]
    for _ in range(3):
        response = reader.get(f"/groups/1/proposals/{proposal_id}", headers=headers())
        validate_response("get", "/groups/{g}/proposals/{p}", 200, response.get_json())
        assert response.get_json()["scenarios"] == summaries
        assert response.get_json()["latestScenario"] == summaries[0]


@pytest.mark.dod4
def test_scenario_reads_and_requests_hide_foreign_and_missing_resources(client):
    proposal_id = draft(client).get_json()["proposalId"]
    accepted, _ = ready(client, proposal_id)
    for subject, group in (("g1-outsider", 1), ("g2-member", 1), ("g2-member", 2)):
        checked(client.get(f"/groups/{group}/scenarios/{accepted['scenarioId']}",
                           headers=headers(subject)), "get", 404, "NOT_FOUND")
        checked(request_scenario(client, proposal_id, group, subject), "post", 404, "NOT_FOUND")
    checked(client.get("/groups/1/scenarios/999999", headers=headers()), "get", 404, "NOT_FOUND")
    checked(request_scenario(client, 999999), "post", 404, "NOT_FOUND")


@pytest.mark.dod4
@pytest.mark.parametrize("case", ["absent", *REJECTED_CASES])
def test_authentication_precedes_storage(case):
    client = create_app({"DATABASE_URL": "not-a-database-url"}).test_client()
    auth = {} if case == "absent" else {"Authorization": "Bearer " + rejected_token(case)}
    checked(client.post("/groups/1/proposals/1/scenarios", headers=auth), "post", 401, "UNAUTHORIZED")
    checked(client.get("/groups/1/scenarios/1", headers=auth), "get", 401, "UNAUTHORIZED")


@pytest.mark.dod4
def test_service_authorization_and_current_membership(client, portfolio_db):
    from clearfolio.services.errors import NotFound

    proposal_id = draft(client).get_json()["proposalId"]
    accepted, _ = ready(client, proposal_id)
    service = client.application.extensions["proposal_service"]
    with pytest.raises(NotFound):
        service.request_scenario(1, proposal_id, "g1-outsider")
    with pytest.raises(NotFound):
        service.read_scenario(1, accepted["scenarioId"], "g1-outsider")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("DELETE FROM memberships WHERE user_id = "
                     "(SELECT id FROM users WHERE subject = 'g1-member')")
    checked(request_scenario(client, proposal_id), "post", 404, "NOT_FOUND")
    checked(client.get(accepted["statusUrl"], headers=headers()), "get", 404, "NOT_FOUND")


@pytest.mark.dod5
def test_unreachable_database_is_503():
    client = create_app({"DATABASE_URL":
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable",
    }).test_client()
    checked(request_scenario(client, 1), "post", 503, "SERVICE_UNAVAILABLE")
    checked(client.get("/groups/1/scenarios/1", headers=headers()), "get", 503, "SERVICE_UNAVAILABLE")


@pytest.mark.dod5
@pytest.mark.parametrize("data,content_type,status", [
    ("", "application/json", 202),
    ("{}", "application/json", 202), ("null", "application/json", 400),
    ("[]", "application/json", 400), ('{"extra":1}', "application/json", 400),
    ("{bad", "application/json", 400), ("{}", "text/plain", 400),
    ('{"extra":"' + "x" * (64 * 1024) + '"}', "application/json", 400),
])
def test_optional_body_obeys_contract(client, data, content_type, status):
    proposal_id = draft(client).get_json()["proposalId"]
    checked(request_scenario(client, proposal_id, data=data, content_type=content_type), "post", status,
            "INVALID_REQUEST" if status == 400 else None)


@pytest.mark.dod5
@pytest.mark.parametrize("payload", [b"not json", b"x" * (64 * 1024 + 1)],
                         ids=["invalid-body", "oversized-body"])
def test_chunked_payload_without_content_type_is_validated(client, payload):
    proposal_id = draft(client).get_json()["proposalId"]
    checked(request_scenario(client, proposal_id, environ_overrides={
        "wsgi.input": io.BytesIO(payload), "wsgi.input_terminated": True,
        "CONTENT_LENGTH": "", "HTTP_TRANSFER_ENCODING": "chunked",
    }), "post", 400, "INVALID_REQUEST")


#: ticket #23 literals (see tests/test_history.py): final index, mean,
#: full-window volatility, last-20 rolling volatility, under prices-demo-v2.
DEMO_EXPECTED = {
    ("BUY", "B"): (102.03675505890406504774, 0.00038639951380095093820748,
                   0.010113493402141265753738, 0.0071130860785114424615924,
                   104.12526543335814410642, 0.00070111497467357772764389,
                   0.0074432226491648297692489, 0.0054607465988065103163374),
    ("BUY", "A"): (102.03675505890406504774, 0.00038639951380095093820748,
                   0.010113493402141265753738, 0.0071130860785114424615924,
                   103.48752975266480389113, 0.00077279902760190187641496,
                   0.020226986804282531507476, 0.014226172157022884923185),
    ("SELL", "A"): (102.03675505890406504774, 0.00038639951380095093820748,
                    0.010113493402141265753738, 0.0071130860785114424615924,
                    100.0, 0.0, 0.0, 0.0),
}


def demo_client(conninfo):
    return create_app({"DATABASE_URL": conninfo, "PRICE_FIXTURE": "prices-demo-v2"}).test_client()


def assert_history_shape(history, first="2026-09-01", last="2026-10-31"):
    assert history["methodVersion"] == "fixed-weight-daily-rebalanced-v1"
    assert (history["growthBase"], history["rollingWindow"],
            history["degreesOfFreedomAdjustment"]) == (100, 20, 1)
    points = history["points"]
    assert len(points) == 61
    assert (points[0]["date"], points[-1]["date"]) == (first, last)
    assert [p["date"] for p in points] == sorted(p["date"] for p in points)
    for side in ("current", "proposed"):
        assert points[0][side]["growthIndex"] == 100
        rolling = [p[side]["rollingVolatility"] for p in points]
        assert rolling[:20] == [None] * 20
        assert all(value is not None for value in rolling[20:])
        assert points[20]["date"] == "2026-09-21"


@pytest.mark.dod5
@pytest.mark.dod6
@pytest.mark.parametrize("side,security", list(DEMO_EXPECTED), ids=["buy-1-b", "buy-1-a", "sell-1-a"])
def test_demo_fixture_scenario_carries_history_matching_independent_expectations(
        portfolio_db, side, security):
    client = demo_client(portfolio_db)
    proposal_id = draft(client, {"side": side, "securityId": security, "quantity": 1}).get_json()["proposalId"]
    _, body = ready(client, proposal_id)
    assert body["fixtureVersion"] == "prices-demo-v2"
    assert body["calculationVersion"] == "fixed-weight-v1"
    assert body["proposalId"] == proposal_id and body["portfolioVersion"] == 0
    history = body["history"]
    assert_history_shape(history)
    expected = DEMO_EXPECTED[(side, security)]
    for offset, view in ((0, "current"), (4, "proposed")):
        index, mean, volatility, rolling = expected[offset:offset + 4]
        last = history["points"][-1][view]
        assert last["growthIndex"] == pytest.approx(index, rel=0, abs=1e-12)
        assert last["rollingVolatility"] == pytest.approx(rolling, rel=0, abs=1e-12)
        assert body[view]["meanDailyReturn"] == pytest.approx(mean, rel=0, abs=1e-12)
        assert body[view]["volatility"] == pytest.approx(volatility, rel=0, abs=1e-12)
    if (side, security) == ("SELL", "A"):
        # All cash: true zero risk after warm-up, constant index, no gap filling.
        assert [p["proposed"]["rollingVolatility"] for p in history["points"][20:]] == [0.0] * 41
        assert {p["proposed"]["growthIndex"] for p in history["points"]} == {100}


@pytest.mark.dod5
def test_default_fixture_scenario_also_carries_history(client):
    proposal_id = draft(client).get_json()["proposalId"]
    _, body = ready(client, proposal_id)
    assert body["fixtureVersion"] == "prices-v1"
    assert_history_shape(body["history"])


@pytest.mark.dod5
def test_history_is_persisted_with_the_result_and_read_back_verbatim(portfolio_db):
    client = demo_client(portfolio_db)
    proposal_id = draft(client).get_json()["proposalId"]
    accepted, first = ready(client, proposal_id)
    with psycopg.connect(portfolio_db) as conn:
        stored = conn.execute("SELECT status, results FROM scenarios WHERE id = %s",
                              (accepted["scenarioId"],)).fetchone()
    assert stored[0] == "READY"
    assert stored[1]["history"] == first["history"]
    # Change the portfolio, then reopen the app: GET never recomputes.
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE portfolios SET cash_cents = 55500, version = 3 WHERE group_id = 1")
        conn.execute("DELETE FROM holdings WHERE group_id = 1")
    for reopened in (demo_client(portfolio_db),
                     create_app({"DATABASE_URL": portfolio_db}).test_client()):
        again = checked(reopened.get(accepted["statusUrl"], headers=headers()), "get", 200)
        assert again == first


@pytest.mark.dod5
def test_saved_result_without_history_is_returned_unchanged_and_still_committable(portfolio_db):
    from test_commit import commit

    client = demo_client(portfolio_db)
    proposal_id = draft(client, {"side": "BUY", "securityId": "C", "quantity": 1},
                        "g2-member", 2).get_json()["proposalId"]
    accepted, _ = ready(client, proposal_id, group=2, subject="g2-member")
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE scenarios SET results = results - 'history' WHERE id = %s",
                     (accepted["scenarioId"],))
    old = checked(client.get(accepted["statusUrl"], headers=headers("g2-member")), "get", 200)
    assert "history" not in old and old["status"] == "READY"
    assert client.post(f"/groups/2/proposals/{proposal_id}/reviews",
                       headers=headers("g2-approver1"),
                       json={"verdict": "APPROVE"}).status_code == 200
    response = commit(client, proposal_id, accepted["scenarioId"])
    assert response.status_code == 201, response.get_data(as_text=True)
    validate_response("post", "/groups/{g}/proposals/{p}/commit", 201, response.get_json())


def test_unsupported_fixture_selection_fails_at_composition():
    with pytest.raises(ValueError, match="Unsupported price fixture"):
        create_app({"DATABASE_URL": "not-used", "PRICE_FIXTURE": "prices-v9"})


def test_fixture_is_selected_from_the_environment(monkeypatch, portfolio_db):
    monkeypatch.setenv("CLEARFOLIO_PRICE_FIXTURE", "prices-demo-v2")
    app = create_app({"DATABASE_URL": portfolio_db})
    assert app.extensions["proposal_service"].fixture.version == "prices-demo-v2"
    monkeypatch.delenv("CLEARFOLIO_PRICE_FIXTURE")
    app = create_app({"DATABASE_URL": portfolio_db})
    assert app.extensions["proposal_service"].fixture.version == "prices-v1"


@pytest.mark.dod5
def test_admission_snapshot_is_released_before_worker_calculation(
        client, portfolio_db, monkeypatch):
    from clearfolio import risk

    service = client.application.extensions["proposal_service"]
    original_session = service.repository.session
    original_calculate = risk.calculate_risk
    snapshots = []

    @contextmanager
    def observed_session(read_only=False):
        with original_session(read_only=read_only) as session:
            if not read_only:
                assert session.conn.execute("SHOW transaction_isolation").fetchone()[0] == "read committed"
                snapshots.append(session.conn)
            yield session

    def calculate_after_release(*args):
        assert snapshots and all(conn.closed for conn in snapshots)
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("UPDATE portfolios SET cash_cents = 20000, version = 7 WHERE group_id = 1")
        return original_calculate(*args)

    proposal_id = draft(client).get_json()["proposalId"]
    monkeypatch.setattr(service.repository, "session", observed_session)
    monkeypatch.setattr(risk, "calculate_risk", calculate_after_release)
    accepted, first = ready(client, proposal_id)
    assert first["portfolioVersion"] == 0
    assert first["current"]["cashCad"] == "100.00"
    _, refreshed = ready(client, proposal_id)
    assert refreshed["portfolioVersion"] == 7
    assert refreshed["current"]["cashCad"] == "200.00"
    assert checked(client.get(accepted["statusUrl"], headers=headers()), "get", 200) == first
