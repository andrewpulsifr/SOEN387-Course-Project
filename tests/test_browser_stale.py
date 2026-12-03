"""Two real tabs recover from a stale approval (ticket #29).

Course: Ch. 7 §§7.1.3-7.1.4 and ADR-0003 (the portfolio row lock serializes a
commit, while a version check protects a decision across requests and user
think time: `save_versioned` refuses a premise that moved), the proposal's
p3 §5 and ADR-0006 (a stale approver must request a new scenario against the
latest portfolio; a fresh read is not permission to approve), and Ch. 3 §3.3
with ADR-0005 (a stored failure stays the outcome of its own key). Tab A
reviews BUY 1 B at version 0; tab B commits SELL 1 A; tab A's genuinely
reviewed attempt gets the service's real 409, keeps its evidence labelled,
replays the stored failure unchanged, analyzes again and only then commits a
new attempt with a new key.

Chromium clicks the real controls of the `frontend/` client in two pages
with their own `sessionStorage`; every request reaches the production app
factory in a separate process with explicit demo mode and prices-demo-v2, on
a disposable seeded PostgreSQL database. Every outcome is checked against the
captured response, the contract schema and SQL readbacks of the ledger,
balances, version, proposals, stored scenario JSON and idempotency outcomes.

Network control is used only to hold real responses until after a context or
selection change (late delivery), in a tab whose `AbortController` cannot
cancel. Every conflict and refusal here is one the service returned.

Rows TT-01 to TT-12 of `docs/control-inventory.md` are executed here.
Missing packages or browsers fail; nothing here is ever skipped.
"""

import json
import re

import pytest
from demo_browser import (
    click_control, open_workspace, select_account, select_control,
)
from playwright.sync_api import expect

from contract import validate_response
from live_server import approve_proposal, request_json
from test_browser_analysis import (
    analyze, expect_cleared, expect_review, is_analyze, is_scenario_read, open_page, options,
    proposal_state, saved, scenario_rows, wait,
)
from test_browser_commit import (
    COMMIT_PATH, PLANNED, commit_ok, commit_refused, commit_state, expect_attempt,
    expect_no_outcome, expect_receipt, expect_target, is_commit, ledger_rows, outcomes,
    watch_commits,
)
from test_browser_proposals import create, is_read, proposal_rows, remembered, shown_proposal
from test_browser_workspace import (  # noqa: F401 (fixtures used by name)
    assert_clean_evidence, assert_no_token_leak, captures_off, demo_origin, demo_tokens,
    evidence, portfolio_rows, shown_portfolio,
)

STALE_LABEL = "Reviewed evidence kept: approval refused (409 STALE_PORTFOLIO)"


def new_tab(page, origin, evidence, profile, *, guarded=False):
    """Open another tab (its own sessionStorage) and choose `profile` in Group 1."""
    tab = page.context.browser.new_context().new_page()
    tab.on("console", lambda m: m.type == "error" and evidence["console"].append(m.text))
    tab.on("requestfailed", lambda r: evidence["failed"].append(r.url))
    tab.on("request", lambda r: evidence["origins"].add(re.match(r"^\w+://[^/]+", r.url)[0]))
    if guarded:
        tab.add_init_script("AbortController.prototype.abort = function () {};")
    open_page(tab, origin)
    with tab.expect_response(origin + "/groups/1/portfolio/history"):
        select_account(tab, profile)
    return tab


def proposal_row(url, pid):
    return next(r for r in proposal_rows(url) if r[0] == pid)


def expect_stale_label(page, sid, key, sent_version, current_version, *, draft=True):
    expect(page.locator("#scenario-stale")).to_be_visible()
    expect(page.locator("#scenario-stale-heading")).to_have_text(STALE_LABEL)
    text = page.locator("#scenario-stale-text")
    expect(text).to_contain_text(
        f"Scenario {sid} is the analysis reviewed for the commit attempt sent with key {key} "
        f"and expectedVersion {sent_version}. The service refused it because the portfolio had "
        f"moved to version {current_version}.")
    expect(text).to_contain_text("kept exactly as reviewed; they are not updated to the live "
                                 "portfolio.")
    expect(text).to_contain_text("select Analyze again, review the new scenario, then select "
                                 "Apply trade" if draft else "stays readable as history")


@pytest.mark.browser
def test_two_tabs_stale_approval_conflict_and_deliberate_recovery(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    sent_a = watch_commits(page)
    open_page(page, demo_origin)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        select_account(page, "g1-approver1")
    tab_b = new_tab(page, demo_origin, evidence, "g1-approver2")
    sent_b = watch_commits(tab_b)

    # TT-01: tab A drafts and reviews BUY 1 B at version 0; tab B commits a
    # separate SELL 1 A. Neither tab's identity or selections move the other's.
    pid_a = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    response, _ = analyze(page)
    old_sid = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid_a)
    click_control(page, "#refresh-proposal")
    expect(page.locator("#proposal-review-status")).to_have_text("APPROVED")
    expect_target(page, pid_a, old_sid, 0)
    pid_b = create(tab_b, fresh_db, side="SELL", security="A",
                   quantity="1").json()["proposalId"]
    response, _ = analyze(tab_b)
    sid_b = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid_b)
    receipt_b = commit_ok(tab_b, demo_origin).json()
    validate_response("post", COMMIT_PATH, 201, receipt_b)
    assert receipt_b["portfolioVersion"] == 1 and receipt_b["cashCad"] == "200.00"
    assert receipt_b["holdings"] == []
    live = portfolio_rows(fresh_db, 1)
    assert (live["cash_cents"], live["holdings"], live["version"]) == (20000, [], 1)
    assert json.loads(sent_b[0][0]) == {"scenarioId": sid_b, "expectedVersion": 0, "expectedRevision": 1}
    expect(page.locator("#profile")).to_have_value("g1-approver1")
    expect(tab_b.locator("#profile")).to_have_value("g1-approver2")
    assert remembered(page) == [str(pid_a)] and remembered(tab_b) == [str(pid_b)]
    expect(page.locator("#proposal-id")).to_have_text(str(pid_a))
    expect(page.locator("#scenario-select")).to_have_value(str(old_sid))
    expect_target(page, pid_a, old_sid, 0)
    assert sent_a == []
    old_saved = saved(fresh_db, old_sid)
    terms_a = proposal_row(fresh_db, pid_a)
    assert terms_a[2:] == ("BUY", "B", 1, "DRAFT", 0)

    # TT-02: tab A's freshness line describes only what it last loaded (still
    # version 0). Refresh portfolio shows version 1 but rewrites neither the
    # reviewed scenario nor the expectedVersion the commit will send.
    expect(page.locator("#scenario-live-version")).to_have_text("0")
    expect(page.locator("#scenario-freshness")).to_contain_text(
        "This compares what this page last loaded; the service may have changed since")
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        click_control(page, "#detail-refresh-portfolio")
    assert shown_portfolio(page) == ("CAD 200.00", 1, [], True)
    expect(page.locator("#scenario-live-version")).to_have_text("1")
    expect(page.locator("#scenario-freshness")).to_have_class(re.compile(r"\bdiffers\b"))
    expect(page.locator("#scenario-freshness")).to_contain_text(
        "this analysis describes version 0")
    expect_review(page, old_saved)
    expect_target(page, pid_a, old_sid, 0)
    expect(page.locator("#commit")).to_be_enabled()
    before = commit_state(fresh_db)

    # TT-03 (expected error demo): tab A sends what it really reviewed and
    # receives the service's 409; nothing trades.
    refused = commit_refused(page)
    assert refused.status == 409
    stale = refused.json()
    validate_response("post", COMMIT_PATH, 409, stale)
    assert stale["code"] == "STALE_PORTFOLIO" and stale["currentVersion"] == 1
    stale_body, stale_key, authorized = sent_a[0]
    assert authorized and json.loads(stale_body) == {"scenarioId": old_sid, "expectedVersion": 0, "expectedRevision": 1}
    expect_attempt(page, pid_a, old_sid, 0, stale_key)
    expect(page.locator("#commit-error-heading")).to_have_text(
        "409 STALE_PORTFOLIO: the portfolio changed after this review")
    expect(page.locator("#commit-error-text")).to_contain_text(
        "the reviewed analysis stays shown above, labelled as refused")
    portfolios, _, ledger, stored = commit_state(fresh_db)
    assert (portfolios, ledger) == (before[0], before[2])
    assert stored == before[3] + [(1, stale_key, "POST", f"/groups/1/proposals/{pid_a}/commit",
                                   409, stale)]

    # TT-04: the old comparison and provenance stay, labelled with why approval
    # failed; Commit proposal is not offered for the refused scenario.
    expect_review(page, old_saved)
    expect_stale_label(page, old_sid, stale_key, 0, 1)
    page.click("#scenario-provenance summary")
    expect(page.locator("#provenance-list")).to_contain_text(f"{old_sid} (read from "
                                                             f"/groups/1/scenarios/{old_sid})")
    page.click("#scenario-provenance summary")
    assert any(v == str(old_sid) and t.endswith("· approval refused (stale)")
               for v, t in options(page))
    expect(page.locator("#commit")).to_be_disabled()
    expect(page.locator("#commit-note")).to_have_text(
        f"The service refused scenario {old_sid} at expectedVersion 0 as stale (409 "
        "STALE_PORTFOLIO; the portfolio was at version 1), so it is not offered again. To "
        "approve against the current portfolio, select Analyze again, review the new scenario, "
        "then select Apply trade: a new attempt with a new key.")
    expect(page.locator("#analyze")).to_be_enabled()
    expect(page.locator("#analyze")).to_have_text("Analyze again")
    expect(page.locator("#replay-commit")).to_be_enabled()
    page.screenshot(path=tmp_path / "stale-labelled.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    for selector in ("#scenario-stale", "#analyze", "#replay-commit", "#commit-error"):
        box = page.locator(selector).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 390, selector
    page.screenshot(path=tmp_path / "stale-narrow.png", full_page=True)
    page.set_viewport_size({"width": 1280, "height": 900})

    # TT-05: Retry/replay of the stale attempt returns its stored failure unchanged.
    after = commit_state(fresh_db)
    replayed = commit_refused(page, "#replay-commit")
    assert replayed.status == 409 and replayed.json() == stale
    assert sent_a[1] == sent_a[0]
    assert commit_state(fresh_db) == after and outcomes(fresh_db) == stored
    expect_stale_label(page, old_sid, stale_key, 0, 1)

    # TT-06: keyboard: focus Analyze again and press
    # Enter. The original proposal is analyzed again; its own 202 is selected;
    # no commit is sent. Replaying the old attempt while the new scenario is
    # shown still sends only the old frozen request and gets its stored 409.
    page.focus("#analyze")
    assert page.evaluate("() => document.activeElement.id") == "analyze"
    with page.expect_response(is_read):
        with page.expect_response(is_scenario_read) as read:
            with page.expect_response(is_analyze) as accepted:
                page.keyboard.press("Enter")
    assert accepted.value.status == 202
    validate_response("post", "/groups/{g}/proposals/{p}/scenarios", 202, accepted.value.json())
    new_sid = accepted.value.json()["scenarioId"]
    assert read.value.url == demo_origin + accepted.value.headers["location"]
    new_saved = saved(fresh_db, new_sid)
    assert new_saved["proposalId"] == pid_a and new_saved["portfolioVersion"] == 1
    expect_review(page, new_saved)
    expect(page.locator("#scenario-stale")).to_be_hidden()
    expect_target(page, pid_a, new_sid, 1)
    assert proposal_row(fresh_db, pid_a) == terms_a  # terms and draftVersion unchanged
    assert shown_proposal(page) == (str(pid_a), "BUY", "B", "1", "DRAFT", "0")
    assert len(sent_a) == 2  # analyzing commits nothing
    expect_attempt(page, pid_a, old_sid, 0, stale_key)
    replayed = commit_refused(page, "#replay-commit")
    assert replayed.status == 409 and replayed.json() == stale
    assert sent_a[2] == sent_a[0]
    expect_review(page, new_saved)
    expect_target(page, pid_a, new_sid, 1)
    expect(page.locator("#commit")).to_be_enabled()
    assert outcomes(fresh_db) == stored and ledger_rows(fresh_db) == ledger

    # TT-07: only a separate, deliberate Commit sends the new review with a
    # new key; it trades exactly once.
    response = commit_ok(page, demo_origin)
    new_body, new_key, _ = sent_a[3]
    assert new_key not in (stale_key, sent_b[0][1])
    assert json.loads(new_body) == {"scenarioId": new_sid, "expectedVersion": 1, "expectedRevision": 1}
    receipt = response.json()
    validate_response("post", COMMIT_PATH, 201, receipt)
    assert (receipt["cashCad"], receipt["portfolioVersion"]) == ("100.00", 2)
    assert receipt["holdings"] == [{"securityId": "B", "quantity": 1}]
    expect_receipt(page, receipt)
    live = portfolio_rows(fresh_db, 1)
    assert (live["cash_cents"], live["holdings"], live["version"]) == (10000, [("B", 1)], 2)
    assert ledger_rows(fresh_db) == [
        (receipt_b["transactionId"], 1, pid_b, "SELL", "A", 1, 1),
        (receipt["transactionId"], 1, pid_a, "BUY", "B", 1, 2),
    ]
    assert outcomes(fresh_db) == stored + [
        (1, new_key, "POST", f"/groups/1/proposals/{pid_a}/commit", 201, receipt)]
    assert proposal_state(fresh_db, pid_a) == "COMMITTED"
    page.screenshot(path=tmp_path / "stale-recovered.png", full_page=True)

    # TT-08: the old stale request, resent with its key over real HTTP after the
    # new commit, still returns its stored failure and cannot use the new scenario.
    final = commit_state(fresh_db)
    status, body = request_json(demo_origin, f"/groups/1/proposals/{pid_a}/commit",
                                "g1-approver1", stale_body.encode(), key=stale_key)
    assert (status, body) == (409, stale)
    assert commit_state(fresh_db) == final

    # TT-09: the old scenario's history stays readable and unchanged, still labelled.
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(old_sid))
    expect_review(page, old_saved)
    assert saved(fresh_db, old_sid) == old_saved
    expect_stale_label(page, old_sid, stale_key, 0, 1, draft=False)
    expect(page.locator("#commit")).to_be_disabled()
    assert [r[0] for r in scenario_rows(fresh_db)] == sorted([old_sid, sid_b, new_sid])

    # Tab B kept its own context and receipt; its refresh shows the final state.
    expect(tab_b.locator("#profile")).to_have_value("g1-approver2")
    expect_receipt(tab_b, receipt_b)
    with tab_b.expect_response(demo_origin + "/groups/1/portfolio/history"):
        click_control(tab_b, "#detail-refresh-portfolio")
    assert shown_portfolio(tab_b) == ("CAD 100.00", 2, [("B", 1)], False)
    assert_no_token_leak(tab_b, tokens)
    tab_b.close()
    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_late_responses_and_access_refusals_across_context_changes(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    tab = new_tab(page, demo_origin, evidence, "g1-approver1", guarded=True)
    sent = watch_commits(tab)
    pid_1 = create(tab, fresh_db, side="BUY", security="C", quantity="1").json()["proposalId"]
    response, _ = analyze(tab)
    sid_1 = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid_1)
    pid_2 = create(tab, fresh_db, side="BUY", security="C", quantity="2").json()["proposalId"]
    first, _ = analyze(tab)
    second, _ = analyze(tab)
    sid_2a, sid_2b = first.json()["scenarioId"], second.json()["scenarioId"]

    # TT-10: a commit of proposal 1 held while the tab selects proposal 2 is
    # delivered late and shown nowhere; the selected proposal is undisturbed.
    # A replay of the frozen attempt then returns the stored receipt.
    with tab.expect_response(is_scenario_read):
        with tab.expect_response(is_read):
            select_control(tab, "#remembered", str(pid_1))
    expect_target(tab, pid_1, sid_1, 0)
    held = []
    tab.route(f"**/groups/1/proposals/{pid_1}/commit", lambda route: held.append(route))
    tab.once("dialog", lambda dialog: dialog.accept())
    click_control(tab, "#commit")
    expect(tab.locator("#commit")).to_have_text("Applying…")
    late_key = sent[0][1]
    with tab.expect_response(is_scenario_read):
        with tab.expect_response(is_read):
            select_control(tab, "#remembered", str(pid_2))
    expect_review(tab, saved(fresh_db, sid_2b))
    with tab.expect_response(is_commit) as info:
        held[0].continue_()
    late = info.value
    assert late.status == 201
    late.finished()
    tab.unroute(f"**/groups/1/proposals/{pid_1}/commit")
    wait(tab, 150)
    expect_no_outcome(tab)
    expect(tab.locator("#commit-status")).to_have_text("")
    expect(tab.locator("#detail-request")).to_have_text(f"GET /groups/1/scenarios/{sid_2b}")
    expect_review(tab, saved(fresh_db, sid_2b))
    expect_target(tab, pid_2, sid_2b, 0)
    assert ledger_rows(fresh_db)[-1][2] == pid_1  # it really committed
    committed = commit_state(fresh_db)
    expect_attempt(tab, pid_1, sid_1, 0, late_key)
    # Replay resends the frozen attempt whatever is selected; proposal 2 stays shown.
    with tab.expect_response(demo_origin + "/groups/1/portfolio/history"):
        with tab.expect_response(is_commit) as info:
            click_control(tab, "#replay-commit")
    assert info.value.status == 201 and info.value.json() == late.json()
    assert sent[1] == sent[0]
    expect_receipt(tab, late.json())
    assert commit_state(fresh_db) == committed

    # TT-11: obsolete portfolio, proposal and scenario reads held across a group
    # and identity change are delivered and ignored (abort cannot cancel here).
    held = []
    patterns = ("**/groups/1/portfolio/history", f"**/groups/1/proposals/{pid_2}",
                f"**/groups/1/scenarios/{sid_2a}")
    for pattern in patterns:
        tab.route(pattern, lambda route: held.append(route))
    click_control(tab, "#detail-refresh-portfolio")
    select_control(tab, "#scenario-select", str(sid_2a))
    click_control(tab, "#refresh-proposal")
    expect(tab.locator("#proposal-status")).to_contain_text(f"Refreshing proposal {pid_2}")
    assert len(held) == 3
    with tab.expect_response(demo_origin + "/groups/2/portfolio/history") as info:
        select_control(tab, "#group", "2")
    assert info.value.status == 404  # g1-approver1 in Group 2: the real cross-group 404
    with tab.expect_response(demo_origin + "/groups/2/portfolio/history") as info:
        select_account(tab, "g2-member")
    assert info.value.status == 200
    for route in held:
        with tab.expect_response(lambda r, url=route.request.url: r.url == url) as info:
            route.continue_()
        assert info.value.status == 200
        info.value.finished()
    for pattern in patterns:
        tab.unroute(pattern)
    wait(tab, 150)
    expect(tab.locator("#portfolio-heading")).to_have_text("Group 2 portfolio")
    assert shown_portfolio(tab) == ("CAD 100.00", 0, [], True)
    expect(tab.locator("#detail-request")).to_have_text("GET /groups/2/portfolio/history")
    for hidden in ("#proposal-view", "#proposal-error", "#scenario-error", "#portfolio-error"):
        expect(tab.locator(hidden)).to_be_hidden()
    expect_cleared(tab)
    expect_no_outcome(tab)
    assert remembered(tab) == []  # Group 1's IDs are not offered in Group 2

    # TT-12 (expected error demos): refusals through the normal controls after
    # context changes; a remembered ID or an earlier approver identity grants nothing.
    with tab.expect_response(demo_origin + "/groups/1/portfolio/history"):
        with tab.expect_response(is_read):
            select_control(tab, "#group", "1")
    with tab.expect_response(is_read) as info:
        select_account(tab, "g1-member")
    assert info.value.status == 200
    pid_3 = create(tab, fresh_db, side="BUY", security="C", quantity="3").json()["proposalId"]
    response, _ = analyze(tab)
    sid_3 = response.json()["scenarioId"]
    approve_proposal(demo_origin, pid_3)
    select_account(tab, "g1-approver2")
    expect(tab.locator("#scenario-state")).to_have_text("READY")
    unchanged = commit_state(fresh_db)
    refused = commit_refused(tab)
    assert refused.status == 403 and refused.json()["code"] == "FORBIDDEN"
    validate_response("post", COMMIT_PATH, 403, refused.json())
    member_body = sent[2][0]
    assert json.loads(member_body) == {"scenarioId": sid_3, "expectedVersion": 1, "expectedRevision": 1}
    expect(tab.locator("#commit-error-heading")).to_have_text("403 FORBIDDEN: author required")
    with tab.expect_response(is_read) as info:
        select_account(tab, "g1-outsider")
    assert info.value.status == 404
    expect(tab.locator("#proposal-error-heading")).to_have_text(
        "404 NOT_FOUND: not visible to g1-outsider")
    for hidden in ("#proposal-view", "#scenario-view", "#portfolio-view", "#commit-error"):
        expect(tab.locator(hidden)).to_be_hidden()
    assert str(pid_3) in remembered(tab)
    with tab.expect_response(is_read) as info:
        click_control(tab, "#refresh-proposal")
    assert info.value.status == 404
    expect(tab.locator("#commit")).to_be_disabled()
    refused = commit_refused(tab, "#replay-commit")
    assert refused.status == 404 and sent[3][0] == member_body
    validate_response("post", COMMIT_PATH, 404, refused.json())
    select_account(tab, "")
    expect(tab.locator("#sign-in-form")).to_be_visible()
    status, body = request_json(demo_origin, f"/groups/1/proposals/{pid_3}/commit",
                               body=member_body.encode(), key=sent[2][1])
    assert status == 401
    for hidden in ("#proposal-view", "#scenario-view", "#portfolio-view", "#receipt"):
        expect(tab.locator(hidden)).to_be_hidden()
    assert commit_state(fresh_db) == unchanged
    tab.screenshot(path=tmp_path / "stale-refusals.png", full_page=True)
    assert_no_token_leak(tab, tokens)
    tab.close()
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin)


EXECUTED_ROWS = {
    **{row: test_two_tabs_stale_approval_conflict_and_deliberate_recovery
       for row in ("TT-01", "TT-02", "TT-03", "TT-04", "TT-05", "TT-06", "TT-07", "TT-08",
                   "TT-09")},
    **{row: test_late_responses_and_access_refusals_across_context_changes
       for row in ("TT-10", "TT-11", "TT-12")},
}
