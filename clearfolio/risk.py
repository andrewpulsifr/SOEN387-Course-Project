"""Pure fixed-weight historical risk (Ch. 5; proposal section 9).

Results are daily decimal observations, using the fixture's 60 aligned returns.
Cash stays in valuation-date total value and has zero return and variance.

One fixed-weight daily-return sequence feeds every statistic: the summary mean
and volatility, and the history's growth index and rolling volatility. Applying
the same weights every day means hypothetical daily rebalancing of fractional
analytical positions with no costs (ticket #23).
"""

from dataclasses import dataclass
from math import fsum, isfinite, sqrt

from clearfolio.fixture import PriceFixture

GROWTH_BASE = 100
ROLLING_WINDOW = 20


@dataclass(frozen=True)
class RiskMetrics:
    weights: dict[str, float]
    cash_weight: float
    mean_daily_return: float
    volatility: float
    daily_returns: tuple[float, ...]


def calculate_risk(cash_cents: int, holdings: dict[str, int], fixture: PriceFixture):
    """Calculate one current or proposed view from already feasible holdings.

    Inputs use integer cash cents and share quantities, as in the trade rules.
    Security weights include every fixture security, with zero for unheld ones.
    The fixture has 61 prices; weights stay fixed at its final valuation date.
    Raises ValueError("Portfolio total value must be positive") for zero value.
    """
    values = {
        security: quantity * fixture.valuation_price_cents(security)
        for security, quantity in holdings.items()
    }
    total_value = cash_cents + sum(values.values())
    if total_value == 0:
        raise ValueError("Portfolio total value must be positive")
    weights = {
        security: values.get(security, 0) / total_value
        for security in fixture.prices_cents
    }
    count = len(fixture.dates) - 1
    returns = tuple(
        fsum(
            weights[security] * (prices[t + 1] - prices[t]) / prices[t]
            for security, prices in fixture.prices_cents.items()
        )
        for t in range(count)
    )
    mean = fsum(returns) / count
    return RiskMetrics(weights, cash_cents / total_value, mean,
                       _sample_std(returns, mean), returns)


def growth_index(returns, base=GROWTH_BASE):
    """Index at each price date: base on the first, then chained daily returns."""
    index = [base]
    for value in returns:
        index.append(index[-1] * (1 + value))
    if not all(isfinite(value) and value > 0 for value in index):
        raise ValueError("Growth index must stay finite and positive")
    return tuple(index)


def rolling_volatility(returns, window=ROLLING_WINDOW):
    """Sample volatility of exactly `window` trailing returns, per price date.

    Aligned with growth_index: position 0 is the first price date. Positions
    without `window` returns yet are None (unavailable, never zero).
    """
    values = [None] * min(window, len(returns) + 1)
    for end in range(window, len(returns) + 1):
        sample = returns[end - window:end]
        values.append(_sample_std(sample, fsum(sample) / window))
    return tuple(values)


def _sample_std(values, mean):
    """Sample standard deviation (degrees-of-freedom adjustment 1)."""
    return sqrt(fsum((value - mean) ** 2 for value in values) / (len(values) - 1))
