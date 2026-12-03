"""Workspace routes and saved proposal links in real Chromium (#47)."""

import pytest
from playwright.sync_api import expect

from demo_browser import (
    click_control, open_workspace, sign_in,
)
from live_server import live_server
from test_portfolio import portfolio_db  # noqa: F401


@pytest.mark.browser
def test_pages_filters_creation_links_reload_and_group_denial(page, portfolio_db):
    with live_server(portfolio_db, config={"DEMO_MODE": True}) as origin:
        open_workspace(page, origin)
        page.get_by_role("link", name="Portfolio", exact=True).click()
        expect(page).to_have_url(origin + "/portfolio")
        expect(page.locator("#portfolio-view")).to_be_visible()
        expect(page.locator("#proposal-lists")).to_be_hidden()
        page.get_by_role("link", name="Proposals", exact=True).click()
        expect(page).to_have_url(origin + "/proposals")
        expect(page.locator("#filter-author")).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#list-empty")).to_have_text("You haven’t created any proposals yet.")
        page.click("#filter-awaiting")
        page.click("#new-proposal")
        expect(page).to_have_url(origin + "/proposals?view=new&filter=awaiting")
        expect(page.locator("#proposal-lists")).to_be_hidden()
        page.fill("#quantity", "7")
        page.click("#cancel-proposal")
        expect(page).to_have_url(origin + "/proposals?filter=awaiting")
        page.reload()
        expect(page.locator("#filter-awaiting")).to_have_attribute("aria-pressed", "true")
        page.click("#filter-author")
        page.click("#new-proposal")
        expect(page.locator("#quantity")).to_have_value("1")
        page.click("#create-proposal")
        expect(page.locator("#proposal-view")).to_be_visible()
        proposal = page.locator("#proposal-id").inner_text()
        detail = f"/workspace/groups/1/proposals/{proposal}"
        expect(page).to_have_url(origin + detail)
        expect(page.locator("#proposal-next-action")).to_contain_text("Analyze")
        page.reload()
        expect(page.locator("#proposal-id")).to_have_text(proposal)
        expect(page.locator("#proposal-author")).to_have_text("g1-member")
        page.get_by_role("link", name="Proposals", exact=True).click()
        expect(page.locator("#my-count")).to_have_text("1")
        link = page.locator("#my-proposals a")
        expect(link).to_contain_text("Buy 1 share of B")
        expect(link).to_contain_text("g1-member")
        expect(link).to_contain_text("Draft")
        expect(link).to_have_attribute("href", detail)
        page.click("#filter-awaiting")
        expect(page.locator("#list-empty")).to_contain_text("No proposals awaiting your review")
        expect(page.locator("#my-proposals")).to_be_hidden()
        page.click("#filter-author")
        page.locator("#my-proposals a").click()
        expect(page.locator("#proposal-id")).to_have_text(proposal)
        expect(page.locator("#proposal-tools")).to_be_hidden()
        expect(page.locator("#proposal-lists")).to_be_hidden()
        page.go_back()
        expect(page).to_have_url(origin + "/proposals")
        expect(page.locator("#scenario")).to_be_hidden()
        page.go_forward()
        expect(page.locator("#proposal-id")).to_have_text(proposal)
        page.get_by_role("link", name="Proposals", exact=True).click()
        click_control(page, "#refresh-proposal")
        expect(page).to_have_url(origin + detail)
        expect(page.locator("#proposal-id")).to_have_text(proposal)
        expect(page.locator("#scenario")).to_be_visible()
        expect(page.locator("#commit-section")).to_be_visible()
        outsider = page.context.browser.new_context().new_page()
        try:
            outsider.goto(origin + detail)
            sign_in(outsider, "g2-member")
            expect(outsider.locator("#proposal-error")).to_contain_text("404 NOT_FOUND")
            expect(outsider.locator("#proposal-view")).to_be_hidden()
            expect(outsider.locator("#scenario")).to_be_hidden()
            expect(outsider.locator("#commit-section")).to_be_hidden()
            expect(outsider.locator("#detail-body")).not_to_contain_text("g1-member")
            outsider.reload()
            expect(outsider.locator("#proposal-error")).to_contain_text("404 NOT_FOUND")
            expect(outsider.locator("#proposal-author")).to_have_text("")
        finally:
            outsider.context.close()


@pytest.mark.browser
def test_detail_sequence_and_shared_single_series_inspector(page, portfolio_db):
    with live_server(portfolio_db, config={"DEMO_MODE": True, "PRICE_FIXTURE": "prices-demo-v2"}) as origin:
        from test_browser_analysis import analyze
        from test_browser_proposals import create
        open_workspace(page, origin)
        create(page, portfolio_db)
        _, read = analyze(page)
        body = read.json()
        expect(page.locator("#history-view")).to_be_visible()
        ids = ["proposal-view", "scenario", "compare", "history", "proposal-review", "commit-section"]
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.evaluate("window.scrollTo(0, 0)")
        positions = [page.locator("#" + id).bounding_box()["y"] for id in ids]
        assert positions == sorted(positions)
        assert positions[4] <= 1800
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator("#proposal-title").bounding_box()["y"] < 844
        assert page.locator("#proposal-review").bounding_box()["y"] <= 2600
        expect(page.locator("#commit-heading")).to_have_text("Apply trade")
        # The same presentation accepts a saved one-series history. #51 supplies
        # the authenticated portfolio read; no calculation or new API is added here.
        history = {**body["history"], "points": [
            {"date": p["date"], "portfolio": p["current"]} for p in body["history"]["points"]]}
        page.evaluate("([history, source]) => window.ClearFolioHistory.render(history, source, [['portfolio', 'Portfolio']])",
                      [history, body])
        expect(page.locator("#growth-chart path[data-series=portfolio]")).to_have_count(1)
        expect(page.locator("#growth-chart path[data-series=proposed]")).to_have_count(0)
        expect(page.locator("#history-readout")).to_contain_text("Portfolio")
        page.focus("#history-date")
        page.keyboard.press("Home")
        expect(page.locator("#readout-date")).to_have_text(history["points"][0]["date"])
        expect(page.locator("#readout-growth-portfolio")).to_have_text("100.00")
        page.get_by_role("button", name="Rolling volatility").click()
        expect(page.locator("#growth-chart")).to_be_hidden()
        expect(page.locator("#readout-date")).to_have_text(history["points"][0]["date"])
        page.locator("#risk-chart").click(position={"x": 100, "y": 80})
        expect(page.locator("#risk-chart")).not_to_have_attribute("data-inspected", "0")
        expect(page.locator("#growth-chart")).to_have_attribute("data-inspected",
            page.locator("#risk-chart").get_attribute("data-inspected"))
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


EXECUTED_ROWS = {
    "NV-01": test_pages_filters_creation_links_reload_and_group_denial,
    "NV-02": test_pages_filters_creation_links_reload_and_group_denial,
    "NV-03": test_detail_sequence_and_shared_single_series_inspector,
}
