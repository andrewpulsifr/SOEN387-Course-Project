"""Pure fixed-weight historical risk (Ch. 5; proposal section 9).

Results are daily decimal observations, using the fixture's 60 aligned returns.
Cash stays in valuation-date total value and has zero return and variance.
"""

from dataclasses import dataclass
from math import fsum, sqrt

from clearfolio.fixture import PriceFixture


@dataclass(frozen=True)
class RiskMetrics:
    weights: dict[str, float]
    cash_weight: float
    mean_daily_return: float
    volatility: float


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
    returns = [
        fsum(
            weights[security] * (prices[t + 1] - prices[t]) / prices[t]
            for security, prices in fixture.prices_cents.items()
        )
        for t in range(count)
    ]
    mean = fsum(returns) / count
    variance = fsum((value - mean) ** 2 for value in returns) / (count - 1)
    return RiskMetrics(weights, cash_cents / total_value, mean, sqrt(variance))
