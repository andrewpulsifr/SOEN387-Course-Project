"""Ch. 5 domain rules, independent of HTTP and persistence (ticket #8)."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from clearfolio.domain import (
    InfeasibleTrade, Trade, TradeOutcome, apply_trade, feasibility, trade_amount_cents,
)
from clearfolio.fixture import DEFAULT_FIXTURE, load_fixture, price_to_cents


@pytest.fixture
def prices():
    return load_fixture()


@pytest.mark.dod6
def test_fixture_matches_the_independent_oracle(prices):
    assert prices.version == "prices-v1"
    assert len(prices.dates) == 61
    assert list(prices.dates) == sorted(set(prices.dates))
    assert prices.valuation_date == prices.dates[-1]
    assert prices.prices_cents == {
        "A": tuple(10000 if i % 2 == 0 else 11000 for i in range(61)),
        "B": tuple(10000 if i % 2 == 0 else 9000 for i in range(61)),
        "C": (1000,) * 61,
    }


@pytest.mark.parametrize("defect", ["count", "alignment", "float", "decimal"])
def test_loader_rejects_bad_fixture(tmp_path, defect):
    data = json.loads(DEFAULT_FIXTURE.read_text())
    rows = data["securities"]["B"]
    if defect == "count":
        rows.pop()
    elif defect == "alignment":
        rows[0]["date"] = "2026-08-31"
    elif defect == "float":
        rows[0]["priceCad"] = 100.0
    else:
        rows[0]["priceCad"] = "not-a-price"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        load_fixture(path)


@pytest.mark.parametrize("price, cents", [("10.00", 1000), ("0.29", 29), ("100", 10000)])
def test_money_is_exact_integer_cents(price, cents):
    actual = price_to_cents(price)
    assert actual == cents
    assert type(actual) is int


@pytest.mark.parametrize("price", [10.0, 10, "NaN", "Infinity", "0", "-1.00", "0.001"])
def test_invalid_or_fractional_cent_prices_are_rejected(price):
    with pytest.raises(ValueError):
        price_to_cents(price)


def test_trade_amount_uses_valuation_date_price(prices):
    assert trade_amount_cents(Trade("BUY", "C", 8), prices) == 8000
    assert trade_amount_cents(Trade("BUY", "B", 1), prices) == 10000
    assert trade_amount_cents(Trade("SELL", "A", 1), prices) == 10000


@pytest.mark.parametrize("side, security, quantity, expected", [
    ("BUY", "B", 1, TradeOutcome.OK),
    ("BUY", "B", 2, TradeOutcome.INSUFFICIENT_CASH),
    ("SELL", "A", 2, TradeOutcome.INSUFFICIENT_SHARES),
    ("SELL", "A", 1, TradeOutcome.OK),
    ("SELL", "B", 1, TradeOutcome.INSUFFICIENT_SHARES),
])
def test_group_one_feasibility(prices, side, security, quantity, expected):
    assert feasibility(10000, {"A": 1}, Trade(side, security, quantity), prices) is expected


@pytest.mark.parametrize("quantity", [0, -1, 1.5, 1.0, "1", True, None])
def test_domain_rejects_nonpositive_or_noninteger_quantities(quantity):
    with pytest.raises(ValueError):
        Trade("BUY", "C", quantity)


def test_unknown_side_and_security_are_invalid(prices):
    with pytest.raises(ValueError):
        Trade("HOLD", "A", 1)
    with pytest.raises(ValueError):
        trade_amount_cents(Trade("BUY", "unknown", 1), prices)


@pytest.mark.parametrize("side, security, quantity, expected", [
    ("BUY", "B", 1, (0, {"A": 1, "B": 1})),
    ("BUY", "A", 1, (0, {"A": 2})),
    ("BUY", "C", 8, (2000, {"A": 1, "C": 8})),
    ("SELL", "A", 1, (20000, {})),
])
def test_applying_a_trade_returns_new_state(prices, side, security, quantity, expected):
    holdings = {"A": 1}
    assert apply_trade(10000, holdings, Trade(side, security, quantity), prices) == expected
    assert holdings == {"A": 1}


@pytest.mark.parametrize("side, security, outcome", [
    ("BUY", "B", TradeOutcome.INSUFFICIENT_CASH),
    ("SELL", "A", TradeOutcome.INSUFFICIENT_SHARES),
])
def test_applying_infeasible_trade_cannot_overdraw(prices, side, security, outcome):
    holdings = {"A": 1}
    with pytest.raises(InfeasibleTrade) as error:
        apply_trade(10000, holdings, Trade(side, security, 2), prices)
    assert error.value.outcome is outcome
    assert holdings == {"A": 1}


def test_pure_modules_import_without_flask_or_database_driver():
    result = subprocess.run(
        [sys.executable, "-c", """
import sys
import clearfolio.domain
import clearfolio.fixture
for name in sys.modules:
    assert not name.startswith(('flask', 'psycopg', 'clearfolio.db')), name
"""],
        cwd=Path(__file__).resolve().parent.parent,
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
