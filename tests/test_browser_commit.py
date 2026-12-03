"""Real Chromium commits proposals and replays exact requests (ticket #28).

Course: Ch. 3 §§3.2-3.4 and ADR-0005 (a request is identified by its raw
bytes under an Idempotency-Key; the stored status and body replay, business
failures included; a changed request under the same key is refused): the page
freezes one attempt's group, method, path, body bytes and key before sending
and its Retry/replay control resends exactly that. Ch. 7 §7.1.4 and ADR-0003
(decide under the portfolio row lock, store the command and its outcome
atomically): every clicked commit or replay is checked against the ledger,
balances, version and stored outcomes read back with SQL. Ch. 8 §8.5 and
ADR-0004 (authorization at the service boundary on every action): a non-author's
attempt is the real 403, and each replay is authorized again.

Chromium clicks the real Commit proposal and Retry/replay last commit controls
of the `frontend/` client; every request reaches the production app factory
in a separate process with explicit demo mode and prices-demo-v2, on a
disposable seeded PostgreSQL database.

Network control is used only to hold a response (in flight, late delivery
after a context change) or to drop the response of a commit the service
really executed and stored (Outcome unknown). The changed-body same-key check
is a real HTTP request, not a page control.

Rows CM-01 to CM-15 of `docs/control-inventory.md` are executed here.
Missing packages or browsers fail; nothing here is ever skipped.
"""

import json
import re

import psycopg
import pytest
from demo_browser import (
    click_control, open_workspace, reveal, select_account, select_control,
)
from playwright.sync_api import expect

from contract import validate_response
from live_server import approve_proposal, request_json, wait_scenario
from test_browser_analysis import (
    analyze, expect_review, is_analyze, is_scenario_read, open_page, proposal_state, saved, wait,
)
from test_browser_proposals import create, is_read, watch_posts
from test_browser_workspace import (  # noqa: F401 (fixtures used by name)
    assert_clean_evidence, assert_no_token_leak, captures_off, demo_origin, demo_tokens,
    evidence, portfolio_rows,
)

COMMIT = re.compile(r"/groups/\d+/proposals/\d+/commit$")
COMMIT_PATH = "/groups/{g}/proposals/{p}/commit"
PLANNED = re.compile(r"status of (401|403|404|409) \((UNAUTHORIZED|FORBIDDEN|NOT FOUND|"
                     r"CONFLICT)\)|net::ERR_FAILED", re.IGNORECASE)


def is_commit(response):
    return COMMIT.search(response.url) is not None and response.request.method == "POST"


def ledger_rows(url):
    """Independent SQL readback of every ledger transaction."""
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT id, group_id, proposal_id, side, security_id, quantity, portfolio_version "
            "FROM ledger_transactions ORDER BY id").fetchall()


def outcomes(url):
    """Stored Apply outcomes: draft keys have their own assertions in #33."""
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT group_id, idempotency_key, method, path, status_code, response_body "
            "FROM idempotency_outcomes WHERE path LIKE '%/commit' ORDER BY id").fetchall()


def commit_state(url):
    """Everything a commit may change, for before/after comparisons."""
    return portfolio_rows(url, 1), portfolio_rows(url, 2), ledger_rows(url), outcomes(url)


def watch_commits(page):
    """Every commit request the page sends: (body bytes, key, authorization sent)."""
    sent = []
    page.on("request", lambda r: COMMIT.search(r.url) and r.method == "POST" and sent.append(
        (r.post_data, r.headers.get("idempotency-key"), "authorization" in r.headers)))
    return sent


def money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def read_approval(page):
    """Read and wait for the displayed approval before attempting a fresh Apply."""
    click_control(page, "#refresh-proposal")
    expect(page.locator("#proposal-review-status")).to_have_text("APPROVED")
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")


def commit_ok(page, origin, button="#commit"):
    """Click a commit control expecting 201; wait for the portfolio and proposal re-reads."""
    if button == "#commit":
        read_approval(page)
        page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_response(is_read):
        with page.expect_response(origin + "/groups/1/portfolio/history"):
            with page.expect_response(is_commit) as info:
                click_control(page, button)
    assert info.value.status == 201, info.value.text()
    expect(page.locator("#receipt-transaction")).to_have_text(str(info.value.json()["transactionId"]))
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")
    return info.value


def commit_refused(page, button="#commit"):
    if button == "#commit":
        read_approval(page)
        page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_response(is_commit) as info:
        click_control(page, button)
    return info.value


def expect_target(page, proposal_id, scenario_id, version):
    reveal(page, "#commit-target")
    expect(page.locator("#commit-target")).to_be_visible()
    expect(page.locator("#commit-proposal-id")).to_have_text(str(proposal_id))
    expect(page.locator("#commit-scenario-id")).to_have_text(str(scenario_id))
    expect(page.locator("#commit-expected-version")).to_have_text(str(version))


def expect_attempt(page, proposal_id, scenario_id, version, key):
    body = json.dumps({"scenarioId": scenario_id, "expectedVersion": version, "expectedRevision": 1},
                      separators=(",", ":"))
    reveal(page, "#attempt-list")
    expect(page.locator("#attempt-list")).to_be_visible()
    expect(page.locator("#attempt-request")).to_have_text(
        f"POST /groups/1/proposals/{proposal_id}/commit (proposal {proposal_id}, scenario "
        f"{scenario_id}, expectedVersion {version})")
    expect(page.locator("#attempt-body")).to_have_text(body)
    expect(page.locator("#attempt-key")).to_have_text(key)
    return body


def expect_receipt(page, body):
    """The receipt shows exactly the commit response `body`."""
    expect(page.locator("#receipt")).to_be_visible()
    expect(page.locator("#receipt-transaction")).to_have_text(str(body["transactionId"]))
    expect(page.locator("#receipt-proposal")).to_have_text(str(body["proposalId"]))
    expect(page.locator("#receipt-version")).to_have_text(str(body["portfolioVersion"]))
    expect(page.locator("#receipt-cash")).to_have_text(f"CAD {body['cashCad']}")
    rows = page.locator("#receipt-holdings-body tr")
    shown = [(rows.nth(i).locator("th").inner_text(), rows.nth(i).locator("td").inner_text())
             for i in range(rows.count())]
    assert shown == [(h["securityId"], str(h["quantity"])) for h in body["holdings"]]


def expect_no_outcome(page):
    for selector in ("#receipt", "#commit-error", "#commit-unknown"):
        expect(page.locator(selector)).to_be_hidden()


def reread_as(page, profile):
    """Change the profile while a proposal is active; wait for its scenario read."""
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            select_account(page, profile)


def api_commit(origin, url, side, security, quantity, key):
    """Draft, analyze and commit one trade through the API as g1-approver2."""
    status, proposal = request_json(origin, "/groups/1/proposals", "g1-approver2",
                                    {"side": side, "securityId": security, "quantity": quantity})
    assert status == 201
    pid = proposal["proposalId"]
    status, scenario = request_json(origin, f"/groups/1/proposals/{pid}/scenarios",
                                    "g1-approver2", {})
    assert wait_scenario(origin, scenario, "g1-approver2")[1]["status"] == "READY"
    assert status == 202
    approve_proposal(origin, pid)
    version = portfolio_rows(url, 1)["version"]
    status, body = request_json(origin, f"/groups/1/proposals/{pid}/commit", "g1-approver2",
                                {"scenarioId": scenario["scenarioId"],
                                 "expectedVersion": version}, key=key)
    assert status == 201, body
    return body


def expect_committed_live(page, url, pid, receipt):
    """SQL readback equals the receipt; the refreshed portfolio and proposal show it."""
    live = portfolio_rows(url, 1)
    assert receipt["portfolioVersion"] == live["version"]
    assert receipt["cashCad"] == money(live["cash_cents"])
    assert [(h["securityId"], h["quantity"]) for h in receipt["holdings"]] == live["holdings"]
    assert proposal_state(url, pid) == "COMMITTED"
    expect(page.locator("#portfolio-version")).to_have_text(str(live["version"]))
    expect(page.locator("#portfolio-cash")).to_have_text(f"CAD {money(live['cash_cents'])}")
    expect(page.locator("#proposal-state")).to_have_text("COMMITTED")
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#commit-target")).to_be_hidden()
    expect(page.locator("#commit-note")).to_have_text(
        f"Proposal {pid} is COMMITTED, so a new commit is not offered. Retry/replay last commit "
        "stays available for this tab's last attempt.")
    expect(page.locator("#analyze")).to_be_disabled()
    expect(page.locator("#replay-commit")).to_be_enabled()


@pytest.mark.browser
def test_member_refusal_commit_receipt_and_exact_replay(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    posts = watch_posts(page)
    sent = watch_commits(page)
    open_page(page, demo_origin)
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#replay-commit")).to_be_disabled()
    expect(page.locator("#commit-note")).to_have_text(
        "Open a DRAFT proposal and choose a READY analysis to commit it.")
    expect(page.locator("#attempt-note")).to_have_text(
        "No commit attempted in Group 1 from this tab.")
    select_account(page, "g1-approver1")
    pid = create(page, fresh_db, side="BUY", security="C", quantity="2").json()["proposalId"]
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#commit-note")).to_have_text(
        f"Choose a READY analysis of proposal {pid} to commit it.")
    response, read = analyze(page)
    sid = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid)

    reread_as(page, "g1-member")

    # CM-01: the commit area names the reviewed proposal, scenario and version,
    # with the author guidance; nothing was committed by analyzing.
    expect_target(page, pid, sid, 0)
    expect(page.locator("#commit")).to_be_enabled()
    expect(page.locator("#commit")).to_have_text("Apply trade")
    expect(page.locator("#apply-demo summary")).to_contain_text("test non-author Apply")
    expect(page.locator("#apply-blocker")).to_contain_text("Only the author may Apply")
    expect(page.locator("#commit-note")).to_have_text(
        "Only the author may Apply. A non-author attempt returns 403. "
        f"Commit sends scenario {sid} and expectedVersion 0, exactly as reviewed. Refreshing the "
        "portfolio does not change them: if the portfolio has moved, the service refuses with "
        "409 STALE_PORTFOLIO and nothing is traded.")
    assert not [p for p in posts if COMMIT.search(p)]
    seeded = commit_state(fresh_db)
    assert seeded[2] == [] and seeded[3] == []

    # CM-02 (expected error demo): a member's attempt is the real 403; the key stays unbound.
    refused = commit_refused(page)
    assert refused.status == 403
    validate_response("post", COMMIT_PATH, 403, refused.json())
    assert refused.json()["code"] == "FORBIDDEN"
    member_body, member_key, authorized = sent[0]
    assert authorized and re.fullmatch(r"commit-[0-9a-f]{32}", member_key)
    assert member_body == expect_attempt(page, pid, sid, 0, member_key)
    expect(page.locator("#commit-error-heading")).to_have_text(
        "403 FORBIDDEN: author required")
    expect(page.locator("#commit-error-text")).to_contain_text(
        "g1-member is not the author of proposal")
    expect(page.locator("#commit-error-text")).to_contain_text("the key was not used")
    expect(page.locator("#receipt")).to_be_hidden()
    expect(page.locator("#commit")).to_be_enabled()
    expect(page.locator("#replay-commit")).to_be_enabled()
    assert commit_state(fresh_db) == seeded

    # CM-03: the author's Commit is a new attempt with a fresh key; in flight
    # both controls are locked and extra clicks send nothing; then the receipt.
    reread_as(page, "g1-approver1")
    expect_no_outcome(page)
    expect_target(page, pid, sid, 0)
    expect_attempt(page, pid, sid, 0, member_key)  # the tab's frozen attempt is kept
    held = []
    page.route(f"**/groups/1/proposals/{pid}/commit", lambda route: held.append(route))
    page.once("dialog", lambda dialog: dialog.accept())
    click_control(page, "#commit")
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#commit")).to_have_text("Applying…")
    expect(page.locator("#replay-commit")).to_be_disabled()
    expect(page.locator("#analyze")).to_be_disabled()
    expect(page.locator("#commit-section")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#commit-status")).to_have_text(
        f"Committing proposal {pid} (scenario {sid}, expectedVersion 0) as g1-approver1…")
    click_control(page, "#commit", force=True)
    click_control(page, "#replay-commit", force=True)
    page.evaluate("() => { document.getElementById('commit').click();"
                  " document.getElementById('replay-commit').click(); }")
    wait(page, 200)
    assert len(held) == 1 and len(sent) == 2
    first_body, first_key, _ = sent[1]
    assert first_key != member_key and first_body == member_body
    expect_attempt(page, pid, sid, 0, first_key)
    with page.expect_response(is_read):
        with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
            with page.expect_response(is_commit) as info:
                held[0].continue_()
    page.unroute(f"**/groups/1/proposals/{pid}/commit")
    assert info.value.status == 201
    receipt = info.value.json()
    validate_response("post", COMMIT_PATH, 201, receipt)
    assert receipt["proposalId"] == pid and receipt["portfolioVersion"] == 1
    assert receipt["cashCad"] == "80.00"
    assert receipt["holdings"] == [{"securityId": "A", "quantity": 1},
                                   {"securityId": "C", "quantity": 2}]
    expect_receipt(page, receipt)
    expect(page.locator("#receipt-note")).to_have_text("Cash and holdings reflect the trade at the version shown.")
    expect(page.locator("#commit-section")).to_have_attribute("aria-busy", "false")
    expect(page.locator("#commit-status")).to_have_text(
        f"Committed: transaction {receipt['transactionId']} as g1-approver1. The live portfolio "
        "and proposal above are read again from the service.")
    ledger = ledger_rows(fresh_db)
    assert ledger == [(receipt["transactionId"], 1, pid, "BUY", "C", 2, 1)]
    assert outcomes(fresh_db) == [(1, first_key, "POST", f"/groups/1/proposals/{pid}/commit",
                                   201, receipt)]
    expect_committed_live(page, fresh_db, pid, receipt)
    # Historical analyses stay readable for the COMMITTED proposal.
    expect_review(page, saved(fresh_db, sid))
    expect(page.locator("#scenario-select")).to_be_enabled()
    page.screenshot(path=tmp_path / "commit-receipt.png", full_page=True)

    # CM-04: Retry/replay after success resends the same bytes and key and
    # returns the stored receipt without another trade.
    after = commit_state(fresh_db)
    response = commit_ok(page, demo_origin, "#replay-commit")
    assert sent[2][:2] == (first_body, first_key)
    assert response.json() == receipt
    expect_receipt(page, receipt)
    expect(page.locator("#receipt-note")).to_contain_text("Replay returned the saved receipt.")
    assert commit_state(fresh_db) == after

    # CM-05: the receipt is not live state: another trade moves the portfolio,
    # and Refresh portfolio shows it while the receipt keeps its own values.
    api_commit(demo_origin, fresh_db, "SELL", "A", 1, "cm-05")
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        click_control(page, "#detail-refresh-portfolio")
    expect(page.locator("#portfolio-version")).to_have_text("2")
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 180.00")
    expect_receipt(page, receipt)
    moved = commit_state(fresh_db)

    # CM-06 (expected error demos): each replay is authorized again as the
    # current profile; refusals trade nothing and clear protected views.
    reread_as(page, "g1-member")
    expect_receipt(page, receipt)  # group Writers may read the applied outcome
    expect(page.locator("#commit-error")).to_be_hidden()
    expect(page.locator("#commit-unknown")).to_be_hidden()
    refused = commit_refused(page, "#replay-commit")
    assert refused.status == 403 and sent[3][:2] == (first_body, first_key)
    expect(page.locator("#commit-error-heading")).to_have_text(
        "403 FORBIDDEN: author required")
    with page.expect_response(is_read) as info:
        select_account(page, "g1-outsider")
    assert info.value.status == 404
    refused = commit_refused(page, "#replay-commit")
    assert refused.status == 404
    validate_response("post", COMMIT_PATH, 404, refused.json())
    expect(page.locator("#commit-error-heading")).to_have_text(
        "404 NOT_FOUND: not visible to g1-outsider")
    for view in ("#proposal-view", "#scenario-view", "#portfolio-view", "#receipt"):
        expect(page.locator(view)).to_be_hidden()
    select_account(page, "")
    expect(page.locator("#workspace")).to_be_hidden()
    status, body = request_json(demo_origin, f"/groups/1/proposals/{pid}/commit",
                               body=first_body.encode(), key=first_key)
    assert status == 401
    validate_response("post", COMMIT_PATH, 401, body)
    assert commit_state(fresh_db) == moved

    # CM-07: the same key with a changed body is refused over real HTTP; the
    # page's replay of the frozen attempt still returns the stored receipt.
    changed = {"scenarioId": sid, "expectedVersion": 2}
    status, body = request_json(demo_origin, f"/groups/1/proposals/{pid}/commit",
                                "g1-approver1", changed, key=first_key)
    assert status == 409 and body["code"] == "IDEMPOTENCY_KEY_REUSED"
    validate_response("post", COMMIT_PATH, 409, body)
    assert commit_state(fresh_db) == moved
    reread_as(page, "g1-approver1")
    response = commit_ok(page, demo_origin, "#replay-commit")
    assert response.json() == receipt and sent[-1][:2] == (first_body, first_key)
    expect_receipt(page, receipt)
    assert commit_state(fresh_db) == moved
    assert len(ledger_rows(fresh_db)) == 2

    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_outcome_unknown_after_a_real_commit_and_exact_replay(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    posts = watch_posts(page)
    sent = watch_commits(page)
    open_page(page, demo_origin)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        select_account(page, "g1-approver1")
    pid = create(page, fresh_db, side="BUY", security="C", quantity="1").json()["proposalId"]
    response, _ = analyze(page)
    sid = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid)
    before = commit_state(fresh_db)

    # CM-08: the service really commits; its response is lost before the page
    # sees it. The database change is proven before the response is dropped.
    lost = {}

    def lose_response(route):
        real = route.fetch()
        lost["status"], lost["body"] = real.status, real.json()
        lost["state"] = commit_state(fresh_db)
        lost["proposal"] = proposal_state(fresh_db, pid)
        route.abort()

    read_approval(page)
    page.route(f"**/groups/1/proposals/{pid}/commit", lose_response)
    page.once("dialog", lambda dialog: dialog.accept())
    click_control(page, "#commit")
    expect(page.locator("#commit-unknown-heading")).to_have_text("Outcome unknown (no response)")
    expect(page.locator("#commit-unknown-text")).to_contain_text("This is not a confirmed failure")
    expect(page.locator("#commit-unknown-text")).to_contain_text("does not retry automatically")
    expect(page.locator("#commit-unknown-text")).to_contain_text(
        "Select Retry/replay last commit to resend the same request with the same "
        "Idempotency-Key")
    expect(page.locator("#commit-error")).to_be_hidden()
    expect(page.locator("#receipt")).to_be_hidden()
    expect(page.locator("#detail-status")).to_have_text("no response")
    page.unroute(f"**/groups/1/proposals/{pid}/commit")
    assert lost["status"] == 201 and lost["proposal"] == "COMMITTED"
    portfolio, _, ledger, stored = lost["state"]
    assert portfolio["version"] == before[0]["version"] + 1
    assert portfolio["cash_cents"] == before[0]["cash_cents"] - 1000
    assert ledger == [(lost["body"]["transactionId"], 1, pid, "BUY", "C", 1, 1)]
    key = sent[0][1]
    assert stored == [(1, key, "POST", f"/groups/1/proposals/{pid}/commit", 201, lost["body"])]
    # No automatic retry, and no new attempt with a new key for the same proposal.
    wait(page, 300)
    assert len([p for p in posts if COMMIT.search(p)]) == 1
    expect(page.locator("#proposal-state")).to_have_text("DRAFT")  # not re-read: unknown
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#commit-note")).to_have_text(
        f"The outcome of the last commit attempt for proposal {pid} is unknown. Select "
        "Retry/replay last commit to resolve it with the same key; a new attempt is not offered "
        "until then.")
    expect(page.locator("#replay-commit")).to_be_enabled()
    expect_attempt(page, pid, sid, 0, key)
    assert commit_state(fresh_db) == lost["state"]
    page.screenshot(path=tmp_path / "commit-unknown.png", full_page=True)

    # CM-09: the exact replay returns the stored receipt; still one trade.
    response = commit_ok(page, demo_origin, "#replay-commit")
    assert sent[1] == sent[0]  # same body bytes, key and an authorization header
    assert response.json() == lost["body"]
    validate_response("post", COMMIT_PATH, 201, response.json())
    expect(page.locator("#commit-unknown")).to_be_hidden()
    expect_receipt(page, lost["body"])
    assert commit_state(fresh_db) == lost["state"]
    expect_committed_live(page, fresh_db, pid, lost["body"])
    page.screenshot(path=tmp_path / "commit-replayed.png", full_page=True)

    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin,
                          aborted={demo_origin + f"/groups/1/proposals/{pid}/commit"})


@pytest.mark.browser
def test_stale_conflict_stored_failure_legacy_commit_and_late_response(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    sent = watch_commits(page)
    open_page(page, demo_origin)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        select_account(page, "g1-approver1")
    pid = create(page, fresh_db, side="BUY", security="C", quantity="1").json()["proposalId"]
    response, _ = analyze(page)
    old_sid = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid)

    # CM-10 (expected error demo): the portfolio moves after the review. A
    # refresh shows the new live version but never rewrites the reviewed one;
    # the service's real 409 is shown with the reviewed values kept.
    api_commit(demo_origin, fresh_db, "SELL", "A", 1, "cm-10")
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        click_control(page, "#detail-refresh-portfolio")
    expect(page.locator("#portfolio-version")).to_have_text("1")
    expect(page.locator("#scenario-live-version")).to_have_text("1")
    expect_target(page, pid, old_sid, 0)
    moved = commit_state(fresh_db)
    refused = commit_refused(page)
    assert refused.status == 409
    stale = refused.json()
    validate_response("post", COMMIT_PATH, 409, stale)
    assert stale["code"] == "STALE_PORTFOLIO" and stale["currentVersion"] == 1
    stale_body, stale_key, _ = sent[0]
    assert json.loads(stale_body) == {"scenarioId": old_sid, "expectedVersion": 0, "expectedRevision": 1}
    expect(page.locator("#commit-error-heading")).to_have_text(
        "409 STALE_PORTFOLIO: the portfolio changed after this review")
    expect(page.locator("#commit-error-text")).to_contain_text(
        f"The service's portfolio is at version 1; this attempt sent the reviewed scenario "
        f"{old_sid} at expectedVersion 0.")
    expect(page.locator("#commit-error-text")).to_contain_text("Nothing was traded.")
    expect(page.locator("#commit-error-text")).to_contain_text(
        "Retry/replay last commit returns it unchanged")
    expect_target(page, pid, old_sid, 0)
    expect_review(page, saved(fresh_db, old_sid))
    expect(page.locator("#scenario-stale")).to_be_visible()
    expect(page.locator("#commit")).to_be_disabled()  # the refused scenario is not resent
    portfolios, _, ledger, stored = commit_state(fresh_db)
    assert (portfolios, ledger) == (moved[0], moved[2])
    assert stored == moved[3] + [(1, stale_key, "POST", f"/groups/1/proposals/{pid}/commit",
                                  409, stale)]
    page.screenshot(path=tmp_path / "commit-stale.png", full_page=True)

    # CM-11: replaying the stored business failure returns it unchanged.
    after = commit_state(fresh_db)
    replayed = commit_refused(page, "#replay-commit")
    assert replayed.status == 409 and replayed.json() == stale
    assert sent[1][:2] == (stale_body, stale_key)
    expect(page.locator("#commit-error-heading")).to_have_text(
        "409 STALE_PORTFOLIO: the portfolio changed after this review")
    assert commit_state(fresh_db) == after

    # CM-12: a repaired approval: Analyze again, review, then a new deliberate
    # Commit with a fresh key and the new reviewed version. While the Analyze
    # POST is held, neither commit control can send.
    held = []
    page.route(f"**/groups/1/proposals/{pid}/scenarios", lambda route: held.append(route))
    page.click("#analyze")
    expect(page.locator("#analyze")).to_have_text("Analyzing…")
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#replay-commit")).to_be_disabled()
    with page.expect_response(is_read):
        with page.expect_response(is_scenario_read):
            with page.expect_response(is_analyze) as accepted:
                held[0].continue_()
    page.unroute(f"**/groups/1/proposals/{pid}/scenarios")
    expect(page.locator("#replay-commit")).to_be_enabled()
    assert len(sent) == 2
    new_sid = accepted.value.json()["scenarioId"]
    expect_target(page, pid, new_sid, 1)
    expect_attempt(page, pid, old_sid, 0, stale_key)  # the old attempt is not rewritten
    response = commit_ok(page, demo_origin)
    new_body, new_key, _ = sent[2]
    assert new_key != stale_key
    assert json.loads(new_body) == {"scenarioId": new_sid, "expectedVersion": 1, "expectedRevision": 1}
    receipt = response.json()
    validate_response("post", COMMIT_PATH, 201, receipt)
    assert receipt["portfolioVersion"] == 2 and receipt["cashCad"] == "190.00"
    expect_receipt(page, receipt)
    expect_committed_live(page, fresh_db, pid, receipt)
    assert len(ledger_rows(fresh_db)) == 2

    # CM-13: an eligible legacy READY scenario without history still commits.
    # Opening another proposal clears the previous proposal's receipt.
    pid = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    expect_no_outcome(page)
    expect(page.locator("#commit-status")).to_have_text("")
    response, _ = analyze(page)
    legacy_id = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid)
    with psycopg.connect(fresh_db) as conn:
        conn.execute("UPDATE scenarios SET results = results - 'history' WHERE id = %s",
                     (legacy_id,))
    with page.expect_response(is_scenario_read) as read:
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    assert "history" not in read.value.json()
    expect(page.locator("#history-state")).to_contain_text("Historical chart unavailable")
    expect_target(page, pid, legacy_id, 2)
    response = commit_ok(page, demo_origin)
    legacy_receipt = response.json()
    validate_response("post", COMMIT_PATH, 201, legacy_receipt)
    assert legacy_receipt["portfolioVersion"] == 3 and legacy_receipt["cashCad"] == "90.00"
    expect_receipt(page, legacy_receipt)
    expect_committed_live(page, fresh_db, pid, legacy_receipt)
    assert ledger_rows(fresh_db)[-1][1:] == (1, pid, "BUY", "B", 1, 3)

    # CM-14: a commit held while the group changes is delivered late and shown
    # nowhere; back in Group 1 its frozen attempt replays to the stored receipt.
    pid = create(page, fresh_db, side="BUY", security="C", quantity="1").json()["proposalId"]
    response, _ = analyze(page)
    late_sid = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid)
    read_approval(page)
    held = []
    page.route(f"**/groups/1/proposals/{pid}/commit", lambda route: held.append(route))
    page.once("dialog", lambda dialog: dialog.accept())
    click_control(page, "#commit")
    expect(page.locator("#commit")).to_have_text("Applying…")
    late_key = sent[-1][1]
    with page.expect_response(demo_origin + "/groups/2/portfolio/history"):
        select_control(page, "#group", "2")
    expect_no_outcome(page)
    expect(page.locator("#commit-status")).to_have_text("")
    expect(page.locator("#attempt-list")).to_be_hidden()
    with page.expect_response(is_commit) as info:
        held[0].continue_()
    late = info.value
    assert late.status == 201
    late.finished()
    page.unroute(f"**/groups/1/proposals/{pid}/commit")
    wait(page, 200)
    expect_no_outcome(page)
    expect(page.locator("#commit-status")).to_have_text("")
    assert not page.locator("#detail-request").inner_text().startswith("POST")
    expect(page.locator("#replay-commit")).to_be_disabled()
    expect(page.locator("#attempt-note")).to_have_text(
        "No commit attempted in Group 2 from this tab.")
    assert ledger_rows(fresh_db)[-1][2] == pid  # it really committed
    committed = commit_state(fresh_db)
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            select_control(page, "#group", "1")
    expect_receipt(page, late.json())  # restored by a read, before exact replay
    expect(page.locator("#commit-error")).to_be_hidden()
    expect_attempt(page, pid, late_sid, 3, late_key)
    response = commit_ok(page, demo_origin, "#replay-commit")
    assert response.json() == late.json() and sent[-1][1] == late_key
    expect_receipt(page, late.json())
    assert commit_state(fresh_db) == committed

    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_commit_keyboard_details_and_narrow_layout(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    sent = watch_commits(page)
    open_page(page, demo_origin)
    select_account(page, "g1-approver1")
    pid = create(page, fresh_db, side="BUY", security="C", quantity="3").json()["proposalId"]
    response, _ = analyze(page)
    sid = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid)

    reread_as(page, "g1-member")

    # CM-15: keyboard only. Tab from Submit review through snapshot refresh to Commit
    # proposal and press Enter (the member's real 403); the details show the
    # frozen request without credentials. As an approver, Tab past the
    # commit control to Retry/replay last commit and press Enter.
    page.focus("#submit-review")
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "detail-refresh-portfolio"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.closest('details').id") == "apply-demo"
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "commit"
    outline = page.evaluate(
        "() => getComputedStyle(document.activeElement).outlineStyle + ' ' "
        "+ getComputedStyle(document.activeElement).outlineWidth")
    assert outline == "solid 3px"
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_response(is_commit) as info:
        page.keyboard.press("Enter")
    assert info.value.status == 403
    body, key, _ = sent[0]
    page.click("#request-details summary")
    expect(page.locator("#detail-request")).to_have_text(
        f"POST /groups/1/proposals/{pid}/commit")
    expect(page.locator("#detail-request-body")).to_have_text(body)
    expect(page.locator("#detail-key")).to_have_text(key)
    expect(page.locator("#detail-authorization")).to_have_text("Bearer token sent (value hidden)")
    expect(page.locator("#detail-status")).to_contain_text("403")
    expect(page.locator("#detail-body")).to_contain_text('"code": "FORBIDDEN"')
    page.screenshot(path=tmp_path / "commit-forbidden.png", full_page=True)
    reread_as(page, "g1-approver1")
    expect(page.locator("#portfolio")).to_have_attribute("aria-busy", "false")
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")
    expect(page.locator("#scenario-state")).to_have_text("READY")
    page.focus("#detail-refresh-portfolio")
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "commit"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.closest('details').id") == "apply-details"
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    replay = page.locator("#replay-commit")
    expect(replay).to_be_focused()
    expect(replay).to_be_enabled()
    with page.expect_response(is_read):
        with page.expect_response(is_commit) as info:
            page.keyboard.press("Enter")
    # The non-author's unbound key, replayed as the author, now executes once.
    assert info.value.status == 201 and sent[1] == sent[0]
    receipt = info.value.json()
    validate_response("post", COMMIT_PATH, 201, receipt)
    expect_receipt(page, receipt)
    assert ledger_rows(fresh_db) == [(receipt["transactionId"], 1, pid, "BUY", "C", 3, 1)]
    assert outcomes(fresh_db)[0][1] == key
    expect_attempt(page, pid, sid, 0, key)

    # CM-15 (narrow): commit controls, attempt and receipt stack within 390 px.
    page.set_viewport_size({"width": 390, "height": 844})
    expect(page.locator("#commit")).to_be_hidden()
    receipt_box = page.locator("#receipt").bounding_box()
    replay_box = page.locator("#replay-commit").bounding_box()
    assert replay_box["y"] >= receipt_box["y"] + receipt_box["height"] - 1
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    for selector in ("#replay-commit", "#attempt-list", "#receipt", "#receipt-holdings"):
        box = page.locator(selector).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 390, selector
    page.screenshot(path=tmp_path / "commit-narrow.png", full_page=True)
    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin)


EXECUTED_ROWS = {
    **{row: test_member_refusal_commit_receipt_and_exact_replay
       for row in ("CM-01", "CM-02", "CM-03", "CM-04", "CM-05", "CM-06", "CM-07")},
    **{row: test_outcome_unknown_after_a_real_commit_and_exact_replay
       for row in ("CM-08", "CM-09")},
    **{row: test_stale_conflict_stored_failure_legacy_commit_and_late_response
       for row in ("CM-10", "CM-11", "CM-12", "CM-13", "CM-14")},
    "CM-15": test_commit_keyboard_details_and_narrow_layout,
}


@pytest.mark.browser
def test_author_sees_blocked_apply_and_receipt_after_independent_review(page, demo_origin, fresh_db):
    open_page(page, demo_origin)
    pid = create(page, fresh_db, side="BUY", security="C", quantity="1").json()["proposalId"]
    accepted, _ = analyze(page)
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#apply-blocker")).to_contain_text("approval required")
    body = {"scenarioId": accepted.json()["scenarioId"], "expectedVersion": 0, "expectedRevision": 1}
    status, refused = request_json(demo_origin, f"/groups/1/proposals/{pid}/commit", "g1-member", body, key="missing-approval")
    assert status == 409 and refused["code"] == "APPROVAL_REQUIRED"
    path = f"/groups/1/proposals/{pid}/reviews"
    assert request_json(demo_origin, path, "g1-approver1",
                        {"verdict": "REQUEST_CHANGES", "reason": "Check exposure"})[0] == 200
    click_control(page, "#refresh-proposal")
    expect(page.locator("#apply-blocker")).to_contain_text("Outstanding change request")
    expect(page.locator("#commit")).to_be_disabled()
    status, refused = request_json(demo_origin, f"/groups/1/proposals/{pid}/commit", "g1-member", body, key="outstanding-request")
    assert status == 409 and refused["code"] == "CHANGES_REQUESTED"
    approve_proposal(demo_origin, pid)
    receipt = commit_ok(page, demo_origin).json()
    expect_receipt(page, receipt)
    assert len(ledger_rows(fresh_db)) == 1
