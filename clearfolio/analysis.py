"""Pure analysis rules for a request-time snapshot (ADR-0009)."""

from datetime import date

from clearfolio import risk
from clearfolio.domain import Trade, apply_trade
from clearfolio.fixture import PriceFixture, price_to_cents


class AnalysisInvalid(ValueError):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def failure_details(reason, *, unresolved_capture=False):
    """Member-facing guidance excludes provider protocol and billing internals."""
    if unresolved_capture:
        code, message, action = "ANALYSIS_REQUIRES_SUPPORT", "Analysis needs support review.", "NONE"
    elif reason in {"INVALID_PROVIDER_DATA", "MISALIGNED_DATES", "VALUATION_PRICE_MISMATCH"}:
        code, message, action = "PRICE_DATA_INVALID", "Prices could not be validated.", "NONE"
    elif reason == "PROPOSAL_ALREADY_COMMITTED":
        code, message, action = reason, "This proposal has already been committed.", "NONE"
    elif reason == "PROVIDER_DECLINED":
        code, message, action = "PRICES_TEMPORARILY_UNAVAILABLE", "Prices are temporarily unavailable.", "REQUEST_LATER"
    else:
        code, message, action = "PROVIDER_UNAVAILABLE", "Analysis could not complete.", "REQUEST_NEW_SCENARIO"
    return {"code": code, "message": message, "recommendedAction": action}


def validate_aligned(body, inputs):
    """Require the saved 61 dates and valuation prices for every used security.

    The adapter has already parsed the wire types. No intersection, sorting,
    padding or date inference can silently repair the provider's history.
    """
    expected = inputs["expectedDates"]
    metadata = inputs["metadata"]
    if (len(expected) != 61 or body["version"] != metadata["fixtureVersion"]
            or expected[-1] != metadata["valuationDate"]):
        raise AnalysisInvalid("MISALIGNED_DATES")
    prices = {}
    for security, valuation_price in inputs["valuationPrices"].items():
        rows = body["securities"].get(security, [])
        dates = [row["date"] for row in rows]
        if dates != expected or any(a >= b for a, b in zip(dates, dates[1:])):
            raise AnalysisInvalid("MISALIGNED_DATES")
        cents = tuple(price_to_cents(row["priceCad"]) for row in rows)
        if cents[-1] != valuation_price:
            raise AnalysisInvalid("VALUATION_PRICE_MISMATCH")
        prices[security] = cents
    return PriceFixture(body["version"], tuple(date.fromisoformat(day) for day in expected), prices)


def calculate(inputs, fixture):
    """Compute once from saved inputs; use this value unchanged on recovery."""
    cash, holdings = inputs["cashCents"], inputs["holdings"]
    trade = Trade(inputs["side"], inputs["securityId"], inputs["quantity"])
    new_cash, new_holdings = apply_trade(cash, holdings, trade, fixture)
    current = risk.calculate_risk(cash, holdings, fixture)
    proposed = risk.calculate_risk(new_cash, new_holdings, fixture)
    return {**inputs["metadata"], "status": "READY",
            "current": _portfolio_view(cash, holdings, current, fixture),
            "proposed": _portfolio_view(new_cash, new_holdings, proposed, fixture),
            "history": _history(fixture, current, proposed)}


def _money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def _history(fixture, current, proposed):
    """Paired growth and rolling volatility per price date (contract ScenarioHistory)."""
    series = {view: (risk.growth_index(metrics.daily_returns),
                     risk.rolling_volatility(metrics.daily_returns))
              for view, metrics in (("current", current), ("proposed", proposed))}
    return {
        "methodVersion": "fixed-weight-daily-rebalanced-v1",
        "weighting": "fixed valuation-date weights", "rebalancing": "daily",
        "positions": "fractional analytical", "costs": "none",
        "growthBase": risk.GROWTH_BASE, "growthUnits": "growth index",
        "volatilityUnits": "daily decimal", "rollingWindow": risk.ROLLING_WINDOW,
        "degreesOfFreedomAdjustment": 1,
        "points": [{"date": day.isoformat(),
                    **{view: {"growthIndex": growth[i], "rollingVolatility": rolling[i]}
                       for view, (growth, rolling) in series.items()}}
                   for i, day in enumerate(fixture.dates)],
    }


def _portfolio_view(cash, holdings, metrics, fixture):
    values = {security: quantity * fixture.valuation_price_cents(security)
              for security, quantity in holdings.items()}
    return {
        "totalValueCad": _money(cash + sum(values.values())), "cashCad": _money(cash),
        "cashWeight": metrics.cash_weight,
        "holdings": [{"securityId": security, "quantity": holdings[security],
                      "valueCad": _money(values[security]), "weight": metrics.weights[security]}
                     for security in sorted(holdings)],
        "meanDailyReturn": metrics.mean_daily_return, "volatility": metrics.volatility,
        "metricUnits": {
            "totalValueCad": {"unit": "CAD", "period": "valuation-date"},
            "cashCad": {"unit": "CAD", "period": "valuation-date"},
            "cashWeight": {"unit": "fraction", "period": "valuation-date"},
            "meanDailyReturn": {"unit": "decimal", "period": "daily"},
            "volatility": {"unit": "decimal", "period": "daily"},
        },
    }


