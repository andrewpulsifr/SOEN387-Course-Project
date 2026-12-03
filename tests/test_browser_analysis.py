"""Real Chromium analyzes proposals and reviews saved scenarios (ticket #26).

Course: the proposal's 202 + status URL contract (p3 §6, ADR-0002): the page
follows the status URL of its own 202, never a concurrently created latest
scenario; Ch. 7 §7.1.3 and Assignment 2's `snapshot()` (one stable view,
versions told apart across requests): the review shows the saved analyzed
snapshot with its version beside the live and draft versions, and refreshing
live data never rewrites it (ADR-0006); Ch. 3 §§3.6-3.7 (explicit errors,
compatible evolution): 409 feasibility codes, legacy READY results without
history, and malformed or non-READY results each have their own state.

Chromium clicks the real Analyze button, scenario selector, refresh buttons
and disclosures of the `frontend/` client; every request reaches the
production app factory in a separate process with explicit demo mode and
prices-demo-v2, on a disposable seeded PostgreSQL database. Every visible
figure is compared with the captured response, the contract schema, the
stored scenario JSON read back with SQL and, for BUY 1 B, ticket #23's
independent literals.

Network control is used only to hold a response (in flight, concurrency and
late responses), to drop a response the service really produced (interrupted
Analyze), or to return states a healthy service cannot produce on demand
(malformed history, a non-READY scenario, an unreachable service). A legacy
READY result without history is made with SQL on a real saved row.

Rows SC-01 to SC-16 of `docs/control-inventory.md` are executed here.
Missing packages or browsers fail; nothing here is ever skipped.
"""

import copy
import json
import re

import psycopg
import pytest
from demo_browser import (
    click_control, fill_control, open_workspace, select_account, select_control,
)
from playwright.sync_api import expect

from contract import validate_response
from live_server import approve_proposal, request_json, wait_scenario
from test_browser_proposals import create, is_read, watch_posts
from test_browser_scenario import EXPECTED
from test_browser_workspace import (  # noqa: F401 (fixtures used by name)
    assert_clean_evidence, assert_no_token_leak, captures_off, demo_origin, demo_tokens,
    evidence, portfolio_rows,
)

SCENARIO_READ = re.compile(r"/groups/\d+/scenarios/\d+$")
ANALYZE = re.compile(r"/groups/\d+/proposals/\d+/scenarios$")
PLANNED = re.compile(r"status of (401|404|409|503) \((UNAUTHORIZED|NOT FOUND|CONFLICT|"
                     r"SERVICE UNAVAILABLE)\)|net::ERR_FAILED", re.IGNORECASE)
ACCEPTED_PATH = "/groups/{g}/proposals/{p}/scenarios"
SCENARIO_PATH = "/groups/{g}/scenarios/{s}"


def scenario_rows(url):
    """Independent SQL readback of every saved scenario."""
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT id, proposal_id, status, portfolio_version, results FROM scenarios "
            "ORDER BY id").fetchall()


def saved(url, scenario_id):
    row = next(r for r in scenario_rows(url) if r[0] == scenario_id)
    return {"scenarioId": row[0], **row[4]}


def proposal_state(url, proposal_id):
    with psycopg.connect(url) as conn:
        return conn.execute("SELECT state FROM proposals WHERE id = %s",
                            (proposal_id,)).fetchone()[0]


def set_membership(url, subject, group, role):
    with psycopg.connect(url) as conn:
        user = conn.execute("SELECT id FROM users WHERE subject = %s", (subject,)).fetchone()[0]
        if role is None:
            conn.execute("DELETE FROM memberships WHERE group_id = %s AND user_id = %s",
                         (group, user))
        else:
            conn.execute("INSERT INTO memberships (group_id, user_id, role) VALUES (%s, %s, %s)",
                         (group, user, role))


def is_scenario_read(response):
    return SCENARIO_READ.search(response.url) is not None and response.request.method == "GET"


def is_analyze(response):
    return ANALYZE.search(response.url) is not None and response.request.method == "POST"


def cells(page, tbody):
    rows = page.locator(f"#{tbody} tr")
    return [(rows.nth(i).locator("th").text_content(),
             [c.get_attribute("data-value") for c in rows.nth(i).locator("td").all()],
             [c.text_content() for c in rows.nth(i).locator("td").all()])
            for i in range(rows.count())]


def expect_review(page, body):
    """The visible review is exactly the saved scenario `body`."""
    expect(page.locator("#scenario-view")).to_be_visible()
    expect(page.locator("#scenario-title")).to_have_text(
        f"Scenario {body['scenarioId']} for proposal {body['proposalId']}")
    expect(page.locator("#scenario-state")).to_have_text(body["status"])
    expect(page.locator("#scenario-version")).to_have_text(str(body["portfolioVersion"]))
    expect(page.locator("#compare-date")).to_have_text(body["valuationDate"])
    expect(page.locator("#scenario-select")).to_have_value(str(body["scenarioId"]))
    cur, pro = body["current"], body["proposed"]
    rows = cells(page, "compare-body")
    money_units = "CAD at valuation date" if "metricUnits" in cur else "CAD"
    assert [r[0] for r in rows] == [
        f"Cash ({money_units})", f"Total value ({money_units})", "Mean daily return (daily decimal)",
        "Volatility (daily decimal, sample, full window)"]
    for (_, values, texts), key in zip(rows[:2], ("cashCad", "totalValueCad")):
        assert values == texts == [cur[key], pro[key]]  # CAD to the cent, unchanged
    for (_, values, texts), key in zip(rows[2:], ("meanDailyReturn", "volatility")):
        assert [float(v) for v in values] == [cur[key], pro[key]]  # exact saved values
        assert texts == [f"{cur[key]:.6f}", f"{pro[key]:.6f}"]  # display rounding only
    for tbody, view in (("current-holdings-body", cur), ("proposed-holdings-body", pro)):
        expected = [(h["securityId"], [str(h["quantity"]), h["valueCad"], h["weight"]])
                    for h in view["holdings"]]
        expected += [("Cash", [None, view["cashCad"], view["cashWeight"]]),
                     ("Total", [None, view["totalValueCad"], None])]
        shown = [(label, [values[0], values[1], None if values[2] is None
                          else float(values[2])]) for label, values, _ in cells(page, tbody)]
        assert shown == expected
        for label, values, texts in cells(page, tbody):
            if values[2] is not None:
                assert texts[2] == f"{float(values[2]) * 100:.2f} %"


def expect_cleared(page):
    expect(page.locator("#scenario-view")).to_be_hidden()
    assert page.locator("#compare-body tr").count() == 0
    assert page.locator("#current-holdings-body tr").count() == 0
    assert page.locator("#provenance-list div").count() == 0


def options(page):
    loc = page.locator("#scenario-select option")
    return [(loc.nth(i).get_attribute("value"), loc.nth(i).text_content())
            for i in range(loc.count())]


def analyze(page):
    """Click Analyze; return (202 response, scenario read) once the review is settled."""
    with page.expect_response(is_read):
        with page.expect_response(lambda r: is_scenario_read(r)
                                  and r.json().get("status") in {"READY", "FAILED"}) as read:
            with page.expect_response(is_analyze) as info:
                page.click("#analyze")
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")
    expect(page.locator("#proposal-view")).to_be_visible()
    expect(page.locator("#scenario")).to_have_attribute("aria-busy", "false")
    return info.value, read.value


def wait(page, ms):
    page.evaluate(f"() => new Promise(r => setTimeout(r, {ms}))")


def open_page(page, origin):
    with page.expect_response(origin + "/groups/1/portfolio/history"):
        open_workspace(page, origin)
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")


@pytest.mark.browser
def test_analyze_follows_its_own_202_and_reviews_the_saved_snapshot(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    scenario_gets = []
    page.on("request", lambda r: SCENARIO_READ.search(r.url) and scenario_gets.append(r.url))
    posts = watch_posts(page)
    open_page(page, demo_origin)
    expect(page.locator("#analyze")).to_be_disabled()
    expect(page.locator("#analyze-note")).to_have_text("Open or create a proposal to analyze it.")
    response = create(page, fresh_db)  # BUY 1 B
    proposal = response.json()
    pid = proposal["proposalId"]

    # SC-01 / SC-02: Analyze is offered for the DRAFT; while its POST is held the
    # button is disabled and further clicks send nothing. The service answers,
    # then another member's scenario is saved before the 202 reaches the page.
    expect(page.locator("#analyze")).to_be_enabled()
    expect(page.locator("#analyze")).to_have_text("Analyze proposal")
    expect(page.locator("#scenario-select")).to_be_disabled()
    assert options(page) == [("", "No analyses saved yet")]
    held = []
    page.route(f"**/groups/1/proposals/{pid}/scenarios", lambda route: held.append(route))
    page.click("#analyze")
    expect(page.locator("#analyze")).to_be_disabled()
    expect(page.locator("#analyze")).to_have_text("Analyzing…")
    expect(page.locator("#scenario")).to_have_attribute("aria-busy", "true")
    expect(page.locator("#scenario-status")).to_contain_text(
        f"Analyzing proposal {pid} (BUY 1 B) as g1-member")
    for locked in ("#scenario-select", "#refresh-scenario"):
        expect(page.locator(locked)).to_be_disabled()
    page.click("#analyze", force=True)
    page.evaluate("() => document.getElementById('analyze').click()")
    wait(page, 200)
    assert len(held) == 1 and len([p for p in posts if ANALYZE.search(p)]) == 1
    real = held[0].fetch()
    assert real.status == 202
    accepted = real.json()
    validate_response("post", ACCEPTED_PATH, 202, accepted)
    assert real.headers["location"] == accepted["statusUrl"]
    status, other = request_json(demo_origin, f"/groups/1/proposals/{pid}/scenarios",
                                 "g1-approver1", {})
    assert wait_scenario(demo_origin, other, "g1-approver1")[1]["status"] == "READY"
    assert status == 202 and other["scenarioId"] > accepted["scenarioId"]
    # A re-read of the same proposal meanwhile neither reads that newer latest
    # scenario nor supersedes the held Analyze.
    with page.expect_response(is_read) as info:
        click_control(page, "#refresh-proposal")
    assert info.value.json()["latestScenario"]["scenarioId"] == other["scenarioId"]
    expect(page.locator("#analyze")).to_have_text("Analyzing…")
    expect(page.locator("#scenario-select")).to_have_value("")
    assert scenario_gets == []
    with page.expect_response(is_read) as reread:
        with page.expect_response(is_scenario_read) as read:
            held[0].fulfill(response=real)
    page.unroute(f"**/groups/1/proposals/{pid}/scenarios")
    # The page followed its own Location, not the newer latestScenario.
    assert read.value.url == demo_origin + accepted["statusUrl"]
    assert reread.value.json()["latestScenario"]["scenarioId"] == other["scenarioId"]
    assert scenario_gets == [demo_origin + accepted["statusUrl"]]
    body = read.value.json()
    validate_response("get", SCENARIO_PATH, 200, body)
    assert body == saved(fresh_db, accepted["scenarioId"])  # SQL readback of the stored JSON
    expect_review(page, body)
    expect(page.locator("#scenario-status")).to_contain_text(
        f"Saved scenario {accepted['scenarioId']} read as g1-member")
    # Listed in the read's own order (newest first), the latest one marked.
    assert [s["scenarioId"] for s in reread.value.json()["scenarios"]] == [
        other["scenarioId"], accepted["scenarioId"]]
    assert options(page)[1:] == [
        (str(other["scenarioId"]),
         f"Scenario {other['scenarioId']} · READY · portfolio version 0 · revision 1 · latest"),
        (str(accepted["scenarioId"]),
         f"Scenario {accepted['scenarioId']} · READY · portfolio version 0 · revision 1")]
    expect(page.locator("#analyze")).to_have_text("Analyze again")
    expect(page.locator("#analyze")).to_be_enabled()
    for view, (_, mean, volatility, _) in EXPECTED.items():  # ticket #23's literals
        row = {r[0]: r[1] for r in cells(page, "compare-body")}
        index = 0 if view == "current" else 1
        assert float(row["Mean daily return (daily decimal)"][index]) == pytest.approx(
            mean, rel=0, abs=1e-12)
        assert float(row["Volatility (daily decimal, sample, full window)"][index]) == (
            pytest.approx(volatility, rel=0, abs=1e-12))
    assert portfolio_rows(fresh_db, 1) == {
        "cash_cents": 10000, "version": 0, "holdings": [("A", 1)], "ledger": 0}
    assert proposal_state(fresh_db, pid) == "DRAFT"

    # SC-03: versions and freshness; DRAFT is not approval. A commit elsewhere
    # moves the live version; refreshing live data keeps the saved snapshot.
    expect(page.locator("#scenario-proposal-state")).to_have_text("DRAFT")
    expect(page.locator("#scenario-draft-version")).to_have_text("0")
    expect(page.locator("#scenario-live-version")).to_have_text("0")
    expect(page.locator("#scenario-freshness")).to_contain_text(
        "The analyzed version 0 equals the live portfolio version last loaded at")
    expect(page.locator("#scenario-freshness")).to_contain_text("the service may have changed")
    expect(page.locator("#scenario-approval")).to_have_text(
        f"Scenario status READY is not approval: proposal {pid} stays DRAFT until its author "
        "applies it after approval.")
    status, sell = request_json(demo_origin, "/groups/1/proposals", "g1-member",
                                {"side": "SELL", "securityId": "A", "quantity": 1})
    status, sell_scenario = request_json(
        demo_origin, f"/groups/1/proposals/{sell['proposalId']}/scenarios", "g1-member", {})
    assert wait_scenario(demo_origin, sell_scenario, "g1-member")[1]["status"] == "READY"
    approve_proposal(demo_origin, sell["proposalId"])
    status, _ = request_json(
        demo_origin, f"/groups/1/proposals/{sell['proposalId']}/commit", "g1-member",
        {"scenarioId": sell_scenario["scenarioId"], "expectedVersion": 0}, key="sc-03")
    assert status == 201 and portfolio_rows(fresh_db, 1)["version"] == 1
    sent = len(scenario_gets)
    with page.expect_response(demo_origin + "/groups/1/portfolio/history"):
        click_control(page, "#detail-refresh-portfolio")
    expect(page.locator("#scenario-live-version")).to_have_text("1")
    expect(page.locator("#scenario-freshness")).to_have_class(re.compile("differs"))
    expect(page.locator("#scenario-freshness")).to_contain_text(
        "The live portfolio was at version 1 when last loaded at")
    expect(page.locator("#scenario-freshness")).to_contain_text(
        "this analysis describes version 0. Current shows that analyzed snapshot")
    expect_review(page, body)
    with page.expect_response(is_read):
        click_control(page, "#refresh-proposal")
    expect_review(page, body)
    expect(page.locator("#scenario-draft-version")).to_have_text("0")
    assert len(scenario_gets) == sent  # the saved snapshot is kept, not re-read
    # A transient proposal-refresh failure (dropped in the network) keeps it too.
    page.route(f"**/groups/1/proposals/{pid}", lambda route: route.abort())
    click_control(page, "#refresh-proposal")
    expect(page.locator("#proposal-error-heading")).to_have_text("No response")
    expect_review(page, body)
    page.unroute(f"**/groups/1/proposals/{pid}")
    with page.expect_response(is_scenario_read) as read:
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    assert read.value.url == demo_origin + accepted["statusUrl"]
    expect_review(page, body)
    page.screenshot(path=tmp_path / "analysis-review.png", full_page=True)

    # SC-04: an older analysis stays selectable; choosing reads it again.
    with page.expect_response(is_scenario_read) as read:
        select_control(page, "#scenario-select", str(other["scenarioId"]))
    assert read.value.url == demo_origin + other["statusUrl"]
    expect_review(page, saved(fresh_db, other["scenarioId"]))
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(accepted["scenarioId"]))
    expect_review(page, body)

    # SC-05: Analyze again analyzes the live version 1 (cash only, no A).
    response, read = analyze(page)
    again = response.json()
    validate_response("post", ACCEPTED_PATH, 202, again)
    assert read.url == demo_origin + again["statusUrl"] == demo_origin + response.headers[
        "location"]
    newest = saved(fresh_db, again["scenarioId"])
    assert newest["portfolioVersion"] == 1 and newest["current"]["holdings"] == []
    expect_review(page, newest)
    expect(page.locator("#scenario-freshness")).to_contain_text(
        "The analyzed version 1 equals the live portfolio version")
    expect(page.locator("#scenario-draft-version")).to_have_text("0")
    assert len(options(page)) == 4

    # SC-06: the provenance disclosure shows the saved metadata and method.
    expect(page.locator("#scenario-provenance")).not_to_have_attribute("open", "")
    page.click("#scenario-provenance summary")
    expect(page.locator("#scenario-provenance")).to_have_attribute("open", "")
    terms = page.locator("#provenance-list dt").all_inner_texts()
    values = page.locator("#provenance-list dd").all_inner_texts()
    history = newest["history"]
    metric_units = ("Total value: CAD at valuation date; Cash: CAD at valuation date; "
                    "Cash weight: fraction at valuation date; Mean daily return: daily decimal; "
                    "Volatility: daily decimal")
    assert dict(zip(terms, values)) == {
        "Scenario": f"{again['scenarioId']} (read from {again['statusUrl']})",
        "Proposal": str(pid),
        "Valuation date": newest["valuationDate"],
        "Historical window": f"{newest['dateRange']['start']} to {newest['dateRange']['end']}",
        "Observations": "60 daily returns",
        "Units": "daily decimal historical observations",
        "Price fixture": "prices-demo-v2",
        "Calculation": newest["calculationVersion"],
        "Current metric units": metric_units,
        "Proposed metric units": metric_units,
        "History method": "fixed-weight-daily-rebalanced-v1: fixed valuation-date weights, "
                          "daily rebalancing, fractional analytical positions, costs none; "
                          "rolling volatility over 20 daily returns (sample, n − 1); growth "
                          "index base 100.",
    }
    expect(page.locator("#history-state")).to_have_text(
        "Synthetic prices · historical illustration")
    page.click("#scenario-provenance summary")
    expect(page.locator("#scenario-provenance")).not_to_have_attribute("open", "")

    # Reading and analyzing never touched the portfolio beyond the API commit:
    # the live state is exactly what the last analysis snapshotted.
    live = portfolio_rows(fresh_db, 1)
    assert (live["version"], live["holdings"], live["ledger"]) == (1, [], 1)
    assert newest["current"]["cashCad"] == f"{live['cash_cents'] // 100}.{live['cash_cents'] % 100:02d}"
    assert proposal_state(fresh_db, pid) == "DRAFT"
    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin,
                          aborted={demo_origin + f"/groups/1/proposals/{pid}"})


@pytest.mark.browser
def test_infeasible_committed_legacy_and_invalid_results(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    open_page(page, demo_origin)
    before = portfolio_rows(fresh_db, 1)

    # SC-07 (expected error demos): true infeasible BUY and SELL conflicts.
    for side, security, quantity, code, lacking in (
        ("BUY", "B", "1000", "INSUFFICIENT_CASH", "enough cash"),
        ("SELL", "A", "2", "INSUFFICIENT_SHARES", "enough shares"),
    ):
        pid = create(page, fresh_db, side=side, security=security,
                     quantity=quantity).json()["proposalId"]
        with page.expect_response(is_analyze) as info:
            page.click("#analyze")
        assert info.value.status == 409
        validate_response("post", ACCEPTED_PATH, 409, info.value.json())
        assert info.value.json()["code"] == code
        expect(page.locator("#scenario-error-heading")).to_have_text(
            f"409 {code}: this draft cannot be analyzed")
        expect(page.locator("#scenario-error-text")).to_contain_text(
            f"does not hold {lacking} for {side} {quantity} {security}")
        expect(page.locator("#scenario-error-text")).to_contain_text("no scenario was saved")
        expect_cleared(page)
        expect(page.locator("#analyze")).to_be_enabled()
        assert options(page) == [("", "No analyses saved yet")]
        assert [r for r in scenario_rows(fresh_db) if r[1] == pid] == []
        assert proposal_state(fresh_db, pid) == "DRAFT"
        expect(page.locator("#proposal-state")).to_have_text("DRAFT")
        assert portfolio_rows(fresh_db, 1) == before
    page.screenshot(path=tmp_path / "analysis-infeasible.png", full_page=True)

    # SC-08: committed proposals keep readable history and offer no new analysis.
    pid = create(page, fresh_db, side="BUY", security="B", quantity="1").json()["proposalId"]
    response, _ = analyze(page)
    first = response.json()
    approve_proposal(demo_origin, pid)
    status, _ = request_json(demo_origin, f"/groups/1/proposals/{pid}/commit", "g1-member",
                             {"scenarioId": first["scenarioId"], "expectedVersion": 0},
                             key="sc-08")
    assert status == 201
    rows = len(scenario_rows(fresh_db))
    with page.expect_response(is_analyze) as info:  # the page still shows DRAFT
        page.click("#analyze")
    assert info.value.status == 409
    validate_response("post", ACCEPTED_PATH, 409, info.value.json())
    expect(page.locator("#proposal-state")).to_have_text("COMMITTED")
    expect(page.locator("#revision-notice")).to_contain_text("PROPOSAL_ALREADY_COMMITTED")
    expect(page.locator("#revision-notice")).to_contain_text("not resent")
    assert len(scenario_rows(fresh_db)) == rows
    with page.expect_response(is_read):
        click_control(page, "#refresh-proposal")
    expect(page.locator("#proposal-state")).to_have_text("COMMITTED")
    expect(page.locator("#analyze")).to_be_disabled()
    expect(page.locator("#analyze-note")).to_have_text(
        f"Proposal {pid} is COMMITTED, so a new analysis is not offered. Its earlier analyses "
        "stay readable here.")
    expect(page.locator("#scenario-select")).to_be_enabled()
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(first["scenarioId"]))
    expect_review(page, saved(fresh_db, first["scenarioId"]))
    expect(page.locator("#scenario-proposal-state")).to_have_text("COMMITTED")
    expect(page.locator("#scenario-approval")).to_have_text(
        f"Proposal {pid} is COMMITTED. This analysis stays readable as history; it is not a "
        "fresh analysis.")
    assert proposal_state(fresh_db, pid) == "COMMITTED"

    # SC-09: a legacy READY result (history removed from the real saved row)
    # keeps valid tables and provenance and says the chart is unavailable.
    pid = create(page, fresh_db, side="SELL", security="A", quantity="1").json()["proposalId"]
    response, _ = analyze(page)
    legacy_id = response.json()["scenarioId"]
    with psycopg.connect(fresh_db) as conn:
        conn.execute("UPDATE scenarios SET results = results - 'history' WHERE id = %s",
                     (legacy_id,))
    with page.expect_response(is_scenario_read) as read:
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    legacy = read.value.json()
    assert "history" not in legacy
    validate_response("get", SCENARIO_PATH, 200, legacy)
    assert legacy == saved(fresh_db, legacy_id)
    expect_review(page, legacy)
    expect(page.locator("#history-state")).to_have_text(
        "Historical chart unavailable for this saved analysis. The comparison table is still available.")
    page.click("#scenario-provenance summary")
    expect(page.locator("#provenance-list")).to_contain_text(
        "None saved: this older analysis predates saved history.")
    expect(page.locator("#provenance-list")).to_contain_text("prices-demo-v2")
    expect(page.locator("#analyze")).to_be_enabled()
    expect(page.locator("#scenario-error")).to_be_hidden()

    # SC-10 (targeted control): present-but-malformed history is an invalid
    # response, distinct from absence; the previous review is cleared.
    response, _ = analyze(page)
    full_id = response.json()["scenarioId"]
    expect_review(page, saved(fresh_db, full_id))
    url = f"**/groups/1/scenarios/{full_id}"

    def malformed(route):
        real = route.fetch()
        body = real.json()
        body["history"]["points"][5]["current"]["growthIndex"] = -1
        with pytest.raises(Exception):
            validate_response("get", SCENARIO_PATH, 200, body)
        route.fulfill(response=real, json=body)

    page.route(url, malformed)
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    expect(page.locator("#scenario-error-heading")).to_have_text("Invalid response")
    expect_cleared(page)
    page.unroute(url)

    # SC-11 (targeted control): a contract-valid non-READY scenario has its own state.
    failed = {k: v for k, v in saved(fresh_db, full_id).items() if k != "history"}
    failed.update(status="FAILED", current=None, proposed=None)
    validate_response("get", SCENARIO_PATH, 200, failed)
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(legacy_id))
    expect_review(page, legacy)
    page.route(url, lambda route: route.fulfill(status=200, json=failed))
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(full_id))
    expect(page.locator("#scenario-error-heading")).to_have_text(
        f"Scenario {full_id} is FAILED: no results to compare")
    expect_cleared(page)
    page.unroute(url)

    # SC-12 (targeted control): an unreachable service, then a contract 503, then recovery.
    page.route(url, lambda route: route.abort())
    with page.expect_response(is_read):
        click_control(page, "#refresh-scenario")
    expect(page.locator("#scenario-error-heading")).to_have_text("No response")
    expect(page.locator("#detail-status")).to_have_text("no response")
    expect_cleared(page)
    page.unroute(url)
    unavailable = {"code": "SERVICE_UNAVAILABLE",
                   "message": "The service is temporarily unavailable."}
    validate_response("get", SCENARIO_PATH, 503, unavailable)
    page.route(url, lambda route: route.fulfill(status=503, json=unavailable))
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    expect(page.locator("#scenario-error-heading")).to_have_text(
        "503 SERVICE_UNAVAILABLE: service unavailable")
    expect_cleared(page)
    page.unroute(url)
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    expect(page.locator("#scenario-error")).to_be_hidden()
    expect_review(page, saved(fresh_db, full_id))

    # SC-09 (continued): the legacy result is still committable; no new restriction.
    version = portfolio_rows(fresh_db, 1)["version"]
    approve_proposal(demo_origin, pid)
    status, _ = request_json(demo_origin, f"/groups/1/proposals/{pid}/commit", "g1-member",
                             {"scenarioId": legacy_id, "expectedVersion": version}, key="sc-09")
    assert status == 201 and proposal_state(fresh_db, pid) == "COMMITTED"

    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin,
                          aborted={demo_origin + f"/groups/1/scenarios/{full_id}"})


@pytest.mark.browser
def test_interrupted_analyze_access_changes_and_late_responses(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    posts = watch_posts(page)
    open_page(page, demo_origin)
    pid = create(page, fresh_db).json()["proposalId"]
    before = portfolio_rows(fresh_db, 1)

    # SC-13: the service saves a scenario but the 202 is lost on the way back.
    lost = {}

    def lose_response(route):
        lost["body"] = route.fetch().json()  # really sent to and answered by the service
        route.abort()

    page.route(f"**/groups/1/proposals/{pid}/scenarios", lose_response)
    page.click("#analyze")
    expect(page.locator("#scenario-error-heading")).to_have_text(
        "No response: an analysis may have been saved")
    expect(page.locator("#scenario-error-text")).to_contain_text("does not retry automatically")
    expect(page.locator("#scenario-error-text")).to_contain_text("Refresh analyses")
    expect(page.locator("#analyze")).to_be_enabled()
    expect_cleared(page)
    page.unroute(f"**/groups/1/proposals/{pid}/scenarios")
    wait(page, 300)
    assert len([p for p in posts if ANALYZE.search(p)]) == 1  # no automatic retry
    lost_id = lost["body"]["scenarioId"]
    assert [r[0] for r in scenario_rows(fresh_db)] == [lost_id]
    with page.expect_response(is_read):
        click_control(page, "#refresh-scenario")
    expect(page.locator("#proposal")).to_have_attribute("aria-busy", "false")
    assert options(page)[1][0] == str(lost_id)
    expect(page.locator("#scenario-select")).to_have_value("")
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(lost_id))
    expect_review(page, saved(fresh_db, lost_id))
    page.screenshot(path=tmp_path / "analysis-uncertain.png", full_page=True)
    response, _ = analyze(page)
    second_id = response.json()["scenarioId"]

    # SC-14 (expected error demos): identity changes clear the protected review;
    # real 404 and 401 never show earlier tables.
    sent = []
    page.on("request", lambda r: SCENARIO_READ.search(r.url) and sent.append(r.url))
    with page.expect_response(is_read) as info:
        select_account(page, "g1-outsider")
    assert info.value.status == 404
    expect_cleared(page)
    assert options(page) == [("", "Open a proposal first")]
    expect(page.locator("#analyze")).to_be_disabled()
    expect(page.locator("#scenario-error")).to_be_hidden()
    select_account(page, "")
    expect(page.locator("#sign-in-form")).to_be_visible()
    expect_cleared(page)
    assert sent == []
    with page.expect_response(is_scenario_read) as read:  # the latest is read again
        with page.expect_response(is_read):
            select_account(page, "g1-member")
    assert read.value.status == 200
    expect_review(page, saved(fresh_db, second_id))
    set_membership(fresh_db, "g1-member", 1, None)
    try:
        with page.expect_response(is_scenario_read) as read:
            select_control(page, "#scenario-select", str(lost_id))
        assert read.value.status == 404
        validate_response("get", SCENARIO_PATH, 404, read.value.json())
        expect(page.locator("#scenario-error-heading")).to_have_text(
            "404 NOT_FOUND: not visible to g1-member")
        expect_cleared(page)
        assert options(page) == [("", "Open a proposal first")]  # protected list cleared too
        expect(page.locator("#refresh-scenario")).to_be_disabled()
        with page.expect_response(is_read) as info:
            click_control(page, "#refresh-proposal")
        assert info.value.status == 404
        expect(page.locator("#proposal-error-heading")).to_have_text(
            "404 NOT_FOUND: not visible to g1-member")
    finally:
        set_membership(fresh_db, "g1-member", 1, "member")
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-proposal")
    expect_review(page, saved(fresh_db, second_id))

    # SC-15: an Analyze held while the context moves is delivered late and ignored.
    held = []
    page.route(f"**/groups/1/proposals/{pid}/scenarios", lambda route: held.append(route))
    page.click("#analyze")
    expect(page.locator("#analyze")).to_have_text("Analyzing…")
    with page.expect_response(demo_origin + "/groups/2/portfolio/history"):
        select_control(page, "#group", "2")
    expect_cleared(page)
    expect(page.locator("#analyze")).to_be_disabled()  # still one in flight
    reads = len(sent)
    with page.expect_response(is_analyze) as info:
        held[0].continue_()
    late = info.value
    assert late.status == 202
    late.finished()
    page.unroute(f"**/groups/1/proposals/{pid}/scenarios")
    wait(page, 200)
    assert len(sent) == reads  # its status URL is not followed
    expect_cleared(page)
    expect(page.locator("#scenario-error")).to_be_hidden()
    assert not page.locator("#detail-request").inner_text().startswith("POST")
    assert late.json()["scenarioId"] in [r[0] for r in scenario_rows(fresh_db)]
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            select_control(page, "#group", "1")
    expect_review(page, saved(fresh_db, late.json()["scenarioId"]))

    # SC-15 (continued): in a tab whose AbortController cannot cancel, obsolete
    # scenario reads (a superseded selection, then an earlier identity) are
    # delivered and ignored.
    guarded = page.context.browser.new_context().new_page()
    guarded.on("console", lambda m: m.type == "error" and evidence["console"].append(m.text))
    guarded.add_init_script("AbortController.prototype.abort = function () {};")
    with guarded.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(guarded, demo_origin)
    fill_control(guarded, "#open-id", str(pid))
    with guarded.expect_response(is_scenario_read):
        with guarded.expect_response(is_read):
            click_control(guarded, "#open-proposal")
    held = []
    old = f"**/groups/1/scenarios/{lost_id}"
    guarded.route(old, lambda route: held.append(route))
    select_control(guarded, "#scenario-select", str(lost_id))
    expect(guarded.locator("#scenario-status")).to_contain_text(f"Loading scenario {lost_id}")
    with guarded.expect_response(is_scenario_read):
        select_control(guarded, "#scenario-select", str(second_id))
    expect_review(guarded, saved(fresh_db, second_id))
    with guarded.expect_response(is_scenario_read) as info:
        held[0].continue_()
    guarded.unroute(old)
    assert info.value.status == 200 and info.value.json()["scenarioId"] == lost_id
    info.value.finished()
    wait(guarded, 100)
    expect_review(guarded, saved(fresh_db, second_id))
    expect(guarded.locator("#detail-request")).to_have_text(
        f"GET /groups/1/scenarios/{second_id}")
    held = []
    guarded.route(old, lambda route: held.append(route))
    select_control(guarded, "#scenario-select", str(lost_id))
    select_account(guarded, "")
    expect(guarded.locator("#sign-in-form")).to_be_visible()
    with guarded.expect_response(is_scenario_read) as info:
        held[0].continue_()
    guarded.unroute(old)
    assert info.value.status == 200
    info.value.finished()
    wait(guarded, 100)
    expect_cleared(guarded)
    expect(guarded.locator("#scenario-error")).to_be_hidden()
    expect(guarded.locator("#workspace")).to_be_hidden()
    assert_no_token_leak(guarded, tokens)
    guarded.close()

    assert portfolio_rows(fresh_db, 1) == before
    assert proposal_state(fresh_db, pid) == "DRAFT"
    assert_no_token_leak(page, tokens)
    planned = {demo_origin + f"/groups/1/proposals/{pid}/scenarios"}
    assert set(evidence["failed"]) <= planned | {
        demo_origin + f"/groups/1/scenarios/{s}" for s in (lost_id, second_id)}
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin, aborted=set(evidence["failed"]))


@pytest.mark.browser
def test_analysis_keyboard_details_and_narrow_layout(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    open_page(page, demo_origin)
    pid = create(page, fresh_db).json()["proposalId"]

    # SC-16: keyboard only. Focus Analyze and press Enter;
    # Tab on to the selector, Refresh analyses and the provenance disclosure.
    page.focus("#analyze")
    page.keyboard.press("Tab")
    page.keyboard.press("Shift+Tab")
    assert page.evaluate("() => document.activeElement.id") == "analyze"
    outline = page.evaluate(
        "() => getComputedStyle(document.activeElement).outlineStyle + ' ' "
        "+ getComputedStyle(document.activeElement).outlineWidth")
    assert outline == "solid 3px"
    with page.expect_response(is_read):
        with page.expect_response(lambda r: is_scenario_read(r)
                                  and r.json().get("status") == "READY") as read:
            with page.expect_response(is_analyze) as info:
                page.keyboard.press("Enter")
    assert info.value.status == 202
    body = read.value.json()
    assert body == saved(fresh_db, info.value.json()["scenarioId"])
    expect_review(page, body)
    page.focus("#analyze")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.closest('details').id") == "scenario-options"
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.id") == "scenario-select"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.id") == "refresh-scenario"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.dataset.metric") == "growth"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.dataset.metric") == "risk"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.id") == "history-date"
    page.locator("#scenario-provenance summary").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#scenario-provenance")).to_have_attribute("open", "")

    # The request disclosure stays credential-free.
    page.click("#request-details summary")
    expect(page.locator("#detail-request")).to_have_text(f"GET /groups/1/proposals/{pid}")
    expect(page.locator("#detail-authorization")).to_have_text("Bearer token sent (value hidden)")
    page.screenshot(path=tmp_path / "analysis-desktop.png", full_page=True)

    # SC-16 (narrow): controls and tables stack in one column, no sideways scrolling.
    page.set_viewport_size({"width": 390, "height": 844})
    boxes = [page.locator(s).bounding_box() for s in (
        "#analyze", "#scenario-select", "#refresh-scenario")]
    for upper, lower in zip(boxes, boxes[1:]):
        assert lower["y"] >= upper["y"] + upper["height"] - 1
    current = page.locator("#current-holdings").bounding_box()
    proposed = page.locator("#proposed-holdings").bounding_box()
    assert proposed["y"] >= current["y"] + current["height"] - 1
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    for selector in ("#analyze", "#scenario-select", "#refresh-scenario", "#compare",
                     "#current-holdings", "#proposed-holdings", "#scenario-provenance"):
        box = page.locator(selector).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 390, selector
    page.screenshot(path=tmp_path / "analysis-narrow.png", full_page=True)
    assert_no_token_leak(page, tokens)
    assert_clean_evidence(evidence, demo_origin)


EXECUTED_ROWS = {
    **{row: test_analyze_follows_its_own_202_and_reviews_the_saved_snapshot
       for row in ("SC-01", "SC-02", "SC-03", "SC-04", "SC-05", "SC-06")},
    **{row: test_infeasible_committed_legacy_and_invalid_results
       for row in ("SC-07", "SC-08", "SC-09", "SC-10", "SC-11", "SC-12")},
    **{row: test_interrupted_analyze_access_changes_and_late_responses
       for row in ("SC-13", "SC-14", "SC-15")},
    "SC-16": test_analysis_keyboard_details_and_narrow_layout,
}
