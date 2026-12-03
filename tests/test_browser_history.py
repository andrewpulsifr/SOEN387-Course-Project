"""Real Chromium compares saved growth and rolling-risk histories (ticket #27).

Course: Ch. 5 §§5.3, 5.5 and listing 5.1 (one copy of each financial rule,
behind the service; the presentation only formats what the use case
returned) and Ch. 2 §2.8, listing 2.3 (`schema_for`: check the real response
against the contract, never the server's source). The workspace draws the
persisted `ScenarioHistory` of `GET /groups/{g}/scenarios/{s}` as two SVG
line views, a keyboard date inspector and an HTML data table; this module
proves that every plotted point, label and cell is that response, which in
turn equals the stored JSON read back with SQL and ticket #27's independent
literals (derived with rational arithmetic, not with production risk code).

Chromium clicks and keys the real Analyze button, proposal and scenario
selectors, date slider, charts and disclosures of the `frontend/` client;
every request reaches the production app factory in a separate process with
explicit demo mode and prices-demo-v2, on a disposable seeded PostgreSQL
database. Network control is used only to hold a read (loading and late
responses) or to return states a healthy service cannot produce on demand
(malformed history, a non-READY scenario). A legacy READY result is a real
saved row whose history is removed with SQL.

Rows HC-01 to HC-07 of `docs/control-inventory.md` are executed here.
Missing packages or browsers fail; nothing here is ever skipped.
"""

import re

import psycopg
import pytest
from demo_browser import (
    click_control, fill_control, open_workspace, select_account, select_control,
)
from playwright.sync_api import expect

from contract import validate_response
from live_server import approve_proposal, request_json
from test_browser_analysis import (
    PLANNED, SCENARIO_PATH, analyze, expect_review, is_scenario_read, open_page, options, saved,
    wait,
)
from test_browser_proposals import create, is_read
from test_browser_workspace import (  # noqa: F401 (fixtures used by name)
    assert_clean_evidence, assert_no_token_leak, captures_off, demo_origin, demo_tokens,
    evidence, portfolio_rows,
)

# Ticket #27's independent expectations under prices-demo-v2: final growth
# index, mean daily return, full-window volatility, last-20 rolling volatility.
CURRENT = (102.03675505890406504774, 0.00038639951380095093820748,
           0.010113493402141265753738, 0.0071130860785114424615924)
PROPOSED = {
    "BUY 1 B": (104.12526543335814410642, 0.00070111497467357772764389,
                0.0074432226491648297692489, 0.0054607465988065103163374),
    "BUY 1 A": (103.48752975266480389113, 0.00077279902760190187641496,
                0.020226986804282531507476, 0.014226172157022884923185),
    "SELL 1 A": (100, 0, 0, 0),
}
CHARTS = (("growth-chart", "growthIndex", 2), ("risk-chart", "rollingVolatility", 6))
SERIES = ("current", "proposed")
UNAVAILABLE = "unavailable (fewer than 20 returns)"
PATH = re.compile(r"([ML])(-?\d+\.\d+) (-?\d+\.\d+)")
PINE, COPPER = "rgb(48, 75, 60)", "rgb(144, 67, 41)"


# ---- reading the page ----

def geometry(page, chart):
    """(y-min, y-max, plot x, plot y, plot width, plot height) of one chart."""
    svg = page.locator(f"#{chart}")
    x, y, w, h = map(float, svg.get_attribute("data-plot").split())
    return (float(svg.get_attribute("data-y-min")), float(svg.get_attribute("data-y-max")),
            x, y, w, h)


def drawn_runs(page, chart, series):
    """The plotted line as runs of (x, y); a new run starts after each gap."""
    d = page.locator(f"#{chart} .series.{series} path").get_attribute("d")
    runs = []
    for command, x, y in PATH.findall(d):
        if command == "M":
            runs.append([])
        runs[-1].append((float(x), float(y)))
    assert "".join(c + x + " " + y for c, x, y in PATH.findall(d)) == d  # only M/L segments
    return runs


def expected_runs(points, key, series, geo, values=None):
    """Where the saved values must be plotted, computed here from the response."""
    lo, hi, x0, y0, w, h = geo
    runs, previous = [], None
    for i, point in enumerate(points):
        value = point[series][key] if values is None else values[i]
        if value is None:
            previous = None
            continue
        if previous is None:
            runs.append([])
        previous = (x0 + i * w / (len(points) - 1), y0 + (hi - value) / (hi - lo) * h)
        runs[-1].append(previous)
    return runs


def table(page):
    return page.evaluate(
        """() => [...document.querySelectorAll('#history-table-body tr')].map(r => [
            r.querySelector('th').textContent,
            ...[...r.querySelectorAll('td')].map(c => [c.dataset.value, c.textContent])])""")


def readout(page):
    ids = ("readout-date", "readout-growth-current", "readout-growth-proposed",
           "readout-risk-current", "readout-risk-proposed")
    return page.evaluate(
        "ids => ids.map(id => [document.getElementById(id).dataset.value ?? null, "
        "document.getElementById(id).textContent])", list(ids))


def shown(value, digits):
    return UNAVAILABLE if value is None else f"{value:.{digits}f}"


def exact(value):
    return "null" if value is None else value


def as_number(text):
    return None if text == "null" else float(text)


def expect_inspected(page, points, i):
    """Slider, readout and both chart cursors show saved point `i`."""
    point = points[i]
    expect(page.locator("#history-date")).to_have_value(str(i))
    expect(page.locator("#history-date")).to_have_attribute("aria-valuetext", point["date"])
    rows = readout(page)
    assert rows[0] == [None, point["date"]]
    for (value, text), (key, digits, series) in zip(rows[1:], (
            ("growthIndex", 2, "current"), ("growthIndex", 2, "proposed"),
            ("rollingVolatility", 6, "current"), ("rollingVolatility", 6, "proposed"))):
        saved_value = point[series][key]
        assert as_number(value) == saved_value  # the exact saved number
        assert text == shown(saved_value, digits)  # display rounding only
    for chart, key, _ in CHARTS:
        lo, hi, x0, y0, w, h = geometry(page, chart)
        assert page.locator(f"#{chart}").get_attribute("data-inspected") == str(i)
        x = float(page.locator(f"#{chart} .cursor line").get_attribute("x1"))
        assert x == pytest.approx(x0 + i * w / (len(points) - 1), abs=1e-4)
        for series in SERIES:
            dot = page.locator(f"#{chart} .cursor circle.{series}")
            value = point[series][key]
            if value is None:
                assert dot.get_attribute("visibility") == "hidden"
            else:
                assert dot.get_attribute("visibility") is None
                assert float(dot.get_attribute("cy")) == pytest.approx(
                    y0 + (hi - value) / (hi - lo) * h, abs=1e-4)


def chart_state(page):
    """Domains and paths, to prove inspection never moves them."""
    return [(geometry(page, chart), page.locator(f"#{chart} .series path").evaluate_all(
        "ps => ps.map(p => p.getAttribute('d'))")) for chart, _, _ in CHARTS]


def expect_charts(page, body, inspected=60):
    """Both views, labels and the data table are exactly `body`'s saved history."""
    points = body["history"]["points"]
    expect(page.locator("#history-view")).to_be_visible()
    expect(page.locator("#history-state")).to_have_text("Synthetic prices · historical illustration")
    for chart, key, digits in CHARTS:
        geo = geometry(page, chart)
        values = [p[s][key] for p in points for s in SERIES if p[s][key] is not None]
        assert geo[0] <= min(values) and max(values) <= geo[1]  # both series in the domain
        if key == "rollingVolatility":
            assert geo[0] == 0  # volatility starts at zero
        for series in SERIES:
            drawn, want = drawn_runs(page, chart, series), expected_runs(points, key, series, geo)
            assert [len(r) for r in drawn] == [len(r) for r in want]
            for got, ideal in zip(sum(drawn, []), sum(want, [])):
                assert got == pytest.approx(ideal, abs=1e-4)
        assert page.locator(f"#{chart} .direct-label").all_text_contents() == [
            "Current", "Proposed"]
        styles = page.locator(f"#{chart} .series path").evaluate_all(
            "ps => ps.map(p => [getComputedStyle(p).stroke, getComputedStyle(p).strokeDasharray,"
            " getComputedStyle(p).fill])")
        assert styles[0] == [PINE, "none", "none"]  # Current: solid Pine
        assert styles[1][0] == COPPER and styles[1][1] != "none"  # Proposed: dashed Copper
        assert page.locator(f"#{chart}").get_attribute("role") == "img"
        last = points[-1]
        desc = page.locator(f"#{chart}-desc").text_content()
        assert f"Current is {shown(last['current'][key], digits)}" in desc
        assert f"Proposed is {shown(last['proposed'][key], digits)}" in desc
    # The growth geometry uses the unrounded values: rounding to the label's two
    # places would move the line by more than the drawing precision.
    geo = geometry(page, "growth-chart")
    rounded = expected_runs(points, "growthIndex", "proposed", geo,
                            [round(p["proposed"]["growthIndex"], 2) for p in points])
    if any(round(p["proposed"]["growthIndex"], 2) != p["proposed"]["growthIndex"]
           for p in points):
        assert max(abs(a[1] - b[1]) for a, b in zip(sum(drawn_runs(
            page, "growth-chart", "proposed"), []), sum(rounded, []))) > 1e-3
    # The accessible equivalent lists every date and every saved value.
    rows = table(page)
    assert [r[0] for r in rows] == [p["date"] for p in points]
    for row, point in zip(rows, points):
        cells = [(key, digits, s) for _, key, digits in CHARTS for s in SERIES]
        for (value, text), (key, digits, series) in zip(row[1:], cells):
            saved_value = point[series][key]
            assert as_number(value) == saved_value
            assert text == ("unavailable" if saved_value is None
                            else f"{saved_value:.{digits}f}")
    expect(page.locator("#history-fixture")).to_have_text(body["fixtureVersion"])
    expect(page.locator("#history-valuation")).to_have_text(body["valuationDate"])
    expect(page.locator("#history-first-rolling")).to_have_text(points[20]["date"])
    expect_inspected(page, points, inspected)  # a new scenario opens at its last date


def expect_no_plot(page):
    expect(page.locator("#history-view")).to_be_hidden()
    for chart, _, _ in CHARTS:
        assert page.locator(f"#{chart} > *").count() == 0
        assert page.locator(f"#{chart}").get_attribute("data-y-min") is None
    assert page.locator("#history-table-body tr").count() == 0
    assert all(text == "" for _, text in readout(page))


# ---- independent checks ----

def expect_window(body):
    """61 growth positions, 60 returns, 41 rolling estimates, with the dated warm-up."""
    points = body["history"]["points"]
    assert len(points) == 61 and body["observationCount"] == 60
    assert (points[0]["date"], points[-1]["date"]) == ("2026-09-01", "2026-10-31")
    assert (body["dateRange"]["start"], body["dateRange"]["end"]) == ("2026-09-01", "2026-10-31")
    assert (points[1]["date"], points[20]["date"], points[40]["date"]) == (
        "2026-09-02", "2026-09-21", "2026-10-11")  # first window Sep 2-21; last starts Oct 11
    for series in SERIES:
        assert points[0][series]["growthIndex"] == 100
        rolling = [p[series]["rollingVolatility"] for p in points]
        assert rolling[:20] == [None] * 20  # initial position + first 19 return dates
        assert None not in rolling[20:] and len(rolling[20:]) == 41


def expect_literals(page, body, terms):
    """Real JSON and readable values agree with the independent literals."""
    points = body["history"]["points"]
    for series, (index, mean, volatility, rolling) in (("current", CURRENT),
                                                         ("proposed", PROPOSED[terms])):
        last, view = points[-1][series], body[series]
        if terms == "SELL 1 A" and series == "proposed":  # exactly, not approximately
            assert (last["growthIndex"], view["meanDailyReturn"], view["volatility"],
                    last["rollingVolatility"]) == (100, 0, 0, 0)
        assert last["growthIndex"] == pytest.approx(index, rel=0, abs=1e-12)
        assert last["rollingVolatility"] == pytest.approx(rolling, rel=0, abs=1e-12)
        assert view["meanDailyReturn"] == pytest.approx(mean, rel=0, abs=1e-12)
        assert view["volatility"] == pytest.approx(volatility, rel=0, abs=1e-12)
        # Display rounding of the literal equals what the page shows.
        kind = 1 if series == "current" else 2
        assert readout(page)[kind][1] == f"{index:.2f}"
        assert readout(page)[kind + 2][1] == f"{rolling:.6f}"
    compare = page.locator("#compare-body tr")
    assert compare.nth(2).locator("td").all_inner_texts() == [
        f"{CURRENT[1]:.6f}", f"{PROPOSED[terms][1]:.6f}"]
    assert compare.nth(3).locator("td").all_inner_texts() == [
        f"{CURRENT[2]:.6f}", f"{PROPOSED[terms][2]:.6f}"]


def beats(points, a, b):
    """Return dates on which allocation `a`'s saved growth rose more than `b`'s."""
    return sum(1 for prev, point in zip(points, points[1:])
               if point[a]["growthIndex"] / prev[a]["growthIndex"]
               - point[b]["growthIndex"] / prev[b]["growthIndex"] > 1e-12)


def analyzed(page, url, *, side, security):
    create(page, url, side=side, security=security, quantity="1")
    response, read = analyze(page)
    assert response.status == 202 and read.status == 200
    body = read.json()
    validate_response("get", SCENARIO_PATH, 200, body)
    assert body == saved(url, response.json()["scenarioId"])  # SQL readback
    return body


def hold(page, scenario_id):
    held = []
    page.route(f"**/groups/1/scenarios/{scenario_id}", lambda route: held.append(route))
    return held


# ---- tests ----

@pytest.mark.browser
def test_buy_b_charts_inspector_and_table_show_the_saved_history(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    open_page(page, demo_origin)
    before = portfolio_rows(fresh_db, 1)

    # HC-01: Analyze BUY 1 B; both views, labels and assumptions show its history.
    body = analyzed(page, fresh_db, side="BUY", security="B")
    expect_review(page, body)
    expect_window(body)
    expect_charts(page, body)
    expect_literals(page, body, "BUY 1 B")
    points = body["history"]["points"]
    assert beats(points, "current", "proposed") == 25  # Current wins 25 return dates
    expect(page.locator("#growth-figure figcaption")).to_contain_text("Growth index · base 100")
    caption = page.locator("#risk-figure figcaption")
    expect(caption).to_contain_text("Rolling volatility · daily decimal · 20 returns")
    expect(caption).to_contain_text("Available from 2026-09-21")
    page.locator("#history-method summary").click()
    assumptions = page.locator("#history-assumptions").inner_text()
    for phrase in ("Synthetic daily prices from fixture prices-demo-v2",
                   "dates include weekends, so 20 observations are not 20 trading sessions",
                   f"weights it has on the valuation date ({body['valuationDate']})",
                   "rebalanced daily", "fractional positions", "no trading costs",
                   "not a forecast", "sample standard deviation of the last 20 daily returns",
                   "not annualized", "summary table uses the full window"):
        assert phrase in assumptions, phrase
    page.locator("#history-method summary").click()
    expect(page.locator("#history .legend")).to_have_text("CurrentProposed")
    stable = chart_state(page)

    # HC-02: keyboard date inspection; the domains and lines never move.
    page.locator("#history-metrics [data-metric=risk]").focus()
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "history-date"
    outline = page.evaluate(
        "() => getComputedStyle(document.activeElement).outlineStyle + ' ' "
        "+ getComputedStyle(document.activeElement).outlineWidth")
    assert outline == "solid 3px"
    page.keyboard.press("Home")
    expect_inspected(page, points, 0)
    assert readout(page)[3:] == [["null", UNAVAILABLE], ["null", UNAVAILABLE]]
    for _ in range(19):
        page.keyboard.press("ArrowRight")
    expect_inspected(page, points, 19)  # 2026-09-20: still warming up
    assert points[19]["date"] == "2026-09-20" and readout(page)[3][0] == "null"
    page.keyboard.press("ArrowRight")
    expect_inspected(page, points, 20)  # 2026-09-21: first defined rolling value
    assert readout(page)[3][0] != "null"
    page.keyboard.press("ArrowLeft")
    expect_inspected(page, points, 19)
    page.keyboard.press("End")
    expect_inspected(page, points, 60)
    assert chart_state(page) == stable

    # HC-03: pointer inspection on both charts and the slider.
    def click_chart(chart, i):
        page.locator(f"#{chart}").scroll_into_view_if_needed()
        box = page.locator(f"#{chart}").bounding_box()
        _, _, x0, y0, w, h = geometry(page, chart)
        scale = box["width"] / 640
        page.mouse.click(box["x"] + (x0 + i * w / 60) * scale, box["y"] + (y0 + h / 2) * scale)

    click_chart("growth-chart", 30)
    expect_inspected(page, points, 30)
    page.get_by_role("button", name="Rolling volatility").click()
    expect(page.locator("#growth-chart")).to_be_hidden()
    expect_inspected(page, points, 30)
    click_chart("risk-chart", 5)
    expect_inspected(page, points, 5)  # a warm-up date: rolling unavailable
    click_chart("risk-chart", 40)
    expect_inspected(page, points, 40)  # 2026-10-11, the last window's starting price
    page.locator("#history-date").scroll_into_view_if_needed()
    slider = page.locator("#history-date").bounding_box()
    page.mouse.move(slider["x"] + slider["width"] / 2, slider["y"] + slider["height"] / 2)
    page.mouse.down()
    page.mouse.move(slider["x"] + 1, slider["y"] + slider["height"] / 2, steps=5)
    page.mouse.up()
    expect_inspected(page, points, 0)
    page.mouse.click(slider["x"] + slider["width"] - 1, slider["y"] + slider["height"] / 2)
    expect_inspected(page, points, 60)
    assert chart_state(page) == stable
    page.locator("#history").screenshot(path=tmp_path / "history-desktop-charts.png")

    # HC-04: the data table disclosure, the accessible equivalent of both views.
    disclosure = page.locator("#history-table-disclosure")
    expect(disclosure).not_to_have_attribute("open", "")
    expect(page.locator("#history-table")).to_be_hidden()
    page.click("#history-table-disclosure summary")
    expect(disclosure).to_have_attribute("open", "")
    expect(page.locator("#history-table")).to_be_visible()
    expect(page.locator("#history-table-body tr")).to_have_count(61)
    expect(page.locator("#history-table-body tr").nth(19).locator("td").nth(2)).to_have_text(
        "unavailable")
    expect(page.locator("#history-table-body tr").nth(20).locator("td").nth(2)).to_have_text(
        f"{points[20]['current']['rollingVolatility']:.6f}")
    page.screenshot(path=tmp_path / "history-desktop-review.png", full_page=True)
    page.click("#history-table-disclosure summary")
    expect(disclosure).not_to_have_attribute("open", "")
    assert chart_state(page) == stable

    assert portfolio_rows(fresh_db, 1) == before  # analyzing and inspecting change nothing
    assert_no_token_leak(page, tokens)
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_buy_a_and_sell_a_histories_switch_without_stale_plots(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    open_page(page, demo_origin)
    before = portfolio_rows(fresh_db, 1)

    # HC-05: real BUY 1 A and SELL 1 A scenarios.
    buy_a = analyzed(page, fresh_db, side="BUY", security="A")
    expect_window(buy_a)
    expect_charts(page, buy_a)
    expect_literals(page, buy_a, "BUY 1 A")
    for key in ("meanDailyReturn", "volatility"):  # BUY 1 A doubles Current's mean and risk
        assert buy_a["proposed"][key] == pytest.approx(2 * buy_a["current"][key], rel=0,
                                                       abs=1e-12)
    last = buy_a["history"]["points"][-1]
    assert last["proposed"]["rollingVolatility"] == pytest.approx(
        2 * last["current"]["rollingVolatility"], rel=0, abs=1e-12)
    assert last["proposed"]["growthIndex"] != pytest.approx(  # but not its compounded index
        100 + 2 * (last["current"]["growthIndex"] - 100), abs=1e-6)

    sell_a = analyzed(page, fresh_db, side="SELL", security="A")
    expect_window(sell_a)
    expect_charts(page, sell_a)
    expect_literals(page, sell_a, "SELL 1 A")
    points = sell_a["history"]["points"]
    # All-cash Proposed: growth flat at 100; rolling a real zero after warm-up,
    # drawn on the zero axis, not a gap.
    assert {p["proposed"]["growthIndex"] for p in points} == {100}
    assert [p["proposed"]["rollingVolatility"] for p in points[20:]] == [0] * 41
    _, _, _, y0, _, h = geometry(page, "risk-chart")
    runs = drawn_runs(page, "risk-chart", "proposed")
    assert len(runs) == 1 and len(runs[0]) == 41
    assert all(y == pytest.approx(y0 + h, abs=1e-4) for _, y in runs[0])
    page.focus("#history-date")
    page.keyboard.press("Home")
    for _ in range(20):
        page.keyboard.press("ArrowRight")
    expect_inspected(page, points, 20)
    assert readout(page)[4] == ["0", "0.000000"]
    page.keyboard.press("ArrowLeft")
    assert readout(page)[4] == ["null", UNAVAILABLE]
    page.keyboard.press("End")
    assert readout(page)[4] == ["0", "0.000000"]

    # HC-05 (switching): choosing another opened proposal clears the plots while
    # its scenario read is held, then shows only that scenario's history.
    buy_a_proposal, sell_proposal = buy_a["proposalId"], sell_a["proposalId"]
    held = hold(page, buy_a["scenarioId"])
    with page.expect_response(is_read):
        select_control(page, "#remembered", str(buy_a_proposal))
    expect(page.locator("#scenario-status")).to_contain_text(
        f"Loading scenario {buy_a['scenarioId']}")
    expect(page.locator("#scenario-view")).to_be_hidden()
    expect_no_plot(page)
    with page.expect_response(is_scenario_read):
        held[0].continue_()
    page.unroute(f"**/groups/1/scenarios/{buy_a['scenarioId']}")
    expect_review(page, buy_a)
    expect_charts(page, buy_a)
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            select_control(page, "#remembered", str(sell_proposal))
    expect_charts(page, sell_a)

    # Analyze again in the same proposal; the selector switches between its histories.
    response, read = analyze(page)
    again = read.json()
    assert again == saved(fresh_db, response.json()["scenarioId"])
    expect_charts(page, again)
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(sell_a["scenarioId"]))
    expect_charts(page, sell_a)
    page.screenshot(path=tmp_path / "history-sell-a.png", full_page=True)

    assert portfolio_rows(fresh_db, 1) == before
    assert_no_token_leak(page, tokens)
    assert_clean_evidence(evidence, demo_origin)


@pytest.mark.browser
def test_legacy_invalid_inaccessible_and_late_reads_clear_the_plots(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    open_page(page, demo_origin)
    first = analyzed(page, fresh_db, side="BUY", security="B")
    pid = first["proposalId"]
    response, read = analyze(page)
    legacy_id = response.json()["scenarioId"]
    expect_charts(page, read.json())

    # HC-06: legacy READY without history (a real row stripped with SQL).
    with psycopg.connect(fresh_db) as conn:
        conn.execute("UPDATE scenarios SET results = results - 'history' WHERE id = %s",
                     (legacy_id,))
    with page.expect_response(is_scenario_read) as info:
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    legacy = info.value.json()
    assert "history" not in legacy and legacy == saved(fresh_db, legacy_id)
    validate_response("get", SCENARIO_PATH, 200, legacy)
    expect_review(page, legacy)  # tables retained
    expect(page.locator("#history-state")).to_have_text(
        "Historical chart unavailable for this saved analysis. The comparison table is still available.")
    expect_no_plot(page)
    expect(page.locator("#scenario-error")).to_be_hidden()
    expect(page.locator("#analyze")).to_be_enabled()
    page.screenshot(path=tmp_path / "history-legacy-empty.png", full_page=True)

    # HC-06: present-but-malformed history (targeted control) clears the plots.
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(first["scenarioId"]))
    expect_charts(page, first)
    url = f"**/groups/1/scenarios/{first['scenarioId']}"

    def malformed(route):
        real = route.fetch()
        changed = real.json()
        changed["history"]["points"][30]["proposed"]["rollingVolatility"] = -0.5
        with pytest.raises(Exception):
            validate_response("get", SCENARIO_PATH, 200, changed)
        route.fulfill(response=real, json=changed)

    page.route(url, malformed)
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    expect(page.locator("#scenario-error-heading")).to_have_text("Invalid response")
    expect_no_plot(page)
    page.screenshot(path=tmp_path / "history-invalid-error.png", full_page=True)
    page.unroute(url)

    # A broken warm-up shape is malformed too: a gap after the 20-return
    # warm-up, or a rolling value before it (the schema alone allows both).
    def reshape(index, value):
        def handler(route):
            real = route.fetch()
            changed = real.json()
            changed["history"]["points"][index]["current"]["rollingVolatility"] = value
            route.fulfill(response=real, json=changed)
        return handler

    for index, value in ((30, None), (5, 0.01)):
        reshaped = reshape(index, value)
        with page.expect_response(is_scenario_read):
            with page.expect_response(is_read):
                click_control(page, "#refresh-scenario")
        expect_charts(page, first)
        page.route(url, reshaped)
        with page.expect_response(is_scenario_read):
            with page.expect_response(is_read):
                click_control(page, "#refresh-scenario")
        expect(page.locator("#scenario-error-heading")).to_have_text("Invalid response")
        expect_no_plot(page)
        page.unroute(url)

    # HC-06: a contract-valid non-READY scenario (targeted control) clears them too.
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    expect_charts(page, first)
    failed = {k: v for k, v in first.items() if k != "history"}
    failed.update(status="FAILED", current=None, proposed=None)
    validate_response("get", SCENARIO_PATH, 200, failed)
    page.route(url, lambda route: route.fulfill(status=200, json=failed))
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    expect(page.locator("#scenario-error-heading")).to_have_text(
        f"Scenario {first['scenarioId']} is FAILED: no results to compare")
    expect_no_plot(page)
    page.unroute(url)

    # HC-06: an inaccessible selection (expected error demo) clears them.
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            click_control(page, "#refresh-scenario")
    expect_charts(page, first)
    with page.expect_response(is_read) as info:
        select_account(page, "g1-outsider")
    assert info.value.status == 404
    expect_no_plot(page)
    assert options(page) == [("", "Open a proposal first")]
    with page.expect_response(is_scenario_read):
        with page.expect_response(is_read):
            select_account(page, "g1-member")
    expect_review(page, legacy)  # the proposal's latest analysis is read again
    expect_no_plot(page)
    with page.expect_response(is_scenario_read):
        select_control(page, "#scenario-select", str(first["scenarioId"]))
    expect_charts(page, first)

    # HC-06: in a tab whose AbortController cannot cancel, a delayed read of the
    # history scenario never restores its plot after a switch or a context change.
    guarded = page.context.browser.new_context().new_page()
    guarded.on("console", lambda m: m.type == "error" and evidence["console"].append(m.text))
    guarded.add_init_script("AbortController.prototype.abort = function () {};")
    with guarded.expect_response(demo_origin + "/groups/1/portfolio/history"):
        open_workspace(guarded, demo_origin)
    fill_control(guarded, "#open-id", str(pid))
    with guarded.expect_response(is_scenario_read):
        with guarded.expect_response(is_read):
            click_control(guarded, "#open-proposal")
    expect_review(guarded, legacy)
    held = hold(guarded, first["scenarioId"])
    select_control(guarded, "#scenario-select", str(first["scenarioId"]))
    expect_no_plot(guarded)
    with guarded.expect_response(is_scenario_read):
        select_control(guarded, "#scenario-select", str(legacy_id))
    expect_review(guarded, legacy)
    with guarded.expect_response(is_scenario_read) as info:
        held[0].continue_()
    assert info.value.status == 200 and "history" in info.value.json()
    info.value.finished()
    wait(guarded, 150)
    expect_review(guarded, legacy)
    expect_no_plot(guarded)  # the late history is ignored
    guarded.unroute(f"**/groups/1/scenarios/{first['scenarioId']}")
    held = hold(guarded, first["scenarioId"])
    select_control(guarded, "#scenario-select", str(first["scenarioId"]))
    with guarded.expect_response(demo_origin + "/groups/2/portfolio/history"):
        select_control(guarded, "#group", "2")
    with guarded.expect_response(is_scenario_read) as info:
        held[0].continue_()
    assert info.value.status == 200
    info.value.finished()
    wait(guarded, 150)
    expect_no_plot(guarded)
    expect(guarded.locator("#scenario-view")).to_be_hidden()
    guarded.unroute(f"**/groups/1/scenarios/{first['scenarioId']}")
    assert_no_token_leak(guarded, tokens)
    guarded.close()

    # Legacy READY stays commit-eligible: no new restriction.
    approve_proposal(demo_origin, pid)
    status, _ = request_json(demo_origin, f"/groups/1/proposals/{pid}/commit", "g1-member",
                             {"scenarioId": legacy_id, "expectedVersion": 0}, key="hc-06")
    assert status == 201
    assert portfolio_rows(fresh_db, 1)["version"] == 1
    assert_no_token_leak(page, tokens)
    evidence["console"] = [t for t in evidence["console"] if not PLANNED.search(t)]
    assert_clean_evidence(evidence, demo_origin, aborted=set(evidence["failed"]))
    assert set(evidence["failed"]) <= {demo_origin + f"/groups/1/scenarios/{first['scenarioId']}"}


@pytest.mark.browser
def test_history_keyboard_order_and_narrow_layout(
    page, demo_origin, fresh_db, evidence, tmp_path,
):
    tokens = demo_tokens(page, demo_origin)
    open_page(page, demo_origin)
    body = analyzed(page, fresh_db, side="BUY", security="B")
    points = body["history"]["points"]

    # HC-07: keyboard order through the history controls.
    page.locator("#history-metrics [data-metric=risk]").focus()
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "history-date"
    page.keyboard.press("PageDown")  # any key movement stays on a saved date
    value = int(page.locator("#history-date").input_value())
    expect_inspected(page, points, value)
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.closest('details').id") == "history-method"
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.closest('details').id") == "history-table-disclosure"
    page.keyboard.press("Enter")
    expect(page.locator("#history-table-disclosure")).to_have_attribute("open", "")
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.closest('details').id") == (
        "scenario-provenance")

    # HC-07 (narrow): the inspector and both charts stack inside 390 px.
    page.set_viewport_size({"width": 390, "height": 844})
    field = page.locator("#history .inspector .field").bounding_box()
    out = page.locator("#history-readout").bounding_box()
    assert out["y"] >= field["y"] + field["height"] - 1
    for button, chart in (("Growth index", "#growth-chart"), ("Rolling volatility", "#risk-chart")):
        page.get_by_role("button", name=button).click()
        box = page.locator(chart).bounding_box()
        assert 0 <= box["x"] < box["x"] + box["width"] <= 390
    expect(page.locator("#growth-chart")).to_be_hidden()
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    for selector in ("#history-date", "#history-readout", "#history .table-scroll", "#history-table-disclosure"):
        box = page.locator(selector).bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 390, selector
    expect_charts(page, body, inspected=value)  # resizing changes no value or domain
    page.focus("#history-date")
    page.keyboard.press("Home")
    expect_inspected(page, points, 0)
    page.screenshot(path=tmp_path / "history-narrow-review.png", full_page=True)
    page.locator("#history").screenshot(path=tmp_path / "history-narrow-charts.png")
    assert_no_token_leak(page, tokens)
    assert_clean_evidence(evidence, demo_origin)


EXECUTED_ROWS = {
    **{row: test_buy_b_charts_inspector_and_table_show_the_saved_history
       for row in ("HC-01", "HC-02", "HC-03", "HC-04")},
    "HC-05": test_buy_a_and_sell_a_histories_switch_without_stale_plots,
    "HC-06": test_legacy_invalid_inaccessible_and_late_reads_clear_the_plots,
    "HC-07": test_history_keyboard_order_and_narrow_layout,
}
