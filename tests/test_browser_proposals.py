"""Real Chromium drafts, opens and re-reads saved proposals (ticket #25).

Course: Ch. 5 §§5.3, 5.4.3-5.4.5 (the client only collects input and shows
the service's saved result; drafting reserves nothing), Ch. 8 §§8.4-8.5
(identity and group membership checked by the service on every read; the
tab's remembered IDs are lookup candidates, never permission) and Ch. 3 §3.6
(contract errors differ from an uncertain network outcome; keyed draft POSTs
are never retried automatically by this page).

Chromium fills the real form and clicks the real buttons and selectors of the
`frontend/` client; every request reaches the production app factory in a
separate process with explicit demo mode, on a disposable seeded PostgreSQL
database. Saved terms are compared with the captured response, the contract
schema and an SQL readback, and every draft is checked to leave cash,
holdings, version and the ledger unchanged.

Network control is used only to hold a response (loading, duplicate clicks,
obsolete late responses), to drop a response the service really produced
(interrupted create) or to return a contract 503 a healthy service cannot. The data always comes from the real service.

Rows PR-01 to PR-16 of `docs/control-inventory.md` are executed here.
Missing packages or browsers fail; nothing here is ever skipped.
"""

import json
import re
import time

import psycopg
import pytest
from demo_browser import (
    click_control, fill_control, new_proposal, open_workspace, reveal, select_account, select_control,
)
from playwright.sync_api import expect

from contract import validate_response
from live_server import approve_proposal, request_json, wait_scenario
from test_browser_workspace import (  # noqa: F401 (fixtures used by name)
    assert_clean_evidence, assert_no_token_leak, captures_off, demo_origin, demo_tokens,
    evidence, portfolio_rows,
)

PROPOSAL_READ = re.compile(r"/groups/\d+/proposals/\d+$")
PROPOSAL_CREATE = re.compile(r"/groups/\d+/proposals$")
PLANNED_ERRORS = re.compile(r"status of (400|401|404) \((BAD REQUEST|UNAUTHORIZED|NOT FOUND)\)")


def proposal_rows(url):
    """Independent SQL readback of every saved proposal."""
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT id, group_id, side, security_id, quantity, state, draft_version "
            "FROM proposals ORDER BY id").fetchall()


def both_portfolios(url):
    return portfolio_rows(url, 1), portfolio_rows(url, 2)


def is_read(response):
    return PROPOSAL_READ.search(response.url) is not None and response.request.method == "GET"


def is_create(response):
    return PROPOSAL_CREATE.search(response.url) is not None and response.request.method == "POST"


def shown_proposal(page):
    return tuple(page.locator(f"#proposal-{field}").text_content() for field in (
        "id", "side", "security", "quantity", "state", "draft-version"))


def expect_saved(page, url, proposal_id):
    """The view shows exactly the stored row for `proposal_id`."""
    row = next(r for r in proposal_rows(url) if r[0] == proposal_id)
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")
    expect(page.locator("#proposal-view")).to_be_visible()
    assert shown_proposal(page) == (str(row[0]), row[2], row[3], str(row[4]), row[5], str(row[6]))


def remembered(page):
    options = page.locator("#remembered option")
    return [options.nth(i).get_attribute("value") for i in range(options.count())][1:]


def create(page, url, *, side=None, security=None, quantity=None):
    """Fill the draft form, click Create proposal and return the POST response."""
    new_proposal(page)
    if side is not None:
        page.select_option("#side", side)
    if security is not None:
        page.select_option("#security", security)
    if quantity is not None:
        page.fill("#quantity", quantity)
    before = both_portfolios(url)
    with page.expect_response(is_create) as info:
        page.click("#create-proposal")
    response = info.value
    if response.status == 201:
        # Drafting reserves nothing: cash, holdings, version and ledger unchanged.
        assert both_portfolios(url) == before
        expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")
        expect(page.locator("#proposal-id")).to_have_text(str(response.json()["proposalId"]))
        expect(page.locator("#proposal-view")).to_be_visible()
    return response


def watch_posts(page):
    posts = []
    page.on("request", lambda r: r.method == "POST" and "/groups/" in r.url and posts.append(r.url))
    return posts


@pytest.mark.browser
def test_create_open_select_and_refresh_saved_proposals(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    reads = []
    page.on("request", lambda r: PROPOSAL_READ.search(r.url) and reads.append(r.url))
    posts = watch_posts(page)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(page, demo_origin)
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")

    # PR-01: a fresh tab offers BUY 1 B; Create sends the real request and opens
    # the saved server response. Nothing is read before anything is chosen.
    new_proposal(page)
    draft = page.get_by_role("form", name="New proposal")
    expect(draft.get_by_label("Side")).to_have_value("BUY")
    expect(draft.get_by_label("Security")).to_have_value("B")
    expect(draft.get_by_label("Quantity (whole shares)")).to_have_value("1")
    expect(page.locator("#refresh-proposal")).to_be_disabled()
    expect(page.locator("#remembered option")).to_have_text(["None opened in Group 1"])
    assert reads == [] and posts == []
    response = create(page, fresh_db)
    assert response.status == 201
    first = response.json()
    validate_response("post", "/groups/{g}/proposals", 201, first)
    assert json.loads(response.request.post_data) == {
        "side": "BUY", "securityId": "B", "quantity": 1}
    assert response.request.header_value("authorization").startswith("Bearer ")
    assert (first["side"], first["securityId"], first["quantity"], first["state"],
            first["draftVersion"]) == ("BUY", "B", 1, "DRAFT", 0)
    assert proposal_rows(fresh_db) == [(first["proposalId"], 1, "BUY", "B", 1, "DRAFT", 0)]
    expect_saved(page, fresh_db, first["proposalId"])
    expect(page.locator("#proposal-title")).to_have_text(
        "Buy 1 share of B")
    expect(page.locator("#proposal-status")).to_contain_text("No cash or shares were reserved")
    expect(page.locator("#proposal-analysis")).to_have_text(
        "Latest analysis: none requested yet. The proposal stays DRAFT until its author "
        "applies it after approval.")
    assert remembered(page) == [str(first["proposalId"])]
    expect(page.locator("#remembered")).to_have_value(str(first["proposalId"]))
    expect(page.locator("#refresh-proposal")).to_be_enabled()
    assert portfolio_rows(fresh_db, 1) == {
        "cash_cents": 10000, "version": 0, "holdings": [("A", 1)], "ledger": 0}

    # PR-02: SELL 1 A is a second, independent draft; still nothing reserved.
    response = create(page, fresh_db, side="SELL", security="A", quantity="1")
    assert response.status == 201
    second = response.json()
    validate_response("post", "/groups/{g}/proposals", 201, second)
    assert proposal_rows(fresh_db)[-1] == (second["proposalId"], 1, "SELL", "A", 1, "DRAFT", 0)
    expect_saved(page, fresh_db, second["proposalId"])
    assert remembered(page) == [str(first["proposalId"]), str(second["proposalId"])]

    # PR-03: bad input is explained beside the field and never sent, rounded or coerced.
    saved = proposal_rows(fresh_db)
    new_proposal(page)
    cases = {
        "": "Enter a quantity",
        "0": "at least 1 share; 0 is not a trade",
        "000": "at least 1 share",
        "-2": "cannot be negative (-2)",
        "1.5": "without a decimal point. 1.5 is not rounded",
        "2.0": "without a decimal point. 2.0 is not rounded",
        "abc": 'digits only, for example 3. "abc" is not a number of shares',
        "1e3": '"1e3" is not a number of shares',
        " 2": '" 2" is not a number of shares',
        "07": "without leading zeros (07)",
        "9007199254740993": "too large for this page to send exactly",
    }
    for raw, message in cases.items():
        page.fill("#quantity", raw)
        page.click("#create-proposal")
        expect(page.locator("#quantity-error")).to_contain_text(message)
        expect(page.locator("#quantity")).to_have_attribute("aria-invalid", "true")
        expect(page.locator("#quantity")).to_be_focused()
        expect(page.locator("#quantity")).to_have_value(raw)
    # An option the page does not offer (planted in the DOM) is refused too.
    page.evaluate("""() => {
        for (const id of ['side', 'security']) {
            const o = document.createElement('option'); o.value = 'Z'; o.textContent = 'Z';
            document.getElementById(id).append(o);
        }
    }""")
    page.select_option("#side", "Z")
    page.select_option("#security", "Z")
    page.fill("#quantity", "1")
    page.click("#create-proposal")
    expect(page.locator("#side-error")).to_have_text('Choose BUY or SELL; "Z" is not a side.')
    expect(page.locator("#security-error")).to_have_text(
        'Choose security A, B or C; "Z" is not offered.')
    expect(page.locator("#quantity-error")).to_be_hidden()
    page.fill("#quantity", "1.5")
    page.click("#create-proposal")
    expect(page.locator("#quantity-error")).to_contain_text("1.5 is not rounded")
    page.screenshot(path=tmp_path / "proposal-form-errors.png", full_page=True)
    page.fill("#quantity", "1")
    expect(page.locator("#quantity-error")).to_be_hidden()
    page.select_option("#side", "BUY")
    page.select_option("#security", "B")
    expect(page.locator("#side-error")).to_be_hidden()
    expect(page.locator("#security-error")).to_be_hidden()
    expect(page.locator("#side")).not_to_have_attribute("aria-invalid", "true")
    assert len(posts) == 2 and proposal_rows(fresh_db) == saved
    # The service's own validation is unchanged: a zero quantity is still its 400.
    status, body = request_json(demo_origin, "/groups/1/proposals", "g1-member",
                                {"side": "BUY", "securityId": "B", "quantity": 0})
    assert status == 400
    validate_response("post", "/groups/{g}/proposals", 400, body)

    # PR-04: choosing a remembered ID re-reads it from the service.
    with page.expect_response(is_read) as info:
        select_control(page, "#remembered", str(first["proposalId"]))
    assert info.value.status == 200
    validate_response("get", "/groups/{g}/proposals/{p}", 200, info.value.json())
    expect(page.locator("#proposal-side")).to_have_text("BUY")
    expect_saved(page, fresh_db, first["proposalId"])

    # PR-05: Refresh proposal re-reads saved state. A READY analysis leaves it DRAFT;
    # a commit makes it COMMITTED with its original draft version kept.
    with page.expect_response(is_read):
        select_control(page, "#remembered", str(second["proposalId"]))
    status, accepted = request_json(
        demo_origin, f"/groups/1/proposals/{second['proposalId']}/scenarios", "g1-member", {})
    assert wait_scenario(demo_origin, accepted, "g1-member")[1]["status"] == "READY"
    assert status == 202
    held = []
    page.route(f"**/groups/1/proposals/{second['proposalId']}", lambda route: held.append(route))
    click_control(page, "#refresh-proposal")
    expect(page.locator("#refresh-proposal")).to_be_disabled()
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#proposal-status")).to_contain_text(
        f"Refreshing proposal {second['proposalId']} as g1-member")
    expect(page.locator("#proposal-view")).to_be_hidden()
    with page.expect_response(is_read) as info:
        held[0].continue_()
    page.unroute(f"**/groups/1/proposals/{second['proposalId']}")
    assert info.value.json()["latestScenario"]["status"] == "READY"
    expect(page.locator("#refresh-proposal")).to_be_enabled()
    expect(page.locator("#proposal-state")).to_have_text("DRAFT")
    expect(page.locator("#proposal-analysis")).to_have_text(
        f"Latest analysis: READY (scenario {accepted['scenarioId']}, at portfolio version 0). "
        "The proposal stays DRAFT until its author applies it after approval.")
    # Review status is now shown separately; analysis still never changes proposal state.
    page_text = page.locator("#proposal-state").inner_text()
    for word in ("APPROVED", "REVIEWED", "Mark ready"):
        assert word not in page_text
    assert page.get_by_role("button", name=re.compile("approve|ready", re.I)).count() == 0
    approve_proposal(demo_origin, second["proposalId"])
    status, _ = request_json(
        demo_origin, f"/groups/1/proposals/{second['proposalId']}/commit", "g1-member",
        {"scenarioId": accepted["scenarioId"], "expectedVersion": 0}, key="pr-05")
    assert status == 201
    with page.expect_response(is_read):
        click_control(page, "#refresh-proposal")
    expect(page.locator("#proposal-state")).to_have_text("COMMITTED")
    expect_saved(page, fresh_db, second["proposalId"])
    expect(page.locator("#proposal-draft-version")).to_have_text("0")
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        click_control(page, "#detail-refresh-portfolio")
    expect(page.locator("#portfolio-version")).to_have_text("1")
    assert portfolio_rows(fresh_db, 1)["version"] == 1

    # PR-06: open another tab's proposal by ID. Each tab keeps its own list.
    other = page.context.browser.new_context().new_page()
    other.on("console", lambda m: m.type == "error" and evidence["console"].append(m.text))
    with other.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(other, demo_origin)
    response = create(other, fresh_db, side="BUY", security="C", quantity="2")
    assert response.status == 201
    third = response.json()
    assert proposal_rows(fresh_db)[-1] == (third["proposalId"], 1, "BUY", "C", 2, "DRAFT", 1)
    assert remembered(other) == [str(third["proposalId"])]
    fill_control(page, "#open-id", str(third["proposalId"]))
    with page.expect_response(is_read) as info:
        click_control(page, "#open-proposal")
    assert info.value.status == 200
    validate_response("get", "/groups/{g}/proposals/{p}", 200, info.value.json())
    expect_saved(page, fresh_db, third["proposalId"])
    expect(page.locator("#proposal-draft-version")).to_have_text("1")
    assert remembered(page) == [str(p["proposalId"]) for p in (first, second, third)]
    expect(page.locator("#remembered")).to_have_value(str(third["proposalId"]))
    assert remembered(other) == [str(third["proposalId"])]
    assert_no_token_leak(other, tokens)
    other.close()

    # PR-07: an ID that is not a positive whole number is explained, never sent.
    sent = len(reads)
    for raw in ("", "0", "abc", "2.5", "-3"):
        fill_control(page, "#open-id", raw)
        click_control(page, "#open-proposal")
        expect(page.locator("#open-id-error")).to_contain_text("Enter a proposal ID")
        expect(page.locator("#open-id")).to_have_attribute("aria-invalid", "true")
    assert len(reads) == sent
    expect_saved(page, fresh_db, third["proposalId"])

    # PR-08 (expected error demos): context changes clear the view and re-read the
    # active ID under the new identity; a remembered ID grants nothing.
    with page.expect_response(is_read) as info:
        select_account(page, "g1-outsider")
    assert info.value.status == 404
    validate_response("get", "/groups/{g}/proposals/{p}", 404, info.value.json())
    expect(page.locator("#proposal-error-heading")).to_have_text(
        "404 NOT_FOUND: not visible to g1-outsider")
    expect(page.locator("#proposal-view")).to_be_hidden()
    expect(page.locator("#proposal-id")).to_have_text("")
    assert len(remembered(page)) == 3
    select_account(page, "")
    expect(page.locator("#workspace")).to_be_hidden()
    expect(page.locator("#sign-in-form")).to_be_visible()
    with page.expect_response(is_read) as info:
        select_account(page, "g1-member")
    assert info.value.status == 200
    expect(page.locator("#proposal-error")).to_be_hidden()
    expect_saved(page, fresh_db, third["proposalId"])
    sent = len(reads)
    with page.expect_response(demo_origin + "/groups/2/portfolio/history"):
        select_control(page, "#group", "2")
    expect(page.locator("#proposal-view")).to_be_hidden()
    expect(page.locator("#remembered-label")).to_have_text("Opened in this tab (Group 2)")
    expect(page.locator("#remembered option")).to_have_text(["None opened in Group 2"])
    expect(page.locator("#refresh-proposal")).to_be_disabled()
    assert len(reads) == sent
    with page.expect_response(demo_origin + "/groups/2/portfolio/history"):
        select_account(page, "g2-member")
    for proposal_id in (first["proposalId"], 999999):  # cross-group, then unknown
        fill_control(page, "#open-id", str(proposal_id))
        with page.expect_response(is_read) as info:
            click_control(page, "#open-proposal")
        assert info.value.status == 404
        assert info.value.url.endswith(f"/groups/2/proposals/{proposal_id}")
        validate_response("get", "/groups/{g}/proposals/{p}", 404, info.value.json())
        expect(page.locator("#proposal-error-heading")).to_have_text(
            "404 NOT_FOUND: not visible to g2-member")
        expect(page.locator("#proposal-view")).to_be_hidden()
    expect(page.locator("#remembered option")).to_have_text(["None opened in Group 2"])
    page.screenshot(path=tmp_path / "proposal-404.png", full_page=True)
    # Back in Group 1 as g1-member the tab's own Group 1 selection is read again.
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        select_account(page, "g1-member")
    expect_saved(page, fresh_db, third["proposalId"])
    with page.expect_response(is_read) as info:
        select_control(page, "#group", "1")
    assert info.value.status == 200
    expect(page.locator("#remembered")).to_have_value(str(third["proposalId"]))
    expect_saved(page, fresh_db, third["proposalId"])

    assert len(proposal_rows(fresh_db)) == 3
    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED_ERRORS.search(t)]
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_create_in_flight_interrupted_and_late_responses(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    posts = watch_posts(page)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(page, demo_origin)
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    before = both_portfolios(fresh_db)

    # PR-09: while Create is in flight the button is disabled and further
    # submissions (click, Enter, scripted submit) send nothing.
    new_proposal(page)
    held = []
    page.route("**/groups/1/proposals", lambda route: held.append(route))
    page.click("#create-proposal")
    expect(page.locator("#create-proposal")).to_be_disabled()
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#proposal-status")).to_contain_text(
        "Creating BUY 1 B in Group 1 as g1-member")
    # Same-group lookups wait too, so the create's own outcome is what the view shows.
    for locked in ("#open-proposal", "#remembered", "#refresh-proposal"):
        expect(page.locator(locked)).to_be_disabled()
    page.click("#create-proposal", force=True)
    page.press("#quantity", "Enter")
    page.evaluate("() => document.getElementById('draft-form').requestSubmit()")
    page.evaluate("() => new Promise(r => setTimeout(r, 200))")
    assert len(held) == 1 and len(posts) == 1
    with page.expect_response(is_create) as info:
        held[0].continue_()
    assert info.value.status == 201
    page.unroute("**/groups/1/proposals")
    single = info.value.json()
    for unlocked in ("#create-proposal", "#open-proposal", "#remembered", "#refresh-proposal"):
        expect(page.locator(unlocked)).to_be_enabled()
    expect_saved(page, fresh_db, single["proposalId"])
    assert len(proposal_rows(fresh_db)) == 1 and len(posts) == 1
    assert both_portfolios(fresh_db) == before

    # PR-10: the service saves the draft but its response is lost on the way back.
    # The page says the outcome is unknown, does not retry, and the ID opens it.
    lost = {}

    def lose_response(route):
        lost["body"] = route.fetch().json()  # really sent to and answered by the service
        route.abort()

    new_proposal(page)
    page.route("**/groups/1/proposals", lose_response)
    page.fill("#quantity", "3")
    page.click("#create-proposal")
    expect(page.locator("#proposal-error-heading")).to_have_text(
        "No response: the proposal may have been created")
    expect(page.locator("#proposal-error-text")).to_contain_text("does not retry automatically")
    expect(page.locator("#proposal-error-text")).to_contain_text("select Open")
    expect(page.locator("#proposal-view")).to_be_hidden()
    expect(page.locator("#create-proposal")).to_be_enabled()
    expect(page.locator("#detail-status")).to_have_text("no response")
    page.unroute("**/groups/1/proposals")
    page.evaluate("() => new Promise(r => setTimeout(r, 300))")
    assert len(posts) == 2  # no automatic retry
    rows = proposal_rows(fresh_db)
    assert rows[-1] == (lost["body"]["proposalId"], 1, "BUY", "B", 3, "DRAFT", 0)
    assert len(rows) == 2 and both_portfolios(fresh_db) == before
    assert remembered(page) == [str(single["proposalId"])]
    page.screenshot(path=tmp_path / "proposal-uncertain.png", full_page=True)
    fill_control(page, "#open-id", str(lost["body"]["proposalId"]))
    with page.expect_response(is_read) as info:
        click_control(page, "#open-proposal")
    assert info.value.status == 200
    expect(page.locator("#proposal-error")).to_be_hidden()
    expect_saved(page, fresh_db, lost["body"]["proposalId"])

    # PR-11: a create held while the context moves to Group 2 is delivered late
    # and ignored; its saved terms never appear as the current proposal.
    new_proposal(page)
    held = []
    page.route("**/groups/1/proposals", lambda route: held.append(route))
    page.fill("#quantity", "4")
    page.click("#create-proposal")
    expect(page.locator("#proposal-status")).to_contain_text("Creating BUY 4 B")
    with page.expect_response(demo_origin + "/groups/2/portfolio/history"):
        select_control(page, "#group", "2")
    with page.expect_response(demo_origin + "/groups/2/portfolio/history"):
        select_account(page, "g2-member")
    expect(page.locator("#create-proposal")).to_be_disabled()  # still one in flight
    with page.expect_response(is_create) as info:
        held[0].continue_()
    late = info.value
    assert late.status == 201
    late.finished()
    page.unroute("**/groups/1/proposals")
    page.evaluate("() => new Promise(r => setTimeout(r, 100))")
    late_id = late.json()["proposalId"]
    assert proposal_rows(fresh_db)[-1] == (late_id, 1, "BUY", "B", 4, "DRAFT", 0)
    expect(page.locator("#create-proposal")).to_be_enabled()
    expect(page.locator("#proposal-view")).to_be_hidden()
    expect(page.locator("#proposal-error")).to_be_hidden()
    assert str(late_id) not in page.locator("#proposal").inner_text()
    expect(page.locator("#remembered option")).to_have_text(["None opened in Group 2"])
    assert not page.locator("#detail-request").inner_text().startswith("POST")
    assert both_portfolios(fresh_db) == before
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        select_account(page, "g1-member")
    expect(page.locator("#proposal-view")).to_be_hidden()
    assert str(late_id) not in remembered(page)
    with page.expect_response(is_read):
        select_control(page, "#remembered", str(lost["body"]["proposalId"]))
    expect_saved(page, fresh_db, lost["body"]["proposalId"])

    # PR-12: in a tab whose AbortController cannot cancel, an obsolete read
    # (success, then a 401 error) is really delivered and ignored.
    guarded = page.context.browser.new_context().new_page()
    guarded.on("console", lambda m: m.type == "error" and evidence["console"].append(m.text))
    guarded.add_init_script("AbortController.prototype.abort = function () {};")
    with guarded.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(guarded, demo_origin)
    for proposal_id in (single["proposalId"], lost["body"]["proposalId"]):
        fill_control(guarded, "#open-id", str(proposal_id))
        with guarded.expect_response(is_read):
            click_control(guarded, "#open-proposal")
        expect_saved(guarded, fresh_db, proposal_id)
    held = []
    old = f"**/groups/1/proposals/{single['proposalId']}"
    guarded.route(old, lambda route: held.append(route))
    select_control(guarded, "#remembered", str(single["proposalId"]))
    expect(guarded.locator("#proposal-status")).to_contain_text(
        f"Loading proposal {single['proposalId']}")
    with guarded.expect_response(is_read):
        select_control(guarded, "#remembered", str(lost["body"]["proposalId"]))
    expect_saved(guarded, fresh_db, lost["body"]["proposalId"])
    with guarded.expect_response(is_read) as info:
        held[0].continue_()
    assert info.value.status == 200 and info.value.json()["quantity"] == 1
    info.value.finished()
    guarded.evaluate("() => new Promise(r => setTimeout(r, 100))")
    expect_saved(guarded, fresh_db, lost["body"]["proposalId"])
    expect(guarded.locator("#detail-request")).to_have_text(
        f"GET /groups/1/proposals/{lost['body']['proposalId']}")
    # A late denial from an earlier account must not clear the new session.
    select_account(guarded, "g1-outsider")
    held = []
    denied = f"**/groups/1/proposals/{lost['body']['proposalId']}"
    guarded.route(denied, lambda route: held.append((route, route.fetch())))
    click_control(guarded, "#refresh-proposal")
    expect(guarded.locator("#proposal-status")).to_contain_text("Refreshing")
    deadline = time.monotonic() + 3
    while not held and time.monotonic() < deadline:
        guarded.wait_for_timeout(10)
    assert held
    guarded.unroute(denied)
    with guarded.expect_response(is_read) as info:
        select_account(guarded, "g1-member")
    assert info.value.status == 200
    with guarded.expect_response(is_read) as info:
        held[0][0].fulfill(response=held[0][1])
    assert info.value.status == 404
    info.value.finished()
    guarded.evaluate("() => new Promise(r => setTimeout(r, 100))")
    expect(guarded.locator("#proposal-error")).to_be_hidden()
    expect_saved(guarded, fresh_db, lost["body"]["proposalId"])
    assert_no_token_leak(guarded, tokens)
    guarded.close()

    assert both_portfolios(fresh_db) == before
    assert_no_token_leak(page, tokens)
    draft_url = demo_origin + "/groups/1/proposals"
    # Sign-out may cancel the active proposal read before its body arrives.
    # The guarded profile above separately proves obsolete delivery is ignored.
    planned = {draft_url, demo_origin + f"/groups/1/proposals/{lost['body']['proposalId']}"}
    assert draft_url in evidence["failed"]
    assert set(evidence["failed"]) <= planned
    evidence["console"] = [t for t in evidence["console"] if not PLANNED_ERRORS.search(t)
                           and "net::ERR_FAILED" not in t]
    assert_clean_evidence(evidence, demo_origin, aborted=planned)


@pytest.mark.browser
def test_details_keyboard_and_narrow_layout_for_proposals(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(page, demo_origin)
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    before = both_portfolios(fresh_db)

    # PR-13: keyboard only: focus is visible on the draft controls, and Enter in
    # the quantity field submits the form.
    new_proposal(page)
    page.focus("#proposal-heading")
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "side"
    outline = page.evaluate(
        "() => getComputedStyle(document.activeElement).outlineStyle + ' ' "
        "+ getComputedStyle(document.activeElement).outlineWidth")
    assert outline == "solid 3px"
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "quantity"
    page.keyboard.press("End")
    page.keyboard.press("Backspace")
    page.keyboard.type("2")
    with page.expect_response(is_create) as info:
        page.keyboard.press("Enter")
    response = info.value
    assert response.status == 201
    body = response.json()
    assert proposal_rows(fresh_db) == [(body["proposalId"], 1, "BUY", "B", 2, "DRAFT", 0)]
    assert both_portfolios(fresh_db) == before
    expect_saved(page, fresh_db, body["proposalId"])

    # PR-14: the details disclosure shows the sanitized create request and result.
    page.click("#request-details summary")
    expect(page.locator("#request-details")).to_have_attribute("open", "")
    expect(page.locator("#detail-request")).to_have_text("POST /groups/1/proposals")
    expect(page.locator("#detail-request-body")).to_have_text(
        '{"side":"BUY","securityId":"B","quantity":2}')
    expect(page.locator("#detail-authorization")).to_have_text("Bearer token sent (value hidden)")
    expect(page.locator("#detail-status")).to_have_text(re.compile(r"^201 "))
    expect(page.locator("#detail-request-id")).to_have_text(response.headers["x-request-id"])
    assert json.loads(page.locator("#detail-body").inner_text()) == body
    page.screenshot(path=tmp_path / "proposal-desktop.png", full_page=True)

    # PR-15 (expected error demos): a new identity starts with empty details, and
    # Create is refused by the service for an outsider (404) and with no token (401).
    held = []
    reads = (f"**/groups/1/proposals/{body['proposalId']}", "**/groups/1/portfolio/history")
    for pattern in reads:
        page.route(pattern, lambda route: held.append(route))
    select_account(page, "g1-outsider")
    expect(page.locator("#proposal-status")).to_contain_text("as g1-outsider")
    expect(page.locator("#details-empty")).to_be_visible()
    expect(page.locator("#details-list")).to_be_hidden()
    expect(page.locator("#detail-body")).to_have_text("")
    expect(page.locator("#detail-request-body")).to_have_text("")
    assert len(held) == 2
    for route in held:
        with page.expect_response(lambda r: r.url == route.request.url) as info:
            route.continue_()
        assert info.value.status == 404
    for pattern in reads:
        page.unroute(pattern)
    expect(page.locator("#proposal-error-heading")).to_have_text(
        "404 NOT_FOUND: not visible to g1-outsider")
    saved = proposal_rows(fresh_db)
    for profile, status, heading in (
        ("g1-outsider", 404, "404 NOT_FOUND: not visible to g1-outsider"),
    ):
        if page.locator("#profile").input_value() != profile:
            with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
                select_account(page, profile)
        response = create(page, fresh_db)
        assert response.status == status
        validate_response("post", "/groups/{g}/proposals", status, response.json())
        if not profile:
            assert response.request.header_value("authorization") is None
        expect(page.locator("#proposal-error-heading")).to_have_text(heading)
        expect(page.locator("#proposal-view")).to_be_hidden()
        expect(page.locator("#create-proposal")).to_be_enabled()
    assert proposal_rows(fresh_db) == saved and both_portfolios(fresh_db) == before

    # PR-16: a server failure on Create is not a confirmed business failure
    # (a contract-valid 503 from targeted response control).
    select_account(page, "g1-member")
    new_proposal(page)
    failure = {"code": "SERVICE_UNAVAILABLE", "message": "The service is temporarily unavailable."}
    validate_response("post", "/groups/{g}/proposals", 503, failure)
    page.route("**/groups/1/proposals", lambda route: route.fulfill(status=503, json=failure))
    page.click("#create-proposal")
    expect(page.locator("#proposal-error-heading")).to_have_text(
        "503 SERVICE_UNAVAILABLE: the proposal may have been created")
    expect(page.locator("#proposal-error-text")).to_contain_text("does not retry automatically")
    expect(page.locator("#create-proposal")).to_be_enabled()
    page.unroute("**/groups/1/proposals")
    assert proposal_rows(fresh_db) == saved

    # PR-13 (narrow): the form and lookup stack in one column without scrolling sideways.
    page.set_viewport_size({"width": 390, "height": 844})
    boxes = [page.locator(s).bounding_box() for s in ("#side", "#security", "#quantity",
                                                      "#create-proposal")]
    for upper, lower in zip(boxes, boxes[1:]):
        assert lower["y"] >= upper["y"] + upper["height"] - 1
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    reveal(page, "#open-id")
    for selector in ("#side", "#quantity", "#create-proposal", "#open-id", "#open-proposal",
                     "#remembered", "#refresh-proposal", "#proposal-error"):
        box = page.locator(selector).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 390, selector
    page.screenshot(path=tmp_path / "proposal-narrow.png", full_page=True)
    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED_ERRORS.search(t)
                           and "status of 503" not in t]
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_copy_legacy_draft_uses_saved_terms_and_current_identity(
        page, demo_origin, fresh_db, evidence):
    # Explicitly legacy rows model the preserved migration output. The populated
    # migration and historical scenario bodies are exercised through live HTTP
    # in test_legacy_upgrade; this check drives the actual copy control.
    with psycopg.connect(fresh_db) as conn:
        legacy_id = conn.execute(
            "INSERT INTO proposals (group_id, side, security_id, quantity, draft_version, legacy) "
            "VALUES (1,'SELL','A',2,0,TRUE) RETURNING id").fetchone()[0]
    before = both_portfolios(fresh_db)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(page, demo_origin)
    fill_control(page, "#open-id", str(legacy_id))
    with page.expect_response(is_read):
        click_control(page, "#open-proposal")
    expect(page.locator("#proposal-author")).to_have_text("Unknown (legacy)")
    expect(page.locator("#copy-proposal")).to_be_visible()
    # The independent creation form does not alter the terms being copied.
    new_proposal(page)
    page.select_option("#side", "BUY")
    page.select_option("#security", "C")
    page.fill("#quantity", "19")
    page.click("#cancel-proposal")
    fill_control(page, "#open-id", str(legacy_id))
    click_control(page, "#open-proposal")
    expect(page.locator("#copy-proposal")).to_be_visible()
    with page.expect_response(is_read):
        select_account(page, "g1-approver2")
    with page.expect_response(is_create) as info:
        page.get_by_role("button", name="Copy to my draft").click()
    response = info.value
    assert response.status == 201
    copied = response.json()
    validate_response("post", "/groups/{g}/proposals", 201, copied)
    assert json.loads(response.request.post_data) == {
        "side": "SELL", "securityId": "A", "quantity": 2}
    assert response.request.header_value("idempotency-key")
    assert copied["proposalId"] != legacy_id and copied["author"] == "g1-approver2"
    assert copied["state"] == "DRAFT" and copied["scenarios"] == []
    expect_saved(page, fresh_db, copied["proposalId"])
    expect(page.locator("#proposal-author")).to_have_text("g1-approver2")
    expect(page.locator("#copy-proposal")).to_be_hidden()
    assert both_portfolios(fresh_db) == before
    with psycopg.connect(fresh_db) as conn:
        assert conn.execute("SELECT legacy, author_subject, state, quantity FROM proposals "
                            "WHERE id=%s", (legacy_id,)).fetchone() == (True, None, "DRAFT", 2)
    # The original draft remains readable, but an outsider cannot see or copy it.
    fill_control(page, "#open-id", str(legacy_id))
    with page.expect_response(is_read):
        click_control(page, "#open-proposal")
    with page.expect_response(is_read) as denied:
        select_account(page, "g1-outsider")
    assert denied.value.status == 404
    expect(page.locator("#copy-proposal")).to_be_hidden()
    assert len(proposal_rows(fresh_db)) == 2
    assert_clean_evidence(evidence, demo_origin)


EXECUTED_ROWS = {
    "PR-17": test_copy_legacy_draft_uses_saved_terms_and_current_identity,
    **{row: test_create_open_select_and_refresh_saved_proposals
       for row in ("PR-01", "PR-02", "PR-03", "PR-04", "PR-05", "PR-06", "PR-07", "PR-08")},
    **{row: test_create_in_flight_interrupted_and_late_responses
       for row in ("PR-09", "PR-10", "PR-11", "PR-12")},
    **{row: test_details_keyboard_and_narrow_layout_for_proposals
       for row in ("PR-13", "PR-14", "PR-15", "PR-16")},
}
