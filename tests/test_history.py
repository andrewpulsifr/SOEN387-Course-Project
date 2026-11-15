"""Historical Current/Proposed comparison: fixture and pure maths (ticket #23).

Course: Ch. 5 §§5.3-5.5 (`<Ref>/chapter5/domain.py`): calculations stay in a
pure module with no HTTP or database imports, and are tested on their own.
Extended here: one fixed-weight daily-return sequence feeds both the summary
statistics and the new growth index and rolling volatility.

Every expected value below is a literal copied from ticket #23 (derived there
with rational arithmetic and high-precision square roots), never computed with
the production code under test.
"""

from datetime import date, timedelta
import hashlib
import json
import math
from pathlib import Path

import pytest

from clearfolio import fixture as fixtures
from clearfolio.fixture import load_fixture, select_fixture
from clearfolio.risk import calculate_risk, growth_index, rolling_volatility

PACKAGED = Path(fixtures.__file__).with_name("fixtures")
DEMO_SHA256 = "e8a7f97ef39b71c33e99ce2e2507a89ca3de5afad4563badca0a890880b1eef6"
TOL = 1e-12

# The ticket's normative table, verbatim: date, A CAD, B CAD, C CAD.
DEMO_TABLE = """
2026-09-01 96.63 96.56 10.00
2026-09-02 96.40 96.78 10.00
2026-09-03 96.94 95.66 10.00
2026-09-04 97.34 96.01 10.00
2026-09-05 97.73 95.72 10.00
2026-09-06 97.74 95.55 10.00
2026-09-07 97.85 96.19 10.00
2026-09-08 97.26 97.60 10.00
2026-09-09 96.89 96.67 10.00
2026-09-10 97.07 96.36 10.00
2026-09-11 95.75 96.99 10.00
2026-09-12 95.31 97.25 10.00
2026-09-13 92.33 98.37 10.00
2026-09-14 93.50 98.54 10.00
2026-09-15 92.92 98.68 10.00
2026-09-16 93.32 98.78 10.00
2026-09-17 93.78 98.15 10.00
2026-09-18 92.67 97.46 10.00
2026-09-19 88.44 98.53 10.00
2026-09-20 87.82 98.86 10.00
2026-09-21 88.73 98.52 10.00
2026-09-22 93.93 97.89 10.00
2026-09-23 96.07 97.33 10.00
2026-09-24 97.79 96.81 10.00
2026-09-25 92.75 99.09 10.00
2026-09-26 92.37 98.55 10.00
2026-09-27 91.51 98.91 10.00
2026-09-28 88.46 100.34 10.00
2026-09-29 88.02 101.80 10.00
2026-09-30 92.74 100.25 10.00
2026-10-01 91.23 101.23 10.00
2026-10-02 92.98 101.71 10.00
2026-10-03 92.00 101.91 10.00
2026-10-04 87.14 104.92 10.00
2026-10-05 88.92 104.24 10.00
2026-10-06 88.29 104.20 10.00
2026-10-07 89.97 104.11 10.00
2026-10-08 88.82 104.58 10.00
2026-10-09 88.70 105.40 10.00
2026-10-10 90.21 103.81 10.00
2026-10-11 90.89 103.96 10.00
2026-10-12 90.70 104.02 10.00
2026-10-13 89.62 104.20 10.00
2026-10-14 90.23 104.22 10.00
2026-10-15 93.96 102.35 10.00
2026-10-16 93.63 103.20 10.00
2026-10-17 93.10 103.33 10.00
2026-10-18 94.48 101.31 10.00
2026-10-19 96.11 101.45 10.00
2026-10-20 95.15 101.47 10.00
2026-10-21 94.82 101.51 10.00
2026-10-22 95.80 99.99 10.00
2026-10-23 95.15 99.41 10.00
2026-10-24 96.65 97.99 10.00
2026-10-25 96.92 98.57 10.00
2026-10-26 99.27 97.38 10.00
2026-10-27 99.39 96.95 10.00
2026-10-28 99.55 98.24 10.00
2026-10-29 100.45 97.90 10.00
2026-10-30 102.06 98.57 10.00
2026-10-31 100.00 100.00 10.00
"""

# Seeded group 1 is CAD100 cash and A1 (CAD200 at A100/B100/C10).
ALLOCATIONS = {
    "current": (10000, {"A": 1}),
    "buy-1-b": (0, {"A": 1, "B": 1}),
    "buy-1-a": (0, {"A": 2}),
    "sell-1-a": (20000, {}),
}
# final index, mean daily return, full-window volatility, last-20 volatility
EXPECTED = {
    "current": (102.03675505890406504774, 0.00038639951380095093820748,
                0.010113493402141265753738, 0.0071130860785114424615924),
    "buy-1-b": (104.12526543335814410642, 0.00070111497467357772764389,
                0.0074432226491648297692489, 0.0054607465988065103163374),
    "buy-1-a": (103.48752975266480389113, 0.00077279902760190187641496,
                0.020226986804282531507476, 0.014226172157022884923185),
    "sell-1-a": (100.0, 0.0, 0.0, 0.0),
}


def demo():
    return select_fixture("prices-demo-v2")


def table_rows():
    return [line.split() for line in DEMO_TABLE.strip().splitlines()]


# ---------- fixture packaging and selection ----------

def test_packaged_demo_fixture_is_the_reviewed_canonical_file():
    data = (PACKAGED / "prices-demo-v2.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == DEMO_SHA256


def test_packaged_demo_fixture_matches_the_ticket_table_exactly():
    data = json.loads((PACKAGED / "prices-demo-v2.json").read_text(encoding="utf-8"))
    assert data["version"] == "prices-demo-v2"
    assert data["currency"] == "CAD"
    assert sorted(data["securities"]) == ["A", "B", "C"]
    for column, security in enumerate("ABC", start=1):
        assert [(row["date"], row["priceCad"]) for row in data["securities"][security]] == [
            (row[0], row[column]) for row in table_rows()
        ]


def test_demo_fixture_loads_with_the_original_shape_rules():
    fixture = demo()
    assert fixture.version == "prices-demo-v2"
    assert len(fixture.dates) == 61
    assert fixture.dates[0] == date(2026, 9, 1) and fixture.dates[-1] == date(2026, 10, 31)
    assert {s: fixture.valuation_price_cents(s) for s in "ABC"} == {"A": 10000, "B": 10000, "C": 1000}


def test_original_fixture_stays_the_default():
    assert select_fixture("prices-v1") == load_fixture()
    assert load_fixture().version == "prices-v1"


@pytest.mark.parametrize("name", ["prices-v2", "", None, "../prices-v1", "PRICES-V1"])
def test_unsupported_fixture_selection_fails_clearly(name):
    with pytest.raises(ValueError, match="Unsupported price fixture"):
        select_fixture(name)


# ---------- pure history maths ----------

@pytest.mark.dod6
@pytest.mark.parametrize("allocation", list(ALLOCATIONS))
def test_history_matches_independent_expectations(allocation):
    cash, holdings = ALLOCATIONS[allocation]
    final_index, mean, volatility, last_rolling = EXPECTED[allocation]
    metrics = calculate_risk(cash, holdings, demo())
    growth = growth_index(metrics.daily_returns)
    rolling = rolling_volatility(metrics.daily_returns)

    assert len(metrics.daily_returns) == 60
    assert len(growth) == len(rolling) == 61
    assert growth[0] == 100
    assert growth[-1] == pytest.approx(final_index, rel=0, abs=TOL)
    assert metrics.mean_daily_return == pytest.approx(mean, rel=0, abs=TOL)
    assert metrics.volatility == pytest.approx(volatility, rel=0, abs=TOL)
    assert rolling[-1] == pytest.approx(last_rolling, rel=0, abs=TOL)
    # The last rolling value is a 20-return window, not the full-window figure.
    if allocation != "sell-1-a":
        assert abs(rolling[-1] - metrics.volatility) > 1e-4
    for value in growth:
        assert math.isfinite(value) and value > 0
    assert all(math.isfinite(value) and value >= 0 for value in rolling[20:])


@pytest.mark.parametrize("allocation", list(ALLOCATIONS))
def test_rolling_warm_up_is_null_and_then_41_defined(allocation):
    cash, holdings = ALLOCATIONS[allocation]
    rolling = rolling_volatility(calculate_risk(cash, holdings, demo()).daily_returns)
    dates = [date(2026, 9, 1) + timedelta(days=i) for i in range(61)]
    # Null at the initial price date and the first 19 return dates (to Sept 20).
    assert rolling[:20] == (None,) * 20
    assert dates[19] == date(2026, 9, 20)
    # First defined on Sept 21; 41 defined values to Oct 31.
    assert dates[20] == date(2026, 9, 21)
    assert sum(value is not None for value in rolling) == 41


def test_all_cash_keeps_genuine_zeros_not_gaps():
    metrics = calculate_risk(20000, {}, demo())
    assert metrics.daily_returns == (0.0,) * 60
    assert growth_index(metrics.daily_returns) == (100,) + (100.0,) * 60
    assert rolling_volatility(metrics.daily_returns) == (None,) * 20 + (0.0,) * 41


def test_buy_1_a_doubles_mean_and_volatility_but_not_the_index():
    current = calculate_risk(10000, {"A": 1}, demo())
    doubled = calculate_risk(0, {"A": 2}, demo())
    assert doubled.mean_daily_return == pytest.approx(2 * current.mean_daily_return, rel=0, abs=TOL)
    assert doubled.volatility == pytest.approx(2 * current.volatility, rel=0, abs=TOL)
    assert rolling_volatility(doubled.daily_returns)[-1] == pytest.approx(
        2 * rolling_volatility(current.daily_returns)[-1], rel=0, abs=TOL)
    assert growth_index(doubled.daily_returns)[-1] != pytest.approx(
        2 * growth_index(current.daily_returns)[-1] - 100, abs=1e-6)


def test_current_beats_buy_1_b_on_25_return_dates():
    current = calculate_risk(10000, {"A": 1}, demo()).daily_returns
    proposed = calculate_risk(0, {"A": 1, "B": 1}, demo()).daily_returns
    assert sum(c > p for c, p in zip(current, proposed)) == 25


def test_growth_and_rolling_follow_their_definitions_on_a_tiny_sequence():
    # Worked example: returns +10%, -10%; window 2 means denominator 1.
    assert growth_index((0.1, -0.1)) == pytest.approx((100, 110, 99), rel=0, abs=TOL)
    rolling = rolling_volatility((0.1, -0.1, 0.1), window=2)
    assert rolling[:2] == (None, None)
    assert rolling[2:] == pytest.approx((math.sqrt(0.02), math.sqrt(0.02)), rel=0, abs=TOL)
