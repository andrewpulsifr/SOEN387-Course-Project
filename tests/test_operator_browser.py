"""The demo-only payment browser through its HTTP and Chromium interfaces."""

from contextlib import contextmanager
from threading import Thread

import psycopg
import pytest
from playwright.sync_api import expect
from werkzeug.serving import make_server

from test_analysis_worker import CONTROL
from test_async_admission import admit
from test_operator_findings import service, unresolved
from test_portfolio import portfolio_db  # noqa: F401
from test_price_provider import http, live_provider
from test_proposals import client, draft  # noqa: F401


HOST = "http://127.0.0.1"


def operator_app(db, provider="http://127.0.0.1:1"):
    from _internal.operator_browser.app import create_app

    return create_app(db, provider, "test-inspection")


def test_newest_metered_scenarios_are_available_without_provider(client, portfolio_db):
    proposal = draft(client).json["proposalId"]
    first = 2**53 + 1
    with psycopg.connect(portfolio_db) as conn:
        # The legacy row is newest. Two metered rows share the newest timestamp
        # and the next row by ID is older than both.
        conn.execute(
            """INSERT INTO scenarios
               (id, group_id, proposal_id, status, portfolio_version, inputs, results, created_at)
               VALUES (%s, 1, %s, 'READY', 0, '{}', '{}', '2026-12-03T22:00:00Z')""",
            (first + 28, proposal),
        )
        conn.execute(
            """INSERT INTO scenarios
               (id, group_id, proposal_id, status, portfolio_version, inputs, created_at)
               SELECT id, 1, %s, 'QUEUED', 0, '{}',
                      CASE WHEN id IN (%s, %s) THEN '2026-12-03T21:00:00Z'
                           ELSE '2026-12-03T20:00:00Z' END::timestamptz
               FROM generate_series(%s::bigint, %s::bigint) AS id""",
            (proposal, first + 1, first + 2, first, first + 27),
        )
        conn.execute(
            """INSERT INTO outbox (kind, scenario_id)
               SELECT 'analyze', id FROM scenarios WHERE status = 'QUEUED'""",
        )

    api = operator_app(portfolio_db).test_client()
    response = api.get("/api/scenarios", base_url=HOST)
    assert response.status_code == 200
    rows = response.json["scenarios"]
    assert [row["scenarioId"] for row in rows] == [
        str(first + offset) for offset in (2, 1, *range(27, 4, -1))
    ]
    assert rows[0] == {
        "scenarioId": str(first + 2), "proposalId": str(proposal),
        "analysisStatus": "QUEUED", "createdAt": "2026-12-03T21:00:00+00:00",
        "needsReview": False,
    }
    assert api.get("/api/scenarios", base_url="http://example.test").status_code == 400


def test_inspect_repeatedly_without_charging_and_keep_finding_after_restart(client, portfolio_db):
    with live_provider(CONTROL) as provider:
        scenario = unresolved(client, portfolio_db, provider, captured=True)["scenarioId"]
        saved = service(portfolio_db, provider).record(scenario, "demo-operator")
        api = operator_app(portfolio_db, provider).test_client()
        path = f"/api/scenarios/{scenario}"
        first = api.get(path, base_url=HOST)
        assert first.status_code == 200
        assert first.headers["Cache-Control"] == "no-store"
        assert first.json["provider"]["status"] == "CAPTURED"
        assert first.json["provider"]["chargeCount"] == 1
        assert api.get(path, base_url=HOST).json["provider"] == first.json["provider"]
        assert first.json["savedFinding"]["disposition"] == "CONFIRMED_CAPTURED"
        assert "test-inspection" not in first.get_data(as_text=True)
        assert api.post(path, base_url=HOST).status_code == 405

    unavailable = api.get(path, base_url=HOST)
    assert unavailable.status_code == 200
    assert unavailable.json["provider"] == {"status": "UNAVAILABLE"}
    assert unavailable.json["savedFinding"] == first.json["savedFinding"]
    assert api.get("/api/scenarios", base_url=HOST).json["scenarios"][0]["needsReview"]

    with live_provider(CONTROL) as restarted:
        missing = operator_app(portfolio_db, restarted).test_client().get(path, base_url=HOST)
        assert missing.status_code == 200
        assert missing.json["provider"]["status"] == "MISSING"
        assert missing.json["provider"]["providerInstance"] != saved["evidence"]["providerInstance"]
        assert missing.json["savedFinding"] == first.json["savedFinding"]


def test_inspection_exposes_hold_and_void_only_for_metered_scenarios(client, portfolio_db):
    proposal = draft(client).json["proposalId"]
    scenario = admit(client, proposal).json["scenarioId"]
    with psycopg.connect(portfolio_db) as conn:
        legacy = conn.execute(
            """INSERT INTO scenarios
               (group_id, proposal_id, status, portfolio_version, inputs, results)
               VALUES (1, %s, 'READY', 0, '{}', '{}') RETURNING id""",
            (proposal,),
        ).fetchone()[0]
    with live_provider(CONTROL) as provider:
        api = operator_app(portfolio_db, provider).test_client()
        path = f"/api/scenarios/{scenario}"
        for identifier in (str(legacy), "-1", "abc", str(2**63)):
            assert api.get(f"/api/scenarios/{identifier}", base_url=HOST).status_code == 404
        assert http(provider, "/snapshots", {}, {
            "X-Api-Key": "test-plan", "Idempotency-Key": f"scenario-{scenario}",
        })[0] == 200
        held = api.get(path, base_url=HOST)
        assert held.json["provider"]["status"] == "HELD"
        assert held.json["savedFinding"] is None
        assert http(provider, "/voids", {"snapshotKey": f"scenario-{scenario}"}, {
            "X-Api-Key": "test-plan", "Idempotency-Key": f"void-{scenario}",
        })[0] == 200
        voided = api.get(path, base_url=HOST)
        assert voided.json["provider"]["status"] == "VOIDED"
        assert voided.json["provider"]["chargeCount"] == 0


@contextmanager
def live_operator(db, provider):
    with make_server("127.0.0.1", 0, operator_app(db, provider), threaded=True) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"{HOST}:{server.server_port}"
        finally:
            server.shutdown()
            thread.join(timeout=5)


@pytest.mark.browser
def test_browser_selects_and_refreshes_the_right_scenario(page, client, portfolio_db):
    with live_provider(CONTROL) as provider, live_operator(portfolio_db, provider) as origin:
        page.goto(origin)
        expect(page.get_by_text("No metered scenarios yet.")).to_be_visible()

        proposal = draft(client).json["proposalId"]
        captured = admit(client, proposal).json["scenarioId"]
        voided = admit(client, proposal, key="analysis-2").json["scenarioId"]
        for scenario, operation in ((captured, "capture"), (voided, "void")):
            assert http(provider, "/snapshots", {}, {
                "X-Api-Key": "test-plan", "Idempotency-Key": f"scenario-{scenario}",
            })[0] == 200
            assert http(provider, f"/{operation}s", {"snapshotKey": f"scenario-{scenario}"}, {
                "X-Api-Key": "test-plan", "Idempotency-Key": f"{operation}-{scenario}",
            })[0] == 200

        page.reload()
        newer = page.get_by_role("button", name=f"Scenario #{voided}")
        older = page.get_by_role("button", name=f"Scenario #{captured}")
        expect(newer).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_text("No unit charged", exact=True)).to_be_visible()

        older.press("Enter")
        expect(page.get_by_text("1 plan unit charged", exact=True)).to_be_visible()
        refresh = page.get_by_role("button", name="Refresh provider")
        old_url = f"{origin}/api/scenarios/{captured}"
        with page.expect_response(old_url) as response:
            refresh.press("Enter")
        assert response.value.json()["provider"]["chargeCount"] == 1
        expect(page.get_by_text(f"scenario-{captured}", exact=True)).to_be_visible()

        delayed = []
        page.evaluate(
            """url => {
                const parseJson = Response.prototype.json;
                Response.prototype.json = function () {
                    const parsed = parseJson.call(this);
                    if (this.url === url) {
                        // The timer follows the application's response-body promise handlers.
                        parsed.then(() => setTimeout(() => console.info("Delayed evidence consumed"), 0));
                    }
                    return parsed;
                };
            }""",
            old_url,
        )
        page.route(old_url, lambda route: delayed.append((route, route.fetch())), times=1)
        refresh.click()
        expect(page.get_by_text("Checking provider…")).to_be_visible()
        newer.click()
        expect(page.get_by_text("No unit charged", exact=True)).to_be_visible()
        request, actual_response = delayed[0]
        with page.expect_console_message(lambda message: message.text == "Delayed evidence consumed"):
            request.fulfill(response=actual_response)
        expect(newer).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_text(f"scenario-{voided}", exact=True)).to_be_visible()
        expect(page.get_by_text("1 plan unit charged", exact=True)).to_have_count(0)
