"""Shared public UI actions for the credential-checked demo."""

import json
import os
import re
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener

from playwright.sync_api import expect


def sign_in(page, subject="g1-member"):
    if page.locator("#sign-out").is_visible():
        page.click("#sign-out")
    expect(page.locator("#sign-in-form")).to_be_visible()
    page.fill("#username", subject)
    page.fill("#passcode", json.loads(os.environ["CLEARFOLIO_DEMO_PASSCODES"])[subject])
    with page.expect_response(lambda response: response.url.endswith("/demo/bootstrap")) as info:
        page.click("#sign-in")
    expect(page.locator("#signed-in-identity")).to_contain_text(subject)


def open_portfolio(page, origin, subject="g1-member"):
    page.set_default_timeout(8000)
    with page.expect_response(lambda response: response.url.endswith("/demo/bootstrap")) as info:
        page.goto(origin)
    expect(page.locator("#credentials-status")).not_to_have_text("Checking demo session…")
    if page.locator("#sign-in-form").is_visible():
        sign_in(page, subject)
    expect(page.locator("#portfolio")).to_have_attribute("aria-busy", "false")
    expect(page.locator("#lists-status")).to_have_text(re.compile(
        r"Lists read|access lost|lists unavailable|No response"))


def open_workspace(page, origin, subject="g1-member"):
    """Enter the proposal workspace through its visible navigation link."""
    open_portfolio(page, origin, subject)
    page.get_by_role("link", name="Proposals", exact=True).click()
    expect(page.locator("#proposal-lists")).to_be_visible()


def new_proposal(page):
    if page.locator("#draft-form").is_visible():
        return
    if not page.locator("#new-proposal").is_visible():
        page.locator("#nav-proposals").click()
        expect(page.locator("#portfolio")).to_have_attribute("aria-busy", "false")
    page.locator("#new-proposal").click()
    expect(page.locator("#draft-form")).to_be_visible()


def reveal(page, selector):
    """Open native disclosures through the same summaries a presenter uses."""
    closed = page.locator(selector).locator("xpath=ancestor::details[not(@open)]")
    while closed.count():
        closed.first.locator(":scope > summary").click()


def click_control(page, selector, **options):
    reveal(page, selector)
    page.click(selector, **options)


def select_control(page, selector, value):
    reveal(page, selector)
    page.select_option(selector, value)


def fill_control(page, selector, value):
    reveal(page, selector)
    page.fill(selector, value)


def choose_verdict(page, value):
    selector = f"#review-verdict input[value='{value}']"
    reveal(page, selector)
    page.locator(selector).check()


def account_token(origin, subject):
    """Explicit credential check, with no all-account bootstrap or token persistence."""
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    data = json.dumps({"username": subject,
        "passcode": json.loads(os.environ["CLEARFOLIO_DEMO_PASSCODES"])[subject]}).encode()
    with opener.open(Request(origin + "/demo/session", data=data,
                            headers={"Content-Type": "application/json"})) as response:
        assert response.status == 204
    with opener.open(origin + "/demo/bootstrap") as response:
        return json.load(response)["token"]


def select_account(page, subject):
    """Switch through credential-checked sign-out/sign-in, never a token picker."""
    if subject:
        sign_in(page, subject)
    else:
        page.click("#sign-out")
