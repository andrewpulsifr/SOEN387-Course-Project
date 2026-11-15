"""Pure daily risk calculations checked against the independent oracle (#9)."""

from dataclasses import replace
import math
from pathlib import Path
import subprocess
import sys

import pytest

from clearfolio.fixture import load_fixture
from clearfolio.risk import calculate_risk


@pytest.mark.dod6
@pytest.mark.parametrize("cash_cents, holdings, weights, cash_weight, mean, volatility", [
    (10000, {"A": 1}, {"A": 0.5, "B": 0.0, "C": 0.0}, 0.5,
     0.00227272727272727, 0.0481300416630992),
    (0, {"A": 1, "B": 1}, {"A": 0.5, "B": 0.5, "C": 0.0}, 0.0,
     0.00505050505050505, 0.00509312610191526),
], ids=["current", "proposed"])
def test_risk_matches_literal_oracle(cash_cents, holdings, weights, cash_weight,
                                    mean, volatility):
    # Expected numbers are copied from docs/risk-fixture-oracle.md, not derived
    # with production helpers. C is present with zero weight in both views.
    result = calculate_risk(cash_cents, holdings, load_fixture())
    assert result.weights == weights
    assert result.cash_weight == cash_weight
    assert math.isfinite(result.mean_daily_return)
    assert math.isfinite(result.volatility)
    assert result.mean_daily_return == pytest.approx(mean, abs=1e-12, rel=0)
    assert result.volatility == pytest.approx(volatility, abs=1e-12, rel=0)


def test_zero_total_value_has_a_clear_domain_error():
    with pytest.raises(ValueError, match="Portfolio total value must be positive"):
        calculate_risk(0, {}, load_fixture())


@pytest.mark.dod6
@pytest.mark.parametrize("cash_cents, holdings, weights, cash_weight", [
    (0, {"C": 1}, {"A": 0.0, "B": 0.0, "C": 1.0}, 0.0),
    (10000, {}, {"A": 0.0, "B": 0.0, "C": 0.0}, 1.0),
])
def test_zero_return_assets_have_zero_risk(cash_cents, holdings, weights, cash_weight):
    result = calculate_risk(cash_cents, holdings, load_fixture())
    assert result.weights == weights
    assert result.cash_weight == cash_weight
    assert result.mean_daily_return == 0.0
    assert result.volatility == 0.0


@pytest.mark.dod6
@pytest.mark.parametrize("cash_cents, holdings", [
    (10000, {"A": 1}), (0, {"A": 1, "B": 1}),
])
def test_unheld_c_does_not_change_ab_risk(cash_cents, holdings):
    fixture = load_fixture()
    without_c = replace(fixture, prices_cents={
        security: prices for security, prices in fixture.prices_cents.items()
        if security != "C"
    })
    actual = calculate_risk(cash_cents, holdings, fixture)
    baseline = calculate_risk(cash_cents, holdings, without_c)
    assert actual.mean_daily_return == baseline.mean_daily_return
    assert actual.volatility == baseline.volatility
    assert actual.cash_weight == baseline.cash_weight
    assert actual.weights["C"] == 0.0


def test_risk_imports_without_flask_or_database_driver():
    result = subprocess.run(
        [sys.executable, "-c", """
import sys
import clearfolio.risk
for name in sys.modules:
    assert not name.startswith(('flask', 'psycopg', 'clearfolio.db')), name
"""],
        cwd=Path(__file__).resolve().parent.parent,
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
