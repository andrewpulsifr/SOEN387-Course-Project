"""Optional metric metadata through both consumer generations (CP-11/CP-32)."""

from copy import deepcopy

import psycopg
from psycopg.types.json import Jsonb
import pytest
from playwright.sync_api import expect

from consumer_readers import milestone_read
from contract import validate_response
from demo_browser import click_control, fill_control
from live_server import live_server, request_json
from test_browser_analysis import cells, is_scenario_read, open_page
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client, draft  # noqa: F401
from test_scenarios import ready


METRIC_UNITS = {
    "totalValueCad": {"unit": "CAD", "period": "valuation-date"},
    "cashCad": {"unit": "CAD", "period": "valuation-date"},
    "cashWeight": {"unit": "fraction", "period": "valuation-date"},
    "meanDailyReturn": {"unit": "decimal", "period": "daily"},
    "volatility": {"unit": "decimal", "period": "daily"},
}


def test_old_reader_accepts_real_metric_additions_and_contract_allows_omission(client, portfolio_db):
    accepted, saved = ready(client, draft(client).json["proposalId"])
    with live_server(portfolio_db, analysis=False) as origin:
        status, body = request_json(origin, accepted["statusUrl"], "g1-member")
    assert status == 200 and body == saved
    validate_response("get", "/groups/{g}/scenarios/{s}", 200, body)
    legacy = deepcopy(body)
    for side in ("current", "proposed"):
        assert legacy[side].pop("metricUnits") == METRIC_UNITS
    assert milestone_read(body) == milestone_read(legacy)
    validate_response("get", "/groups/{g}/scenarios/{s}", 200, legacy)
    # Independent pre-addition oracle values remain unchanged.
    assert body["current"]["cashCad"] == "100.00"
    assert body["current"]["meanDailyReturn"] == pytest.approx(1 / 440, rel=0, abs=1e-12)


@pytest.mark.browser
@pytest.mark.parametrize("metadata", ["present", "absent", "unknown", "mixed"])
def test_workspace_metric_labels_and_formatting_fallback(page, client, portfolio_db, metadata):
    accepted, body = ready(client, draft(client).json["proposalId"])
    for side in ("current", "proposed"):
        if metadata == "absent":
            body[side].pop("metricUnits", None)
        elif metadata == "unknown":
            body[side]["metricUnits"] = {
                key: {"unit": "future-unit", "period": "future-period"} for key in METRIC_UNITS}
        else:
            body[side]["metricUnits"] = deepcopy(METRIC_UNITS)
    if metadata == "mixed":
        # Each side and each metric must use its own metadata/fallback.
        body["proposed"]["metricUnits"]["cashCad"]["period"] = "future-period"
        body["current"]["metricUnits"]["volatility"]["period"] = "valuation-date"
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE scenarios SET results = %s WHERE id = %s",
                     (Jsonb({k: v for k, v in body.items() if k != "scenarioId"}), accepted["scenarioId"]))
    with live_server(portfolio_db, config={"DEMO_MODE": True}, analysis=False) as origin:
        open_page(page, origin)
        fill_control(page, "#open-id", str(body["proposalId"]))
        with page.expect_response(is_scenario_read):
            click_control(page, "#open-proposal")
        expect(page.locator("#scenario-view")).to_be_visible()
        rows = cells(page, "compare-body")
        cash = "Cash (CAD at valuation date)" if metadata == "present" else "Cash (CAD)"
        if metadata == "mixed":
            cash = "Cash (Current: CAD at valuation date; Proposed: CAD)"
        assert rows[0][0] == cash
        assert rows[1][0] == ("Total value (CAD at valuation date)" if metadata in {"present", "mixed"}
                              else "Total value (CAD)")
        assert rows[2][0] == "Mean daily return (daily decimal)"
        volatility = "Volatility (daily decimal, sample, full window)"
        if metadata == "mixed":
            volatility = ("Volatility (Current: decimal at valuation date; Proposed: daily decimal, "
                          "sample, full window)")
        assert rows[3][0] == volatility
        for row, metric in zip(rows, ("cashCad", "totalValueCad", "meanDailyReturn", "volatility")):
            values = [body[side][metric] for side in ("current", "proposed")]
            assert row[1] == [str(value) for value in values]
            assert row[2] == [value if isinstance(value, str) else f"{value:.6f}" for value in values]
        if metadata in {"present", "mixed"}:
            expect(page.locator("#provenance-list")).to_contain_text("Cash weight: fraction at valuation date")
        # The accepted E-prime fallback keeps existing formatters, including percentages.
        assert cells(page, "current-holdings-body")[-2][2][-1] == "50.00 %"
        assert "failure" not in body
