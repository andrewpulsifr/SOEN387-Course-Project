"""Real Chromium drives the ClearFolio workspace controls (ticket #24).

Course: Ch. 5 §5.5 (test at the client's public boundary) and Ch. 8 §§8.2-8.5
(identity verified on every request, authorization from current membership).
Chromium operates the real selectors, buttons, disclosure and link of the
`frontend/` client; every request reaches the production app factory in a
separate process (`live_server`) with explicit demo mode, on a disposable
seeded PostgreSQL database. Visible values are compared with the captured
HTTP responses, the contract schema and an SQL readback.

Network control is used only where the spec allows it: to hold a response
so the loading state and an obsolete, late response can be observed. The
portfolio data always comes from the real service.

Rows WS-01 to WS-17 of `docs/control-inventory.md` are executed here.
Missing packages or browsers fail; nothing here is ever skipped.
"""

import re

import psycopg
import pytest

try:
    import pytest_playwright  # noqa: F401 (the plugin supplies the page fixture)
    from playwright.sync_api import Error as PlaywrightError, expect
except ImportError as exc:  # pragma: no cover - exercised only on a broken setup
    pytest.fail(
        f"Browser tests need the pinned Playwright stack ({exc}). Run "
        "`python3 -m pip install -r requirements-test.txt`, "
        "`python3 -m pip install pytest-playwright` and "
        "`python3 -m playwright install chromium`.",
        pytrace=False,
    )

from demo_browser import (
    click_control, open_portfolio as open_workspace, select_account, select_control,
)
from clearfolio.db.seed import seed
from contract import validate_response
from live_server import approve_proposal, live_server, request_json, wait_scenario
from test_browser_swagger import CAPTURE_OPTIONS, click_and_capture

SEEDED_PROFILES = [
    "g1-member", "g1-approver1", "g1-approver2", "g1-outsider",
    "g2-member", "g2-approver1", "g2-approver2", "g2-outsider",
]
# Chromium logs every non-2xx fetch; the 401/404 demonstrations are planned.
EXPECTED_CONSOLE = re.compile(r"status of (401|404) \((UNAUTHORIZED|NOT FOUND)\)", re.IGNORECASE)


def portfolio_rows(url, group):
    """Independent SQL readback of one group's live portfolio."""
    with psycopg.connect(url) as conn:
        cash, version = conn.execute(
            "SELECT cash_cents, version FROM portfolios WHERE group_id = %s", (group,)).fetchone()
        holdings = conn.execute(
            "SELECT security_id, quantity FROM holdings WHERE group_id = %s ORDER BY 1",
            (group,)).fetchall()
        ledger = conn.execute("SELECT count(*) FROM ledger_transactions").fetchone()[0]
    return {"cash_cents": cash, "version": version, "holdings": holdings, "ledger": ledger}


def shown_portfolio(page):
    """Rendered portfolio snapshot, including when its page is inactive."""
    expect(page.locator("#portfolio")).to_have_attribute("aria-busy", "false")
    expect(page.locator("#portfolio-version")).to_have_text(re.compile(r"^\d+$"))
    version = int(page.locator("#portfolio-version").inner_text())
    expect(page.locator("#portfolio-history-state")).to_contain_text(f"version {version}.")
    rows = page.locator("#holdings-body tr")
    holdings = [(rows.nth(i).locator("th").inner_text(),
                 int(rows.nth(i).locator("td").inner_text())) for i in range(rows.count())]
    if page.locator("#portfolio").is_visible():
        expect(page.locator("#portfolio-view")).to_be_visible()
        if holdings:
            expect(page.locator("#no-holdings")).to_be_hidden()
        else:
            expect(page.locator("#no-holdings")).to_be_visible()
    return (page.locator("#portfolio-cash").inner_text(),
            version,
            holdings,
            page.locator("#no-holdings").evaluate("element => !element.hidden"))


def expect_matches_database(page, url, group):
    state = portfolio_rows(url, group)
    cash = f"CAD {state['cash_cents'] // 100}.{state['cash_cents'] % 100:02d}"
    assert shown_portfolio(page) == (cash, state["version"], state["holdings"],
                                     not state["holdings"])


def select_context(page, origin, *, group=None, profile=None):
    """Change a selector and return the portfolio response that change caused."""
    target = group if group is not None else (
        profile[1] if profile else page.locator("#group").input_value())
    with page.expect_response(f"{origin}/groups/{target}/portfolio/history") as info:
        if group is not None:
            select_control(page, "#group", group)
        else:
            select_account(page, profile)
    return info.value


def demo_tokens(page, origin):
    """Tokens held in test memory only, to prove they never leak into the page."""
    from clearfolio.auth import TokenAuth
    return [TokenAuth.from_environment().mint(subject) for subject in SEEDED_PROFILES]


def assert_no_token_leak(page, tokens):
    leaked = page.evaluate(
        """tokens => {
            const text = document.documentElement.outerHTML + document.body.innerText;
            const stored = [localStorage, sessionStorage].flatMap(s =>
                Object.keys(s).map(k => k + '=' + s.getItem(k))).join('\\n');
            return tokens.some(t => text.includes(t) || stored.includes(t));
        }""",
        tokens,
    )
    assert not leaked, "a demo token reached the DOM or browser storage"


@pytest.fixture
def demo_origin(fresh_db):
    seed(fresh_db)
    config = {"DEMO_MODE": True, "DEMO_LAUNCH_ID": "browser-test",
              "PRICE_FIXTURE": "prices-demo-v2"}
    with live_server(fresh_db, config=config) as url:
        yield url


@pytest.fixture
def evidence(page):
    seen = {"console": [], "failed": [], "origins": set()}
    page.on("console", lambda m: m.type == "error" and seen["console"].append(m.text))
    page.on("requestfailed", lambda r: seen["failed"].append(r.url))
    page.on("request", lambda r: seen["origins"].add(re.match(r"^\w+://[^/]+", r.url)[0]))
    return seen


def assert_clean_evidence(evidence, origin, aborted=()):
    assert evidence["origins"] == {origin}, evidence["origins"]
    assert [u for u in evidence["failed"] if u not in aborted] == []
    unexpected = [t for t in evidence["console"] if not EXPECTED_CONSOLE.search(t)]
    assert unexpected == [], unexpected


@pytest.fixture(autouse=True)
def captures_off(pytestconfig, browser_name):
    assert browser_name == "chromium", "ticket #24 requires Chromium"
    for option in CAPTURE_OPTIONS:
        assert pytestconfig.getoption(option) == "off", f"--{option} must stay off"


@pytest.mark.browser
def test_selectors_refresh_and_details_show_real_verdicts(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    assert portfolio_rows(fresh_db, 1) == {
        "cash_cents": 10000, "version": 0, "holdings": [("A", 1)], "ledger": 0}

    # WS-01: a fresh tab opens as the Group 1 member and reads the live portfolio.
    with page.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
        open_workspace(page, demo_origin)
    response = info.value
    assert response.status == 200
    validate_response("get", "/groups/{g}/portfolio/history", 200, response.json())
    assert response.request.header_value("authorization").startswith("Bearer ")
    expect(page.locator("#group")).to_have_value("1")
    expect(page.locator("#profile")).to_have_value("g1-member")
    options = page.locator("#profile option")
    assert [options.nth(i).get_attribute("value") for i in range(options.count())] == ["g1-member"]
    expect(page.locator("#portfolio-heading")).to_have_text("Group 1 portfolio")
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    assert shown_portfolio(page) == ("CAD 100.00", 0, [("A", 1)], False)
    expect_matches_database(page, fresh_db, 1)
    expect(page.locator("#session-status")).to_contain_text("expires at")
    expect(page.locator("#credentials")).to_be_hidden()
    expect(page.locator(".wordmark")).to_have_text("ClearFolio")

    # WS-02: Refresh portfolio shows a loading state, then the changed live data.
    # The change is a real SELL 1 A committed by an approver through the API.
    status, proposal = request_json(demo_origin, "/groups/1/proposals", "g1-member",
                                    {"side": "SELL", "securityId": "A", "quantity": 1})
    assert status == 201
    status, accepted = request_json(
        demo_origin, f"/groups/1/proposals/{proposal['proposalId']}/scenarios", "g1-member",
        {})
    assert wait_scenario(demo_origin, accepted, "g1-member")[1]["status"] == "READY"
    assert status == 202
    approve_proposal(demo_origin, proposal["proposalId"])
    status, _ = request_json(
        demo_origin, f"/groups/1/proposals/{proposal['proposalId']}/commit", "g1-member",
        {"scenarioId": accepted["scenarioId"], "expectedVersion": 0}, key="ws-02")
    assert status == 201
    held = []
    page.route("**/groups/1/portfolio/history", lambda route: held.append(route))
    page.click("#refresh-portfolio")
    expect(page.locator("#refresh-portfolio")).to_be_disabled()
    expect(page.locator("#portfolio")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#portfolio-status")).to_contain_text("Loading Group 1 as g1-member")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    with page.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
        held[0].continue_()
    assert info.value.status == 200
    page.unroute("**/groups/1/portfolio/history")
    expect(page.locator("#refresh-portfolio")).to_be_enabled()
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 200.00")
    assert shown_portfolio(page) == ("CAD 200.00", 1, [], True)
    expect(page.locator("#no-holdings")).to_have_text("No holdings. This group holds cash only.")
    expect_matches_database(page, fresh_db, 1)
    assert portfolio_rows(fresh_db, 1)["ledger"] == 1

    # WS-03 (expected error demo): Group 2 as g1-member is a real cross-group 404;
    # the profile selector does not follow the group selector.
    response = select_context(page, demo_origin, group="2")
    assert response.status == 404
    validate_response("get", "/groups/{g}/portfolio/history", 404, response.json())
    expect(page.locator("#profile")).to_have_value("g1-member")
    expect(page.locator("#portfolio-error-heading")).to_have_text(
        "404 NOT_FOUND: not visible to g1-member")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    expect(page.locator("#portfolio-cash")).to_have_text("")

    # WS-04: g2-member on Group 2; the group selector does not follow the profile.
    response = select_context(page, demo_origin, profile="g2-member")
    assert response.status == 200
    expect(page.locator("#group")).to_have_value("2")
    expect(page.locator("#portfolio-error")).to_be_hidden()
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    assert shown_portfolio(page) == ("CAD 100.00", 0, [], True)
    expect_matches_database(page, fresh_db, 2)

    # WS-05: sign-out hides the workspace; the cookie never authorizes domain reads.
    select_account(page, "")
    expect(page.locator("#workspace")).to_be_hidden()
    response = page.request.get(demo_origin + "/groups/2/portfolio/history")
    assert response.status == 401

    # WS-06: every seeded identity against its own group: members and approvers
    # read it, outsiders get the real 404. Labels never decide the outcome.
    for subject in SEEDED_PROFILES:
        group = subject[1]
        response = select_context(page, demo_origin, profile=subject)
        if subject.endswith("outsider"):
            assert response.status == 404, subject
            expect(page.locator("#portfolio-error-heading")).to_contain_text("404 NOT_FOUND")
            expect(page.locator("#portfolio-view")).to_be_hidden()
        else:
            assert response.status == 200, subject
            expect(page.locator("#portfolio-view")).to_be_visible()
            expect_matches_database(page, fresh_db, int(group))

    # WS-07: the details disclosure shows the sanitized last request and result.
    details = page.locator("#request-details")
    expect(page.locator("#details-list")).to_be_hidden()
    response = click_and_capture(page, page.locator("#refresh-portfolio"),
                                 demo_origin + "/groups/2/portfolio/history")
    page.click("#request-details summary")
    expect(details).to_have_attribute("open", "")
    expect(page.locator("#detail-request")).to_have_text("GET /groups/2/portfolio/history")
    expect(page.locator("#detail-identity")).to_have_text("g2-outsider")
    expect(page.locator("#detail-authorization")).to_have_text("Bearer token sent (value hidden)")
    expect(page.locator("#detail-status")).to_have_text(re.compile(r"^404 "))
    expect(page.locator("#detail-request-id")).to_have_text(response.headers["x-request-id"])
    assert '"code": "NOT_FOUND"' in page.locator("#detail-body").inner_text()
    page.click("#request-details summary")
    expect(page.locator("#details-list")).to_be_hidden()

    # WS-08: the API docs link opens the bundled Swagger UI in a new tab.
    with page.context.expect_page() as popup_info:
        click_control(page, "#api-docs")
    docs = popup_info.value
    docs.wait_for_load_state()
    assert docs.url == demo_origin + "/docs"
    expect(docs.locator("#operations-portfolio-getPortfolio")).to_be_visible()
    docs.close()

    # Nothing changed except the one real commit made for WS-02.
    assert portfolio_rows(fresh_db, 1)["ledger"] == 1
    assert portfolio_rows(fresh_db, 2) == {
        "cash_cents": 10000, "version": 0, "holdings": [], "ledger": 1}
    assert_no_token_leak(page, tokens)
    page.screenshot(path=tmp_path / "workspace-desktop.png", full_page=True)
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_tabs_keep_their_own_context_and_late_responses_never_render(
    page, demo_origin, fresh_db, evidence,
):
    tokens = demo_tokens(page, demo_origin)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(page, demo_origin)
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")

    # WS-09: a second tab changes only its own context, and keeps it on reload.
    other = page.context.browser.new_context().new_page()
    other.on("console", lambda m: m.type == "error" and evidence["console"].append(m.text))
    with other.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(other, demo_origin)
    select_context(other, demo_origin, group="2")
    select_context(other, demo_origin, profile="g2-approver1")
    expect(other.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    assert shown_portfolio(other) == ("CAD 100.00", 0, [], True)
    with other.expect_response(demo_origin + "/groups/2/portfolio/history") as info:
        other.reload()
    assert info.value.status == 200
    expect(other.locator("#group")).to_have_value("2")
    expect(other.locator("#profile")).to_have_value("g2-approver1")
    expect(other.locator("#no-holdings")).to_be_visible()
    # The first tab is untouched and re-reads its own context.
    expect(page.locator("#group")).to_have_value("1")
    expect(page.locator("#profile")).to_have_value("g1-member")
    with page.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
        page.reload()
    assert info.value.status == 200
    expect(page.locator("#profile")).to_have_value("g1-member")
    assert shown_portfolio(page) == ("CAD 100.00", 0, [("A", 1)], False)
    assert_no_token_leak(other, tokens)
    other.close()

    # WS-10: a deliberately delayed Group 1 response arrives after the context
    # moved to Group 2; the sheet shows only the Group 2 result.
    held = []
    page.route("**/groups/1/portfolio/history", lambda route: held.append(route))
    page.click("#refresh-portfolio")
    expect(page.locator("#portfolio-status")).to_contain_text("Loading Group 1")
    response = select_context(page, demo_origin, group="2")
    assert response.status == 404  # g1-member is still the profile: real cross-group 404
    response = select_context(page, demo_origin, profile="g2-member")
    assert response.status == 200
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    late = held[0].request.url
    try:
        held[0].continue_()  # the page aborted it; the service still answers if it can
    except PlaywrightError:  # an aborted request may refuse continuation
        pass
    page.unroute("**/groups/1/portfolio/history")
    expect(page.locator("#portfolio-heading")).to_have_text("Group 2 portfolio")
    expect(page.locator("#detail-request")).to_have_text("GET /groups/2/portfolio/history")
    assert shown_portfolio(page) == ("CAD 100.00", 0, [], True)
    expect(page.locator("#portfolio-error")).to_be_hidden()
    assert_no_token_leak(page, tokens)

    # WS-10, guard without abort: in a tab whose AbortController cannot cancel,
    # the obsolete Group 1 response is really delivered, then ignored because
    # its context generation is no longer current.
    guarded = page.context.browser.new_context().new_page()
    guarded.add_init_script("AbortController.prototype.abort = function () {};")
    with guarded.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(guarded, demo_origin)
    expect(guarded.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    held = []
    guarded.route("**/groups/1/portfolio/history", lambda route: held.append(route))
    guarded.click("#refresh-portfolio")
    expect(guarded.locator("#portfolio-status")).to_contain_text("Loading Group 1")
    assert select_context(guarded, demo_origin, group="2").status == 404
    assert select_context(guarded, demo_origin, profile="g2-member").status == 200
    expect(guarded.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    with guarded.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
        held[0].continue_()
    delivered = info.value
    assert delivered.status == 200 and delivered.json()["snapshot"]["holdings"] == [
        {"securityId": "A", "quantity": 1}]
    delivered.finished()
    guarded.unroute("**/groups/1/portfolio/history")
    # Let the page's promise chain for the late response run to completion.
    guarded.evaluate("() => new Promise(r => setTimeout(r, 100))")
    expect(guarded.locator("#portfolio-heading")).to_have_text("Group 2 portfolio")
    expect(guarded.locator("#detail-request")).to_have_text("GET /groups/2/portfolio/history")
    assert shown_portfolio(guarded) == ("CAD 100.00", 0, [], True)
    expect(guarded.locator("#portfolio-error")).to_be_hidden()
    guarded.close()
    # Reload can abort the previous document's no-store bootstrap even after
    # its JSON was consumed. Its replacement still authenticated above.
    assert_clean_evidence(evidence, demo_origin, aborted=(late, demo_origin + "/demo/bootstrap"))


@pytest.mark.browser
def test_failure_states_clear_the_view_and_recover(page, demo_origin, fresh_db, evidence):
    """Targeted response control for states a healthy service cannot produce."""
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(page, demo_origin)
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    route = "**/groups/1/portfolio/history"

    def recover():
        page.unroute(route)
        with page.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
            page.click("#refresh-portfolio")
        assert info.value.status == 200
        expect(page.locator("#portfolio-error")).to_be_hidden()
        expect_matches_database(page, fresh_db, 1)

    # WS-14: a request that gets no response, then recovery by refresh.
    page.route(route, lambda r: r.abort())
    page.click("#refresh-portfolio")
    expect(page.locator("#portfolio-error-heading")).to_have_text("No response")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    expect(page.locator("#refresh-portfolio")).to_be_enabled()
    expect(page.locator("#detail-status")).to_have_text("no response")
    recover()

    # WS-15: a 200 whose body is not a portfolio is refused, never rendered.
    page.route(route, lambda r: r.fulfill(status=200, json={"groupId": 1, "cashCad": 100}))
    page.click("#refresh-portfolio")
    expect(page.locator("#portfolio-error-heading")).to_have_text("Invalid response")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    expect(page.locator("#portfolio-cash")).to_have_text("")
    recover()

    # WS-16: a contract 503 is explained, with the view cleared.
    body = {"code": "SERVICE_UNAVAILABLE", "message": "The service is temporarily unavailable."}
    validate_response("get", "/groups/{g}/portfolio/history", 503, body)
    page.route(route, lambda r: r.fulfill(status=503, json=body))
    page.click("#refresh-portfolio")
    expect(page.locator("#portfolio-error-heading")).to_have_text(
        "503 SERVICE_UNAVAILABLE: service unavailable")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    recover()

    # WS-17: unavailable bootstrap leaves the workspace closed, and reload recovers.
    page.route("**/demo/bootstrap", lambda r: r.abort())
    page.reload()
    expect(page.locator("#credentials-status")).to_contain_text(
        "The demo session could not be loaded (network error)")
    expect(page.locator("#workspace")).to_be_hidden()
    page.unroute("**/demo/bootstrap")
    with page.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
        page.reload()
    assert info.value.status == 200
    expect(page.locator("#profile option")).to_have_count(1)
    expect(page.locator("#session-status")).to_contain_text("expires at")

    # Only the deliberately aborted requests failed; the network-error console
    # lines belong to those planned aborts.
    planned = {demo_origin + "/groups/1/portfolio/history", demo_origin + "/demo/bootstrap"}
    assert set(evidence["failed"]) <= planned and evidence["failed"]
    evidence["console"] = [t for t in evidence["console"] if "net::ERR_FAILED" not in t
                           and "status of 503" not in t]
    assert_clean_evidence(evidence, demo_origin, aborted=planned)


@pytest.mark.browser
def test_expired_credentials_explain_recovery_and_narrow_layout_stacks(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    # WS-11: session expiry hides protected content and offers sign-in again.
    page.clock.install()
    open_workspace(page, demo_origin)
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    status = page.locator("#credentials-status")
    expect(page.locator("#session-status")).to_contain_text("expires at")
    page.clock.fast_forward("01:00:05")
    expect(status).to_contain_text("Session expired")
    expect(page.locator("#workspace")).to_be_hidden()
    expect(page.locator("#sign-in-form")).to_be_visible()
    page.screenshot(path=tmp_path / "workspace-expired.png", full_page=True)

    # WS-12: sign-in fields retain visible keyboard focus and fit a narrow window.
    page.locator("#username").focus()
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "passcode"
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("#demo-tools summary").click()
    for selector in ("#username", "#passcode", "#sign-in", "#api-docs"):
        box = page.locator(selector).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 390, selector
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=tmp_path / "workspace-narrow.png", full_page=True)
    assert_clean_evidence(evidence, demo_origin)

@pytest.mark.browser
def test_ordinary_startup_keeps_demo_mode_off(page, fresh_db, evidence):
    seed(fresh_db)
    with live_server(fresh_db) as origin:
        # WS-13: ordinary deployments expose neither sign-in nor bootstrap.
        page.goto(origin + "/")
        expect(page.locator("#credentials-status")).to_contain_text("Demo mode is off")
        expect(page.locator("#sign-in-form")).to_be_hidden()
        expect(page.locator("#workspace")).to_be_hidden()
        assert page.request.get(origin + "/demo/bootstrap").status == 404
        assert_clean_evidence(evidence, origin)


EXECUTED_ROWS = {
    **{row: test_selectors_refresh_and_details_show_real_verdicts
       for row in ("WS-01", "WS-02", "WS-03", "WS-04", "WS-05", "WS-06", "WS-07", "WS-08")},
    **{row: test_tabs_keep_their_own_context_and_late_responses_never_render
       for row in ("WS-09", "WS-10")},
    **{row: test_expired_credentials_explain_recovery_and_narrow_layout_stacks
       for row in ("WS-11", "WS-12")},
    "WS-13": test_ordinary_startup_keeps_demo_mode_off,
    **{row: test_failure_states_clear_the_view_and_recover
       for row in ("WS-14", "WS-15", "WS-16", "WS-17")},
}
