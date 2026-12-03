"""The final two-Writer rehearsal, reusable against the packaged Compose API."""

import pytest
from playwright.sync_api import expect

from demo_browser import (
    click_control, open_workspace, select_account,
)
from test_browser_analysis import analyze
from test_browser_commit import commit_ok, expect_receipt
from test_browser_proposals import create
from test_browser_workspace import demo_origin, shown_portfolio  # noqa: F401
from test_browser_workspace_revisions import save_terms, verdict
from test_browser_portfolio_history import read_history


@pytest.mark.browser
def test_two_writer_revision_demo(page, demo_origin, fresh_db):
    open_workspace(page, demo_origin)
    proposal = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    url = page.url
    _, first = analyze(page)
    assert first.json()["fixtureVersion"] == "prices-demo-v2"
    assert len(first.json()["history"]["points"]) == 61
    expect(page.locator("#growth-chart path[data-series='current']")).to_have_count(1)
    expect(page.locator("#growth-chart path[data-series='proposed']")).to_have_count(1)
    page.focus("#history-date")
    page.keyboard.press("Home")
    expect(page.locator("#readout-growth-current")).to_have_text("100.00")
    context = page.context.browser.new_context()
    reviewer = context.new_page()
    try:
        open_workspace(reviewer, demo_origin, "g1-approver1")
        reviewer.click("#filter-awaiting")
        reviewer.locator("#awaiting-proposals").locator(f"a[href$=\'/proposals/{proposal}\']").click()
        expect(reviewer).to_have_url(url)
        verdict(reviewer, demo_origin, proposal, 1, "REQUEST_CHANGES", "Sell the existing holding instead")
        click_control(page, "#refresh-proposal")
        expect(page.locator("#apply-blocker")).to_contain_text("Outstanding change request")
        expect(page.locator("#commit")).to_be_disabled()
        save_terms(page, demo_origin, proposal, 1)
        expect(page).to_have_url(url)
        expect(page.locator("#proposal-revision")).to_have_text("2")
        expect(page.locator("#apply-blocker")).to_contain_text("Analysis required")
        _, second = analyze(page)
        assert second.json()["scenarioId"] != first.json()["scenarioId"]
        page.locator("#revision-history summary").first.click()
        expect(page.locator("#revision-history")).to_contain_text("Revision 1: BUY 1 B")
        expect(page.locator("#revision-history")).to_contain_text("REQUEST_CHANGES")
        click_control(reviewer, "#refresh-proposal")
        expect(reviewer.locator("#proposal-revision")).to_have_text("2")
        verdict(reviewer, demo_origin, proposal, 2)
        receipt = commit_ok(page, demo_origin).json()
        expect_receipt(page, receipt)
        assert receipt["portfolioVersion"] == 1
        # A reload retrieves the saved receipt; no second Apply is sent.
        page.reload()
        expect_receipt(page, receipt)
        body = read_history(page, demo_origin, lambda: page.get_by_role(
            "link", name="Portfolio", exact=True).click())
        assert shown_portfolio(page) == ("CAD 200.00", 1, [], True)
        assert body["fixtureVersion"] == "prices-demo-v2"
        assert {p["portfolio"]["growthIndex"] for p in body["history"]["points"]} == {100}
        assert [p["portfolio"]["rollingVolatility"] for p in body["history"]["points"][20:]] == [0] * 41
        select_account(page, "")
        expect(page.locator("#sign-in-form")).to_be_visible()
        expect(reviewer.locator("#signed-in-identity")).to_contain_text("g1-approver1")
    finally:
        context.close()
