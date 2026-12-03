"""One Portfolio series through the shared chart controls in real Chromium."""

import pytest
from playwright.sync_api import expect

from contract import validate_response
from demo_browser import open_portfolio, select_account
from live_server import approve_proposal
from test_browser_analysis import analyze
from test_browser_commit import commit_ok
from test_browser_proposals import create
from test_browser_workspace import (  # noqa: F401
    demo_origin, portfolio_rows, shown_portfolio, assert_no_token_leak, demo_tokens,
)
from test_history import EXPECTED
from test_portfolio_history import PATH, effects


def read_history(page, origin, action):
    with page.expect_response(origin + "/groups/1/portfolio/history") as info:
        action()
    assert info.value.status == 200
    body = info.value.json()
    validate_response("get", PATH, 200, body)
    expect_history(page, body)
    return body


def expect_history(page, body):
    snapshot = body["snapshot"]
    assert shown_portfolio(page)[:3] == (f"CAD {snapshot['cashCad']}", snapshot["version"],
        [(h["securityId"], h["quantity"]) for h in snapshot["holdings"]])
    expect(page.locator("#portfolio-history-state")).to_contain_text(f"version {snapshot['version']}")
    expect(page.locator("#portfolio-history-fixture")).to_have_text(body["fixtureVersion"])
    for chart in ("growth", "risk"):
        expect(page.locator(f"#portfolio-{chart}-chart path[data-series='portfolio']")).to_have_count(1)
        expect(page.locator(f"#portfolio-{chart}-chart path[data-series='proposed']")).to_have_count(0)
    last = body["history"]["points"][-1]["portfolio"]
    assert float(page.locator("#portfolio-readout-growth-portfolio").get_attribute("data-value")) == last["growthIndex"]


@pytest.mark.browser
def test_portfolio_inspection_controls_and_narrow_layout(page, demo_origin, fresh_db, tmp_path):
    # PH-01: the one-series view is between summary and holdings, from real HTTP.
    before = effects(fresh_db)
    tokens = demo_tokens(page, demo_origin)
    body = read_history(page, demo_origin, lambda: open_portfolio(page, demo_origin))
    assert body["history"]["points"][-1]["portfolio"]["growthIndex"] == pytest.approx(EXPECTED["current"][0])
    assert page.evaluate("""() => {
      const summary = document.querySelector('#portfolio-view .figures');
      const chart = document.querySelector('#portfolio-history');
      const holdings = document.querySelector('#holdings');
      return !!(summary.compareDocumentPosition(chart) & Node.DOCUMENT_POSITION_FOLLOWING)
        && !!(chart.compareDocumentPosition(holdings) & Node.DOCUMENT_POSITION_FOLLOWING);
    }""")
    expect(page.locator("#portfolio-history-assumptions")).to_contain_text("cash has zero return")
    expect(page.locator("#portfolio-history-assumptions")).to_contain_text("not a forecast")
    # PH-02: keyboard warm-up boundary, true zero unavailable distinction.
    slider = page.locator("#portfolio-history-date")
    slider.focus()
    page.keyboard.press("Home")
    expect(page.locator("#portfolio-readout-growth-portfolio")).to_have_text("100.00")
    expect(page.locator("#portfolio-readout-risk-portfolio")).to_contain_text("unavailable")
    for _ in range(19):
        page.keyboard.press("ArrowRight")
    expect(page.locator("#portfolio-readout-date")).to_have_text("2026-09-20")
    expect(page.locator("#portfolio-readout-risk-portfolio")).to_contain_text("unavailable")
    page.keyboard.press("ArrowRight")
    expect(page.locator("#portfolio-readout-date")).to_have_text("2026-09-21")
    expect(page.locator("#portfolio-readout-risk-portfolio")).not_to_contain_text("unavailable")
    page.keyboard.press("End")
    # PH-03: pointer picks the middle date; accessible table shows every value.
    chart = page.locator("#portfolio-growth-chart")
    chart.scroll_into_view_if_needed()
    box = chart.bounding_box()
    page.mouse.click(box["x"] + (64 + 472 / 2) * box["width"] / 640,
                     box["y"] + 100 * box["width"] / 640)
    expect(page.locator("#portfolio-readout-date")).to_have_text(body["history"]["points"][30]["date"])
    page.locator("#portfolio-history-table-disclosure summary").click()
    expect(page.locator("#portfolio-history-table-body tr")).to_have_count(61)
    expect(page.locator("#portfolio-history-table-body tr").nth(19)).to_contain_text("unavailable")
    expect(page.locator("#portfolio-history-table-body tr").nth(20)).not_to_contain_text("unavailable")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="Rolling volatility").click()
    expect(page.locator("#portfolio-growth-chart")).to_be_hidden()
    expect(page.locator("#portfolio-readout-date")).to_have_text(body["history"]["points"][30]["date"])
    for selector in ("#portfolio-risk-chart", "#portfolio-history-date", "#portfolio-history-readout"):
        box = page.locator(selector).bounding_box()
        assert 0 <= box["x"] < box["x"] + box["width"] <= 390
    page.locator("#portfolio-history").screenshot(path=tmp_path / "portfolio-history-narrow.png")
    assert effects(fresh_db) == before
    assert_no_token_leak(page, tokens)


@pytest.mark.browser
def test_apply_refreshes_snapshot_and_chart_together(page, demo_origin, fresh_db):
    # PH-04: actual provider-backed scenario, independent approval, author Apply.
    before = read_history(page, demo_origin, lambda: open_portfolio(page, demo_origin))
    page.get_by_role("link", name="Proposals", exact=True).click()
    p = create(page, fresh_db, side="SELL", security="A", quantity="1").json()["proposalId"]
    _, read = analyze(page)
    saved_history = read.json()["history"]
    approve_proposal(demo_origin, p)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
        receipt = commit_ok(page, demo_origin).json()
    body = info.value.json()
    validate_response("get", PATH, 200, body)
    page.get_by_role("link", name="Portfolio", exact=True).click()
    expect_history(page, body)
    assert before["snapshot"]["version"] == 0 and receipt["portfolioVersion"] == 1
    assert shown_portfolio(page) == ("CAD 200.00", 1, [], True)
    assert {p["portfolio"]["growthIndex"] for p in body["history"]["points"]} == {100}
    assert [p["portfolio"]["rollingVolatility"] for p in body["history"]["points"][20:]] == [0] * 41
    assert portfolio_rows(fresh_db, 1) == {"cash_cents": 20000, "version": 1, "holdings": [], "ledger": 1}
    # Paired proposal plots continue to use the saved pre-Apply scenario.
    page.go_back()
    expect(page.locator("#scenario-state")).to_have_text("READY")
    expect(page.locator("#readout-growth-current")).to_have_attribute(
        "data-value", str(saved_history["points"][-1]["current"]["growthIndex"]))


@pytest.mark.browser
def test_changed_snapshot_late_history_failure_and_recovery(page, demo_origin, fresh_db):
    # PH-05: freeze old history after real fetch, change Portfolio, then refresh.
    import psycopg
    page.add_init_script("AbortController.prototype.abort = function () {};")
    read_history(page, demo_origin, lambda: open_portfolio(page, demo_origin))
    held = []
    url = "**/groups/1/portfolio/history"
    def hold(route):
        if held:
            route.continue_()
        else:
            held.append((route, route.fetch()))
            page.evaluate("window.historyResponseHeld = true")
    page.route(url, hold)
    page.click("#refresh-portfolio")
    expect(page.locator("#portfolio")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    expect(page.locator("#portfolio-growth-chart path")).to_have_count(0)
    page.wait_for_function("() => document.querySelector('#portfolio-status').textContent.includes('Loading')")
    page.wait_for_function("window.historyResponseHeld === true")
    assert len(held) == 1
    with psycopg.connect(fresh_db) as conn:
        conn.execute("UPDATE portfolios SET cash_cents=20000, version=1 WHERE group_id=1")
        conn.execute("DELETE FROM holdings WHERE group_id=1")
    # Refresh is disabled while loading; navigation/context change starts a new generation.
    select_account(page, "g2-member")
    select_account(page, "g1-member")
    expect(page.locator("#portfolio-version")).to_have_text("1")
    expect(page.locator("#portfolio-readout-growth-portfolio")).to_have_text("100.00")
    route, old = held[0]
    validate_response("get", PATH, 200, old.json())
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        route.fulfill(response=old)
    page.wait_for_timeout(100)
    page.unroute(url, hold)
    assert shown_portfolio(page) == ("CAD 200.00", 1, [], True)
    expect(page.locator("#portfolio-history-state")).to_contain_text("version 1")
    expect(page.locator("#portfolio-readout-growth-portfolio")).to_have_text("100.00")
    # PH-06: expected network error clears plots and explicit refresh recovers.
    page.route(url, lambda route: route.abort())
    page.click("#refresh-portfolio")
    expect(page.locator("#portfolio-error-heading")).to_have_text("No response")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    expect(page.locator("#portfolio-growth-chart path")).to_have_count(0)
    page.unroute(url)
    body = read_history(page, demo_origin, lambda: page.click("#refresh-portfolio"))
    assert body["snapshot"]["version"] == 1
    # A schema-valid but semantically broken warm-up shape must never plot.
    def malformed(route):
        response = route.fetch()
        changed = response.json()
        changed["history"]["points"][5]["portfolio"]["rollingVolatility"] = 0.0
        route.fulfill(response=response, json=changed)
    page.route(url, malformed)
    page.click("#refresh-portfolio")
    expect(page.locator("#portfolio-error-heading")).to_have_text("Invalid response")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    expect(page.locator("#portfolio-growth-chart path")).to_have_count(0)
    page.unroute(url)
    read_history(page, demo_origin, lambda: page.click("#refresh-portfolio"))
    assert effects(fresh_db) == {"scenarios": 0, "outbox": 0, "ledger_transactions": 0, "idempotency_outcomes": 0}


@pytest.mark.browser
def test_zero_value_history_keeps_snapshot_visible_and_recovers(page, demo_origin, fresh_db):
    # PH-07: zero total value has no defined weights, but remains a valid snapshot.
    import psycopg
    with psycopg.connect(fresh_db) as conn:
        conn.execute("UPDATE portfolios SET cash_cents=0, version=1 WHERE group_id=1")
        conn.execute("DELETE FROM holdings WHERE group_id=1")
    before = effects(fresh_db)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history") as info:
        open_portfolio(page, demo_origin)
    assert info.value.status == 200
    validate_response("get", PATH, 200, info.value.json())
    assert shown_portfolio(page) == ("CAD 0.00", 1, [], True)
    expect(page.locator("#portfolio-history-state")).to_contain_text("Historical analysis unavailable")
    expect(page.locator("#portfolio-history-state")).to_contain_text("prices-demo-v2")
    expect(page.locator("#portfolio-history-view")).to_be_hidden()
    expect(page.locator("#portfolio-growth-chart path")).to_have_count(0)
    expect(page.locator("#portfolio-error")).to_be_hidden()
    with psycopg.connect(fresh_db) as conn:
        conn.execute("UPDATE portfolios SET cash_cents=10000, version=2 WHERE group_id=1")
    body = read_history(page, demo_origin, lambda: page.click("#refresh-portfolio"))
    assert body["snapshot"]["version"] == 2
    expect(page.locator("#portfolio-history-view")).to_be_visible()
    assert effects(fresh_db) == before


EXECUTED_ROWS = {
    **{row: test_portfolio_inspection_controls_and_narrow_layout for row in ("PH-01", "PH-02", "PH-03")},
    "PH-04": test_apply_refreshes_snapshot_and_chart_together,
    **{row: test_changed_snapshot_late_history_failure_and_recovery for row in ("PH-05", "PH-06")},
    "PH-07": test_zero_value_history_keeps_snapshot_visible_and_recovers,
}
