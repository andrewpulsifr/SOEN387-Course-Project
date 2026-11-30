"""Wire parsing and pure saved-window validation precede every calculation."""

from copy import deepcopy
import json
from pathlib import Path

import pytest

from clearfolio.analysis import AnalysisInvalid, validate_aligned
from clearfolio.integrations.prices import parse_snapshot


def fixture_body():
    return json.loads(Path("price_provider/fixtures/prices-v1.json").read_text())


def inputs():
    body = fixture_body()
    return {"expectedDates": [row["date"] for row in body["securities"]["A"]],
            "valuationPrices": {"A": 10000, "B": 10000},
            "metadata": {"fixtureVersion": "prices-v1", "valuationDate": "2026-10-31"}}


@pytest.mark.parametrize("fault", ["missing", "duplicate", "order", "extra", "interior", "price"])
def test_rejects_dates_and_valuation_even_with_right_count_and_end(fault):
    body = fixture_body()
    rows = body["securities"]["B"]
    if fault == "missing":
        rows.pop(30)
    elif fault == "duplicate":
        rows[30] = deepcopy(rows[29])
    elif fault == "order":
        rows[29], rows[30] = rows[30], rows[29]
    elif fault == "extra":
        rows.insert(30, deepcopy(rows[30]))
    elif fault == "interior":
        # All securities agree, count/end are right, but this is not the saved window.
        for series in body["securities"].values():
            series[30]["date"] = "2026-08-31"
    else:
        rows[-1]["priceCad"] = "100.01"
    with pytest.raises(AnalysisInvalid) as error:
        validate_aligned(body, inputs())
    assert error.value.reason == ("VALUATION_PRICE_MISMATCH" if fault == "price" else "MISALIGNED_DATES")


def test_wire_shape_is_distinct_from_alignment():
    body = {"snapshotKey": "scenario-1", "status": "HELD",
            "expiresAt": "2026-12-01T00:00:00+00:00", "fixture": fixture_body()}
    assert parse_snapshot(body, 1) == body
    body["fixture"]["securities"]["A"][0]["priceCad"] = 1.0
    with pytest.raises(AnalysisInvalid, match="INVALID_PROVIDER_DATA"):
        parse_snapshot(body, 1)
