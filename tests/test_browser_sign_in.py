"""Two real Chromium profiles sign in, expire, recover, and sign out (#46)."""

import json
import os
import time

import pytest
from playwright.sync_api import expect

from clearfolio.db.seed import seed
from demo_browser import sign_in
from live_server import live_server
from test_browser_workspace import assert_no_token_leak


@pytest.mark.browser
def test_profiles_isolate_login_logout_and_credentials(browser, fresh_db):
    seed(fresh_db)
    with live_server(fresh_db, config={"DEMO_MODE": True}) as origin:
        with browser.new_context() as a, browser.new_context() as b:
            author, reviewer = a.new_page(), b.new_page()
            author.goto(origin)
            reviewer.goto(origin)
            expect(author.locator("#sign-in-form")).to_be_visible()
            expect(author.locator("#workspace")).to_be_hidden()
            author.fill("#username", "g1-member")
            author.fill("#passcode", "invalid")
            author.click("#sign-in")
            expect(author.locator("#sign-in-error")).to_contain_text("Try again")
            sign_in(author)
            sign_in(reviewer, "g1-approver1")
            for page, subject in ((author, "g1-member"), (reviewer, "g1-approver1")):
                expect(page.locator("#signed-in-identity")).to_have_text(subject + " · Group 1 · Writer")
                expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
                expect(page.locator("#portfolio-version")).to_have_text("0")
                expect(page.locator("#holdings-body")).to_contain_text("A")
                assert page.locator("#passcode").input_value() == ""
                body = page.request.get(origin + "/demo/bootstrap").json()
                assert body["subject"] == subject and "profiles" not in body
                assert_no_token_leak(page, [body["token"], *json.loads(
                    os.environ["CLEARFOLIO_DEMO_PASSCODES"]).values()])
            author.click("#sign-out")
            expect(author.locator("#workspace")).to_be_hidden()
            author.reload()
            expect(author.locator("#sign-in-form")).to_be_visible()
            reviewer.reload()
            expect(reviewer.locator("#portfolio-cash")).to_have_text("CAD 100.00")
            sign_in(author, "g2-member")
            expect(author.locator("#signed-in-identity")).to_have_text("g2-member · Group 2 · Writer")
            expect(author.locator("#portfolio-heading")).to_have_text("Group 2 portfolio")


@pytest.mark.browser
def test_session_expiry_returns_to_sign_in_and_can_recover(page, fresh_db):
    seed(fresh_db)
    with live_server(fresh_db, config={"DEMO_MODE": True, "DEMO_SESSION_SECONDS": 3}) as origin:
        page.goto(origin)
        sign_in(page)
        expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
        expect(page.locator("#sign-in-form")).to_be_visible(timeout=5000)
        expect(page.locator("#workspace")).to_be_hidden()
        expect(page.locator("#credentials-status")).to_contain_text("expired")
        sign_in(page)
        expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")


@pytest.mark.browser
def test_late_unauthorized_response_cannot_sign_out_a_new_session(page, fresh_db):
    seed(fresh_db)
    with live_server(fresh_db, config={"DEMO_MODE": True}) as origin:
        page.add_init_script("AbortController.prototype.abort = function () {};")
        page.goto(origin)
        sign_in(page)
        expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
        held = []

        def reject_old_bearer(route):
            if held:
                route.continue_()
                return
            headers = {**route.request.headers, "authorization": "Bearer invalid"}
            held.append((route, route.fetch(headers=headers)))

        page.route("**/groups/1/portfolio/history", reject_old_bearer)
        page.click("#refresh-portfolio")
        expect(page.locator("#portfolio-status")).to_contain_text("Loading")
        deadline = time.monotonic() + 3
        while not held and time.monotonic() < deadline:
            page.wait_for_timeout(10)
        assert held
        sign_in(page, "g1-approver1")
        expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
        assert held[0][1].status == 401
        held[0][0].fulfill(response=held[0][1])
        page.unroute("**/groups/1/portfolio/history")
        expect(page.locator("#signed-in-identity")).to_have_text("g1-approver1 · Group 1 · Writer")
        expect(page.locator("#workspace")).to_be_visible()
