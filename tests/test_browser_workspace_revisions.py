"""Revision-aware workspace behavior through Chromium and real HTTP/PostgreSQL."""

import time

import psycopg
import pytest
from demo_browser import (
    choose_verdict, click_control, fill_control, open_workspace, select_account, select_control,
)
from playwright.sync_api import expect

from contract import validate_response
from live_server import request_json
from test_browser_analysis import analyze
from test_browser_commit import expect_receipt
from test_browser_proposals import create
from test_browser_workspace import demo_origin  # noqa: F401
from test_revisions import CHANGED, edit, review


def save_terms(page, origin, proposal, revision, terms=CHANGED, status=200):
    page.click("#edit-proposal")
    page.select_option("#edit-side", terms["side"])
    page.select_option("#edit-security", terms["securityId"])
    page.fill("#edit-quantity", str(terms["quantity"]))
    with page.expect_response(lambda r: r.url == origin + f"/groups/1/proposals/{proposal}/revisions"
                              and r.request.method == "POST") as info:
        page.click("#save-revision")
    assert info.value.status == status
    validate_response("post", "/groups/{g}/proposals/{p}/revisions", status, info.value.json())
    assert info.value.request.method == "POST"
    assert info.value.request.post_data_json == {"expectedRevision": revision, **terms}
    return info.value


def verdict(page, origin, proposal, revision, value="APPROVE", reason=""):
    choose_verdict(page, value)
    fill_control(page, "#review-reason", reason)
    with page.expect_response(origin + f"/groups/1/proposals/{proposal}/reviews") as info:
        click_control(page, "#submit-review")
    assert info.value.status == 200
    validate_response("post", "/groups/{g}/proposals/{p}/reviews", 200, info.value.json())
    assert info.value.request.post_data_json["expectedRevision"] == revision
    expect(page.locator("#proposal-review-status")).to_have_text(
        "APPROVED" if value == "APPROVE" else "CHANGES_REQUESTED")
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")


@pytest.mark.browser
def test_same_url_history_requests_freshness_confirmation_and_receipt(page, demo_origin, fresh_db):
    # RX-01: edit at the same URL; RX-02: retained terms and evidence.
    open_workspace(page, demo_origin)
    p = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    url = demo_origin + f"/workspace/groups/1/proposals/{p}"
    expect(page.locator("#proposal-revision")).to_have_text("1")
    old, _ = analyze(page)
    old_id = old.json()["scenarioId"]
    assert old.request.post_data_json == {"expectedRevision": 1}
    reviewer_context = page.context.browser.new_context()
    reviewer = reviewer_context.new_page()
    try:
        open_workspace(reviewer, demo_origin, "g1-approver1")
        reviewer.click("#filter-awaiting")
        reviewer.locator("#awaiting-proposals").get_by_role("link").click()
        expect(reviewer.locator("#edit-form")).to_be_hidden()
        verdict(reviewer, demo_origin, p, 1)
        click_control(page, "#refresh-proposal")
        expect(page.locator("#proposal-review-status")).to_have_text("APPROVED")
        save_terms(page, demo_origin, p, 1)
        with psycopg.connect(fresh_db) as conn:
            assert conn.execute("SELECT revision, side, security_id, quantity FROM proposal_revisions "
                                "WHERE proposal_id=%s ORDER BY revision", (p,)).fetchall() == [
                (1, "BUY", "B", 1), (2, "SELL", "A", 1)]
        expect(page).to_have_url(url)
        expect(page.locator("#proposal-revision")).to_have_text("2")
        expect(page.locator("#apply-blocker")).to_contain_text("Analysis required")
        expect(page.locator("#commit")).to_be_disabled()
        page.reload()
        expect(page.locator("#proposal-revision")).to_have_text("2")
        expect(page.locator("#proposal-side")).to_have_text("SELL")
        page.set_viewport_size({"width": 390, "height": 844})
        page.click("#edit-proposal")
        page.focus("#edit-side")
        page.keyboard.press("Tab")
        expect(page.locator("#edit-security")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator("#edit-quantity")).to_be_focused()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#revision-history summary").first.click()
        expect(page.locator("#revision-history")).to_contain_text("Revision 1: BUY 1 B")
        expect(page.locator("#revision-history")).to_contain_text("g1-approver1: APPROVE")
        page.locator("#revision-history").get_by_role("button", name=f"View scenario {old_id}").click()
        expect(page.locator("#scenario-revision")).to_contain_text("Historical revision 1")
        expect(page.locator("#scenario-state")).to_have_text("READY")
        expect(page.locator("#commit")).to_be_disabled()
        current, _ = analyze(page)
        assert current.request.post_data_json == {"expectedRevision": 2}
        expect(page.locator("#apply-blocker")).to_contain_text("approval")
        expect(page.locator("#commit")).to_be_disabled()
        # RX-04: independent current-revision review and same-reviewer clearance.
        click_control(reviewer, "#refresh-lists")
        expect(reviewer.locator("#awaiting-proposals")).to_contain_text(f"#{p} ")
        click_control(reviewer, "#refresh-proposal")
        expect(reviewer.locator("#proposal-revision")).to_have_text("2")
        choose_verdict(reviewer, "REQUEST_CHANGES")
        fill_control(reviewer, "#review-reason", "")
        click_control(reviewer, "#submit-review")
        expect(reviewer.locator("#review-reason")).to_have_attribute("required", "")
        verdict(reviewer, demo_origin, p, 2, "REQUEST_CHANGES", "Check the sale")
        expect(reviewer.locator("#awaiting-proposals")).to_contain_text(f"#{p} ")
        click_control(page, "#refresh-proposal")
        expect(page.locator("#apply-blocker")).to_contain_text("Outstanding change request")
        expect(page.locator("#commit")).to_be_disabled()
        verdict(reviewer, demo_origin, p, 2)
        expect(reviewer.locator("#awaiting-proposals")).not_to_contain_text(f"#{p} ")
        click_control(page, "#refresh-proposal")
        expect(page.locator("#proposal-review-status")).to_have_text("APPROVED")
        # A concurrent portfolio write invalidates analysis, not revision approval.
        with psycopg.connect(fresh_db) as conn:
            conn.execute("UPDATE portfolios SET version=1 WHERE group_id=1")
        click_control(page, "#detail-refresh-portfolio")
        expect(page.locator("#apply-blocker")).to_contain_text("stale Portfolio")
        refreshed, _ = analyze(page)
        applied_scenario_id = refreshed.json()["scenarioId"]
        expect(page.locator("#proposal-review-status")).to_have_text("APPROVED")
        expect(page.locator("#apply-blocker")).to_contain_text("Ready to Apply")
        # RX-06: cancel sends nothing; confirm sends one revision-bound Apply.
        sent = []
        page.on("request", lambda r: r.url.endswith("/commit") and sent.append(r))
        page.once("dialog", lambda dialog: dialog.dismiss())
        click_control(page, "#commit")
        assert sent == []
        page.once("dialog", lambda dialog: dialog.accept())
        with page.expect_response(demo_origin + f"/groups/1/proposals/{p}/commit") as info:
            click_control(page, "#commit")
        assert info.value.status == 201
        validate_response("post", "/groups/{g}/proposals/{p}/commit", 201, info.value.json())
        assert info.value.request.post_data_json == {"scenarioId": applied_scenario_id,
                                                    "expectedVersion": 1, "expectedRevision": 2}
        assert len(sent) == 1
        expect_receipt(page, info.value.json())
        expect(page.locator("#proposal-state")).to_have_text("COMMITTED")
        expect(page.locator("#edit-form")).to_be_hidden()
        expect(page.locator("#scenario-provenance")).to_be_visible()
        receipt = info.value.json()
        with page.expect_response(demo_origin + f"/groups/1/proposals/{p}/receipt") as saved_receipt:
            page.reload()
        assert saved_receipt.value.status == 200
        validate_response("get", "/groups/{g}/proposals/{p}/receipt", 200, saved_receipt.value.json())
        assert saved_receipt.value.json() == {"receipt": receipt,
                                             "scenarioId": applied_scenario_id}
        expect_receipt(page, receipt)
        expect(page.locator("#scenario-select")).to_have_value(str(applied_scenario_id))
        reviewer.reload()
        expect_receipt(reviewer, receipt)
        assert len(sent) == 1
        page.get_by_role("link", name="Portfolio", exact=True).click()
        expect(page.locator("#portfolio-version")).to_have_text("2")
        expect(page.locator("#portfolio-cash")).to_have_text("CAD 200.00")
        with psycopg.connect(fresh_db) as conn:
            assert conn.execute("SELECT side, security_id, quantity FROM ledger_transactions").fetchall() == [("SELL", "A", 1)]
    finally:
        reviewer_context.close()


@pytest.mark.browser
def test_stale_edit_analysis_and_review_recover_without_resending(page, demo_origin, fresh_db):
    open_workspace(page, demo_origin)
    p = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    expect(page.locator("#proposal-revision")).to_have_text("1")
    edit(demo_origin, p)
    save_terms(page, demo_origin, p, 1, status=409)
    expect(page.locator("#proposal-revision")).to_have_text("2")
    expect(page.locator("#revision-notice")).to_contain_text("not resent")
    assert len(request_json(demo_origin, f"/groups/1/proposals/{p}/revisions", "g1-member")[1]["revisions"]) == 2
    edit(demo_origin, p, revision=2, terms={"side": "BUY", "securityId": "B", "quantity": 1})
    with page.expect_response(demo_origin + f"/groups/1/proposals/{p}/scenarios") as info:
        page.click("#analyze")
    assert info.value.status == 409 and info.value.json()["code"] == "STALE_REVISION"
    expect(page.locator("#proposal-revision")).to_have_text("3")
    expect(page.locator("#revision-notice")).to_contain_text("not resent")
    with psycopg.connect(fresh_db) as conn:
        assert conn.execute("SELECT count(*) FROM scenarios").fetchone() == (0,)


@pytest.mark.browser
def test_stale_review_and_apply_refresh_current_terms_without_retry(page, demo_origin, fresh_db):
    # RX-05: stale intent is refused once and recovered by reads.
    open_workspace(page, demo_origin)
    p = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    analyze(page)
    review(demo_origin, p)
    click_control(page, "#refresh-proposal")
    expect(page.locator("#proposal-review-status")).to_have_text("APPROVED")
    other_context = page.context.browser.new_context()
    other = other_context.new_page()
    try:
        open_workspace(other, demo_origin, "g1-approver2")
        other.click("#filter-awaiting")
        other.locator("#awaiting-proposals").get_by_role("link").click()
        expect(other.locator("#proposal-revision")).to_have_text("1")
        edit(demo_origin, p)
        with other.expect_response(demo_origin + f"/groups/1/proposals/{p}/reviews") as info:
            click_control(other, "#submit-review")
        assert info.value.status == 409 and info.value.json()["code"] == "STALE_REVISION"
        validate_response("post", "/groups/{g}/proposals/{p}/reviews", 409, info.value.json())
        expect(other.locator("#proposal-revision")).to_have_text("2")
        expect(other.locator("#revision-notice")).to_contain_text("not resent")
        page.once("dialog", lambda dialog: dialog.accept())
        with page.expect_response(demo_origin + f"/groups/1/proposals/{p}/commit") as info:
            click_control(page, "#commit")
        assert info.value.status == 409 and info.value.json()["code"] == "STALE_REVISION"
        validate_response("post", "/groups/{g}/proposals/{p}/commit", 409, info.value.json())
        expect(page.locator("#proposal-revision")).to_have_text("2")
        expect(page.locator("#revision-notice")).to_contain_text("not resent")
        expect(page.locator("#apply-blocker")).to_contain_text("Analysis required")
        with psycopg.connect(fresh_db) as conn:
            assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (0,)
            assert conn.execute("SELECT count(*) FROM proposal_review_history").fetchone() == (1,)
    finally:
        other_context.close()


@pytest.mark.browser
def test_async_progress_failure_and_old_evidence_do_not_gate_new_revision(page, fresh_db):
    # RX-03: real async states remain revision-specific, including late results.
    from live_server import live_server
    from test_analysis_worker import CONTROL, worker
    from test_compensation import arm
    from test_portfolio import seed
    from test_price_provider import live_provider

    seed(fresh_db)
    with live_server(fresh_db, config={"DEMO_MODE": True}, analysis=False) as origin:
        with live_provider(CONTROL) as provider:
            runner = worker(fresh_db, provider)
            open_workspace(page, origin)
            p = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
            expect(page.locator("#proposal-revision")).to_have_text("1")
            with page.expect_response(origin + f"/groups/1/proposals/{p}/scenarios") as pending:
                page.click("#analyze")
            assert pending.value.status == 202
            validate_response("post", "/groups/{g}/proposals/{p}/scenarios", 202, pending.value.json())
            assert pending.value.request.post_data_json == {"expectedRevision": 1}
            old_id = pending.value.json()["scenarioId"]
            expect(page.locator("#scenario-error-heading")).to_contain_text("QUEUED")
            save_terms(page, origin, p, 1)
            expect(page.locator("#proposal-revision")).to_have_text("2")
            assert runner.run_once()
            click_control(page, "#refresh-scenario")
            with page.expect_response(origin + f"/groups/1/scenarios/{old_id}") as old_result:
                select_control(page, "#scenario-select", str(old_id))
            assert old_result.value.status == 200
            old_body = old_result.value.json()
            validate_response("get", "/groups/{g}/scenarios/{s}", 200, old_body)
            expect(page.locator("#scenario-state")).to_have_text("READY")
            expect(page.locator("#scenario-revision")).to_contain_text("Historical revision 1")
            expect(page.locator("#commit")).to_be_disabled()
            expect(page.locator("#apply-blocker")).to_contain_text("Analysis required")
            arm(provider, "malformed")
            with page.expect_response(origin + f"/groups/1/proposals/{p}/scenarios") as pending:
                page.click("#analyze")
            assert pending.value.status == 202
            validate_response("post", "/groups/{g}/proposals/{p}/scenarios", 202, pending.value.json())
            assert pending.value.request.post_data_json == {"expectedRevision": 2}
            failed_id = pending.value.json()["scenarioId"]
            expect(page.locator("#scenario-error-heading")).to_contain_text("QUEUED")
            assert runner.run_once() and runner.run_once()
            expect(page.locator("#scenario-error-heading")).to_contain_text("FAILED")
            save_terms(page, origin, p, 2, terms={"side": "BUY", "securityId": "C", "quantity": 1})
            expect(page.locator("#proposal-revision")).to_have_text("3")
            # Legacy FAILED scenarios may have no optional recovery metadata.
            with psycopg.connect(fresh_db) as conn:
                conn.execute("UPDATE scenarios SET failure=NULL WHERE id=%s", (failed_id,))
            with page.expect_response(origin + f"/groups/1/scenarios/{failed_id}") as failed_result:
                select_control(page, "#scenario-select", str(failed_id))
            assert failed_result.value.status == 200
            validate_response("get", "/groups/{g}/scenarios/{s}", 200, failed_result.value.json())
            expect(page.locator("#scenario")).to_have_attribute("aria-busy", "false")
            expect(page.locator("#scenario-error")).to_be_visible()
            expect(page.locator("#scenario-error-heading")).to_contain_text("FAILED")
            expect(page.locator("#scenario-revision")).to_contain_text("Historical revision 2")
            expect(page.locator("#analyze")).to_be_visible()
            expect(page.locator("#analyze")).to_be_enabled()
            with psycopg.connect(fresh_db) as conn:
                assert conn.execute(
                    "SELECT id, proposal_revision, status FROM scenarios ORDER BY id"
                ).fetchall() == [(old_id, 1, "READY"), (failed_id, 2, "FAILED")]
                saved_result = conn.execute("SELECT results FROM scenarios WHERE id=%s", (old_id,)).fetchone()[0]
                assert {"scenarioId": old_id, **saved_result} == old_body
                assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (0,)


@pytest.mark.browser
@pytest.mark.parametrize("lose_response", [False, True])
def test_revision_save_loading_and_unknown_outcome_never_resends(page, demo_origin, fresh_db, lose_response):
    # RX-07: one real mutation while locked; unknown outcome recovers by a read.
    open_workspace(page, demo_origin)
    p = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    expect(page.locator("#proposal-revision")).to_have_text("1")
    page.click("#edit-proposal")
    page.select_option("#edit-side", "SELL")
    page.select_option("#edit-security", "A")
    held = []
    path = demo_origin + f"/groups/1/proposals/{p}/revisions"
    def hold(route):
        if route.request.method == "POST":
            held.append(route)
        else:
            route.continue_()
    page.route(path, hold)
    page.click("#save-revision")
    expect(page.locator("#save-revision")).to_be_disabled()
    expect(page.locator("#analyze")).to_be_disabled()
    expect(page.locator("#submit-review")).to_be_disabled()
    page.locator("#save-revision").evaluate("button => button.click()")
    deadline = time.monotonic() + 5
    while not held and time.monotonic() < deadline:
        page.wait_for_timeout(10)
    assert len(held) == 1
    response = held[0].fetch()
    assert response.status == 200
    if lose_response:
        held[0].abort()
        expect(page.locator("#revision-notice")).to_contain_text("outcome is unknown")
        click_control(page, "#refresh-proposal")
    else:
        held[0].fulfill(response=response)
    expect(page.locator("#proposal-revision")).to_have_text("2")
    expect(page.locator("#analyze")).to_be_enabled()
    assert len(held) == 1
    with psycopg.connect(fresh_db) as conn:
        assert conn.execute("SELECT count(*) FROM proposal_revisions WHERE proposal_id=%s", (p,)).fetchone() == (2,)
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (0,)


@pytest.mark.browser
def test_receipt_read_recovers_and_ignores_an_obsolete_identity(page, demo_origin, fresh_db):
    open_workspace(page, demo_origin)
    p = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    admitted, _ = analyze(page)
    s = admitted.json()["scenarioId"]
    review(demo_origin, p)
    status, receipt = request_json(demo_origin, f"/groups/1/proposals/{p}/commit", "g1-member",
                                  {"scenarioId": s, "expectedVersion": 0, "expectedRevision": 1},
                                  key="receipt-recovery")
    assert status == 201
    path = demo_origin + f"/groups/1/proposals/{p}/receipt"
    page.route(path, lambda route: route.abort())
    click_control(page, "#refresh-proposal")
    expect(page.locator("#commit-status")).to_contain_text("Saved receipt unavailable")
    expect(page.locator("#proposal-state")).to_have_text("COMMITTED")
    expect(page.locator("#scenario-state")).to_have_text("READY")
    expect(page.locator("#receipt")).to_be_hidden()
    page.unroute(path)
    with page.expect_response(path) as restored:
        click_control(page, "#refresh-proposal")
    assert restored.value.status == 200
    validate_response("get", "/groups/{g}/proposals/{p}/receipt", 200, restored.value.json())
    expect_receipt(page, receipt)

    held = []
    page.route(path, lambda route: held.append(route))
    page.reload()
    expect(page.locator("#proposal-state")).to_have_text("COMMITTED")
    deadline = time.monotonic() + 5
    while not held and time.monotonic() < deadline:
        page.wait_for_timeout(10)
    assert len(held) == 1
    response = held[0].fetch()
    assert response.status == 200
    select_account(page, "g1-outsider")
    expect(page.locator("#proposal-error-heading")).to_contain_text("404 NOT_FOUND")
    held[0].fulfill(response=response)
    page.unroute(path)
    page.evaluate("() => new Promise(resolve => setTimeout(resolve, 100))")
    expect(page.locator("#receipt")).to_be_hidden()
    expect(page.locator("#proposal-view")).to_be_hidden()
    expect(page.locator("#revision-history-list")).to_be_empty()
    with psycopg.connect(fresh_db) as conn:
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (1,)


EXECUTED_ROWS = {
    **{row: test_same_url_history_requests_freshness_confirmation_and_receipt
       for row in ("RX-01", "RX-02", "RX-04", "RX-06")},
    "RX-03": test_async_progress_failure_and_old_evidence_do_not_gate_new_revision,
    "RX-05": test_stale_review_and_apply_refresh_current_terms_without_retry,
    "RX-07": test_revision_save_loading_and_unknown_outcome_never_resends,
    "RX-08": test_receipt_read_recovers_and_ignores_an_obsolete_identity,
}
