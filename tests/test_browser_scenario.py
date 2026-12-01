"""Real Chromium creates and reads a historical scenario through Swagger UI (#23).

Course: Ch. 2 §2.8, listing 2.3 (`schema_for`): validate the running service's
actual responses against the contract; Ch. 5 §5.5: test at the client's public
boundary; Ch. 6: the saved snapshot is read back from the database. Extended
from #22's read-only baseline to the scenario write path: Chromium clicks the
existing Swagger UI controls, the requests reach the production app factory in
a separate process configured with prices-demo-v2, and the data sits in a
disposable seeded PostgreSQL database. The history is checked against the
ticket's independent literals and against an SQL readback of the stored JSON.

No new workspace controls exist in this slice; rows SW-07 to SW-09 of
`docs/control-inventory.md` are the Swagger controls this case executes.
Missing packages or browsers fail; nothing here is ever skipped.
"""

import json

import psycopg
import pytest

try:
    import pytest_playwright  # noqa: F401 (the plugin supplies the page fixture)
    from playwright.sync_api import expect
except ImportError as exc:  # pragma: no cover - exercised only on a broken setup
    pytest.fail(
        f"Browser tests need the pinned Playwright stack ({exc}). Run "
        "`python3 -m pip install -r requirements-test.txt`, "
        "`python3 -m pip install pytest-playwright` and "
        "`python3 -m playwright install chromium`.",
        pytrace=False,
    )

from clearfolio.auth import TokenAuth
from clearfolio.db.seed import seed
from contract import validate_response
from live_server import live_server, wait_scenario
from test_browser_swagger import (
    CAPTURE_OPTIONS, assert_token_not_stored, click_and_capture, token_only_inside_masked_curl,
)

# Ticket #23 literals for BUY 1 B under prices-demo-v2 (independent of the code):
# final growth index, mean, full-window volatility, last-20 rolling volatility.
EXPECTED = {
    "current": (102.03675505890406504774, 0.00038639951380095093820748,
                0.010113493402141265753738, 0.0071130860785114424615924),
    "proposed": (104.12526543335814410642, 0.00070111497467357772764389,
                 0.0074432226491648297692489, 0.0054607465988065103163374),
}
TERMS = {"side": "BUY", "securityId": "B", "quantity": 1}


def operation(page, tag, operation_id):
    return page.locator(f"#operations-{tag}-{operation_id}")


def open_try_it_out(block):
    """Expand the operation disclosure and switch it to the editable form."""
    block.locator(".opblock-summary").click()
    try_out = block.get_by_role("button", name="Try it out")
    expect(try_out).to_be_enabled()
    try_out.click()
    expect(block.get_by_role("button", name="Execute")).to_be_visible()


def shown_response(block):
    """Status and JSON body Swagger UI renders under 'Server response'."""
    row = block.locator(".live-responses-table tbody tr.response")
    status = int(row.locator(".response-col_status").inner_text().strip())
    body = row.locator(".response-col_description pre").first.inner_text()
    return status, json.loads(body)


def stored(url):
    with psycopg.connect(url) as conn:
        proposals = conn.execute(
            "SELECT id, side, security_id, quantity, state FROM proposals ORDER BY id").fetchall()
        scenarios = conn.execute(
            "SELECT id, proposal_id, status, portfolio_version, results FROM scenarios ORDER BY id"
        ).fetchall()
        portfolio = conn.execute(
            "SELECT cash_cents, version FROM portfolios WHERE group_id = 1").fetchone()
        ledger = conn.execute("SELECT count(*) FROM ledger_transactions").fetchone()[0]
    return {"proposals": proposals, "scenarios": scenarios, "portfolio": portfolio,
            "ledger": ledger}


@pytest.fixture
def demo_origin(fresh_db):
    seed(fresh_db)
    with live_server(fresh_db, config={"PRICE_FIXTURE": "prices-demo-v2"}) as url:
        yield url


@pytest.mark.browser
def test_swagger_creates_and_reads_a_saved_historical_scenario(
    page, demo_origin, fresh_db, browser_name, pytestconfig, tmp_path,
):
    assert browser_name == "chromium", "ticket #23 requires Chromium"
    for option in CAPTURE_OPTIONS:
        assert pytestconfig.getoption(option) == "off", f"--{option} must stay off"
    console_errors, failed = [], []
    page.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
    page.on("requestfailed", lambda r: failed.append(r.url))
    token = TokenAuth.from_environment().mint("g1-member")  # memory only
    before = stored(fresh_db)
    assert before == {"proposals": [], "scenarios": [], "portfolio": (10000, 0), "ledger": 0}

    page.goto(demo_origin + "/docs")
    page.locator(".auth-wrapper button.authorize").click()
    dialog = page.locator(".dialog-ux .modal-ux")
    dialog.get_by_role("textbox", name="auth-bearer-value").fill(token)
    bearer = dialog.locator("form").filter(has_text="bearerAuth (http, Bearer)")
    bearer.get_by_role("button", name="Apply credentials").click()
    bearer.get_by_role("button", name="Close", exact=True).click()
    expect(dialog).to_be_hidden()

    # SW-07: draft BUY 1 B through createProposal's form.
    create = operation(page, "proposals", "createProposal")
    open_try_it_out(create)
    create.locator("input[placeholder='g']").fill("1")
    create.locator("textarea.body-param__text").fill(json.dumps(TERMS))
    response = click_and_capture(page, create.get_by_role("button", name="Execute"),
                                 demo_origin + "/groups/1/proposals")
    assert response.status == 201
    proposal = response.json()
    validate_response("post", "/groups/{g}/proposals", 201, proposal)
    assert shown_response(create) == (201, proposal)
    proposal_id = proposal["proposalId"]
    assert stored(fresh_db)["proposals"] == [(proposal_id, "BUY", "B", 1, "DRAFT")]

    # SW-08: request the scenario for that proposal.
    request = operation(page, "scenarios", "requestScenario")
    open_try_it_out(request)
    request.locator("input[placeholder='g']").fill("1")
    request.locator("input[placeholder='p']").fill(str(proposal_id))
    response = click_and_capture(
        page, request.get_by_role("button", name="Execute"),
        f"{demo_origin}/groups/1/proposals/{proposal_id}/scenarios")
    assert response.status == 202
    accepted = response.json()
    validate_response("post", "/groups/{g}/proposals/{p}/scenarios", 202, accepted)
    assert response.headers["location"] == accepted["statusUrl"]
    assert shown_response(request) == (202, accepted)
    assert wait_scenario(demo_origin, accepted)[1]["status"] == "READY"
    rows = stored(fresh_db)["scenarios"]
    assert [row[:4] for row in rows] == [(accepted["scenarioId"], proposal_id, "READY", 0)]
    assert len(rows[0][4]["history"]["points"]) == 61

    # SW-09: read the scenario; the history is the saved one and matches the literals.
    read = operation(page, "scenarios", "getScenario")
    open_try_it_out(read)
    read.locator("input[placeholder='g']").fill("1")
    read.locator("input[placeholder='s']").fill(str(accepted["scenarioId"]))
    response = click_and_capture(page, read.get_by_role("button", name="Execute"),
                                 demo_origin + accepted["statusUrl"])
    assert response.status == 200
    body = response.json()
    validate_response("get", "/groups/{g}/scenarios/{s}", 200, body)
    assert shown_response(read) == (200, body)
    assert body["fixtureVersion"] == "prices-demo-v2"
    assert {k: v for k, v in body.items() if k != "scenarioId"} == rows[0][4]
    points = body["history"]["points"]
    assert (points[0]["date"], points[20]["date"], points[-1]["date"]) == (
        "2026-09-01", "2026-09-21", "2026-10-31")
    for view, (index, mean, volatility, rolling) in EXPECTED.items():
        assert [p[view]["rollingVolatility"] for p in points[:20]] == [None] * 20
        assert points[-1][view]["growthIndex"] == pytest.approx(index, rel=0, abs=1e-12)
        assert points[-1][view]["rollingVolatility"] == pytest.approx(rolling, rel=0, abs=1e-12)
        assert body[view]["meanDailyReturn"] == pytest.approx(mean, rel=0, abs=1e-12)
        assert body[view]["volatility"] == pytest.approx(volatility, rel=0, abs=1e-12)

    # Requesting and reading a scenario never touches the portfolio or ledger.
    after = stored(fresh_db)
    assert (after["portfolio"], after["ledger"]) == ((10000, 0), 0)

    contained = token_only_inside_masked_curl(page, token)
    assert contained, "token rendered outside the masked curl blocks"
    shot = tmp_path / "swagger-scenario.png"
    page.screenshot(path=shot, full_page=True, mask=[page.locator(".curl-command")])
    assert shot.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert_token_not_stored(page, token)
    assert failed == []
    assert console_errors == []


EXECUTED_ROWS = {
    row: test_swagger_creates_and_reads_a_saved_historical_scenario
    for row in ("SW-07", "SW-08", "SW-09")
}
