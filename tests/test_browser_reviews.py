"""Chromium reviews an older READY comparison through filtered lists (#37)."""

import time

import psycopg
import pytest
from demo_browser import (
    choose_verdict, click_control, fill_control, open_workspace, select_account, select_control,
)
from playwright.sync_api import expect

from live_server import live_server, request_json
from test_analysis_worker import CONTROL, worker
from test_compensation import arm
from test_portfolio import portfolio_db  # noqa: F401
from test_price_provider import live_provider
from test_browser_workspace import demo_origin  # noqa: F401


@pytest.mark.browser
def test_lists_older_ready_latest_failure_and_reviews_across_tabs(page, portfolio_db, tmp_path):
    with live_server(portfolio_db, config={"DEMO_MODE": True}, analysis=False) as origin:
        with live_provider(CONTROL) as provider:
            status, proposal = request_json(origin, "/groups/1/proposals", "g1-member",
                                           {"side": "BUY", "securityId": "B", "quantity": 1})
            assert status == 201
            p = proposal["proposalId"]
            path = f"/groups/1/proposals/{p}"
            status, old = request_json(origin, path + "/scenarios", "g1-member", {})
            assert status == 202
            runner = worker(portfolio_db, provider)
            assert runner.run_once()
            assert request_json(origin, old["statusUrl"], "g1-member")[1]["status"] == "READY"
            arm(provider, "malformed")
            assert request_json(origin, path + "/scenarios", "g1-member", {})[0] == 202
            assert runner.run_once() and runner.run_once()
            # RV-01: each tab reads the service's filtered collection.
            open_workspace(page, origin)
            expect(page.locator("#my-proposals")).to_contain_text(f"#{p} ")
            expect(page.locator("#my-proposals")).to_contain_text("g1-member")
            expect(page.locator("#my-proposals")).to_contain_text("Buy 1 share of B")
            expect(page.locator("#my-proposals")).to_contain_text("Last analysis failed")
            reviewer = page.context.browser.new_context().new_page()
            try:
                open_workspace(reviewer, origin)
                select_account(reviewer, "g1-approver1")
                reviewer.click("#filter-awaiting")
                queue = reviewer.locator("#awaiting-proposals")
                expect(queue).to_contain_text(f"#{p} ")
                # RV-02: an older saved READY remains navigable beside latest FAILED.
                queue.get_by_role("link").click()
                expect(reviewer.locator("#proposal-analysis")).to_contain_text("FAILED")
                select_control(reviewer, "#scenario-select", str(old["scenarioId"]))
                expect(reviewer.locator("#scenario-state")).to_have_text("READY")
                expect(reviewer.locator("#proposal-analysis")).to_contain_text("FAILED")
                # RV-03: newest verdict/reason count; approval removes this queue entry.
                choose_verdict(reviewer, "REQUEST_CHANGES")
                fill_control(reviewer, "#review-reason", "Please recheck the exposure.")
                with reviewer.expect_response(origin + path + "/reviews") as info:
                    click_control(reviewer, "#submit-review")
                assert info.value.status == 200
                assert info.value.request.header_value("idempotency-key")
                expect(reviewer.locator("#proposal-reviews")).to_contain_text("REQUEST_CHANGES")
                expect(reviewer.locator("#proposal-reviews")).to_contain_text("Please recheck the exposure.")
                expect(reviewer.locator("#scenario-state")).to_have_text("READY")
                choose_verdict(reviewer, "APPROVE")
                fill_control(reviewer, "#review-reason", "Exposure checked.")
                click_control(reviewer, "#submit-review")
                expect(reviewer.locator("#proposal-reviews")).to_contain_text("APPROVE")
                expect(queue).not_to_contain_text(f"#{p} ")
                expect(page.locator("#profile")).to_have_value("g1-member")
                click_control(page, "#refresh-lists")
                expect(page.locator("#my-proposals")).to_contain_text("Approved")
                reviewer.screenshot(path=tmp_path / "older-ready-reviewed.png", full_page=True)
                # RV-04: access loss clears protected content without changing the other tab.
                select_account(reviewer, "g1-outsider")
                expect(reviewer.locator("#proposal-view")).to_be_hidden()
                expect(reviewer.locator("#scenario-view")).to_be_hidden()
                expect(queue).to_be_empty()
                expect(reviewer.locator("#my-proposals")).to_be_empty()
                expect(reviewer.locator("#proposal-reviews")).to_be_empty()
                select_account(reviewer, "")
                expect(reviewer.locator("#sign-in-form")).to_be_visible()
                expect(queue).to_be_empty()
            finally:
                reviewer.close()


EXECUTED_ROWS = {row: test_lists_older_ready_latest_failure_and_reviews_across_tabs
                 for row in ("RV-01", "RV-02", "RV-03", "RV-04")}


@pytest.mark.browser
@pytest.mark.parametrize("first_filter_failure", ["none", "unavailable", "pending"])
def test_list_denial_clears_details_and_invalidates_earlier_success(
        page, portfolio_db, first_filter_failure):
    with live_server(portfolio_db, config={"DEMO_MODE": True}, analysis=False) as origin:
        status, proposal = request_json(origin, "/groups/1/proposals", "g1-member",
                                       {"side": "BUY", "securityId": "B", "quantity": 1})
        assert status == 201
        path = f"/groups/1/proposals/{proposal['proposalId']}"
        open_workspace(page, origin)
        page.locator("#my-proposals").get_by_role("link").click()
        expect(page.locator("#proposal-view")).to_be_visible()
        expect(page.locator("#detail-body")).to_contain_text('"author": "g1-member"')
        held = []
        def hold_read(route):
            held.append((route, route.fetch()))
        page.route(origin + path, hold_read)
        click_control(page, "#refresh-proposal")
        expect(page.locator("#proposal-status")).to_contain_text("Refreshing")
        deadline = time.monotonic() + 3
        while not held and time.monotonic() < deadline:
            page.wait_for_timeout(10)
        assert held and held[0][1].status == 200
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("DELETE FROM memberships WHERE user_id="
                         "(SELECT id FROM users WHERE subject='g1-member')")
        pending = []
        if first_filter_failure == "unavailable":
            # Healthy services cannot emit an infrastructure failure on demand.
            page.route(origin + "/groups/1/proposals?author=me", lambda route: route.fulfill(
                status=503, json={"code": "SERVICE_UNAVAILABLE", "message": "Unavailable"}))
        elif first_filter_failure == "pending":
            page.route(origin + "/groups/1/proposals?author=me", lambda route: pending.append(route))
        click_control(page, "#refresh-lists")
        expect(page.locator("#lists-status")).to_contain_text("404")
        expect(page.locator("#proposal-view")).to_be_hidden()
        expect(page.locator("#detail-body")).to_have_text("")
        if pending:
            pending[0].continue_()
        with page.expect_response(origin + path):
            held[0][0].fulfill(response=held[0][1])
        expect(page.locator("#proposal-view")).to_be_hidden()
        expect(page.locator("#detail-body")).to_have_text("")


EXECUTED_ROWS["RV-05"] = test_list_denial_clears_details_and_invalidates_earlier_success


@pytest.mark.browser
def test_draft_denial_clears_loaded_proposal_lists(page, portfolio_db):
    with live_server(portfolio_db, config={"DEMO_MODE": True}, analysis=False) as origin:
        status, proposal = request_json(origin, "/groups/1/proposals", "g1-member",
                                       {"side": "BUY", "securityId": "B", "quantity": 1})
        assert status == 201
        open_workspace(page, origin)
        expect(page.locator("#my-proposals")).to_contain_text(f"#{proposal['proposalId']} ")
        page.click("#new-proposal")
        expect(page.locator("#draft-form")).to_be_visible()
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("DELETE FROM memberships WHERE user_id="
                         "(SELECT id FROM users WHERE subject='g1-member')")
        with page.expect_response(origin + "/groups/1/proposals") as info:
            page.click("#create-proposal")
        assert info.value.status == 404
        expect(page.locator("#my-proposals")).to_be_empty()
        expect(page.locator("#awaiting-proposals")).to_be_empty()
        expect(page.locator("#portfolio-view")).to_be_hidden()
        expect(page.locator("#detail-body")).not_to_contain_text('"author"')


EXECUTED_ROWS["RV-06"] = test_draft_denial_clears_loaded_proposal_lists


@pytest.mark.browser
@pytest.mark.parametrize("author,reviewer", [("g1-member", "g1-approver1"),
                                            ("g1-approver1", "g1-member")])
def test_two_writers_author_review_and_apply_in_independent_profiles(
        page, demo_origin, fresh_db, author, reviewer):
    from test_browser_proposals import create
    from test_browser_analysis import analyze
    from test_browser_commit import commit_ok, commit_refused, expect_receipt
    from test_browser_workspace import shown_portfolio

    # WR-01: either identity drafts in its own signed-in profile.
    open_workspace(page, demo_origin, author)
    expect(page.locator("#profile")).to_contain_text("Write")
    p = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    analyze(page)
    expect(page.locator("#review-permission")).to_contain_text("You authored this proposal")
    with page.expect_response(demo_origin + f"/groups/1/proposals/{p}/reviews") as self_review:
        click_control(page, "#submit-review")
    assert self_review.value.status == 403

    context = page.context.browser.new_context()
    other = context.new_page()
    try:
        # WR-02: other Writer finds the READY proposal and independently approves.
        open_workspace(other, demo_origin, reviewer)
        expect(other.locator("#profile")).to_contain_text("Write")
        other.click("#filter-awaiting")
        other.locator("#awaiting-proposals").get_by_role("link").click()
        expect(other.locator("#review-permission")).to_contain_text("You may independently review")
        with other.expect_response(demo_origin + f"/groups/1/proposals/{p}/reviews") as approved:
            click_control(other, "#submit-review")
        assert approved.value.status == 200
        expect(other.locator("#awaiting-proposals")).to_be_empty()
        expect(other.locator("#proposal-review-status")).to_have_text("APPROVED")
        expect(other.locator("#commit-note")).to_contain_text("Only the author may Apply")
        assert commit_refused(other).status == 403
        click_control(page, "#refresh-proposal")
        expect(page.locator("#proposal-review-status")).to_have_text("APPROVED")
        receipt = commit_ok(page, demo_origin).json()
        expect_receipt(page, receipt)
        page.get_by_role("link", name="Portfolio", exact=True).click()
        page.click("#refresh-portfolio")
        expect(page.locator("#portfolio-version")).to_have_text("1")
        assert shown_portfolio(page) == ("CAD 0.00", 1, [("A", 1), ("B", 1)], False)
        with psycopg.connect(fresh_db) as conn:
            assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (1,)
    finally:
        context.close()


EXECUTED_ROWS.update({row: test_two_writers_author_review_and_apply_in_independent_profiles
                      for row in ("WR-01", "WR-02")})
