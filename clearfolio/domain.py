"""Pure long-only trade rules (Ch. 5 domain model, accepted design section 5)."""

from dataclasses import dataclass
from enum import Enum

from clearfolio.fixture import PriceFixture


class TradeOutcome(Enum):
    OK = "OK"
    INSUFFICIENT_CASH = "INSUFFICIENT_CASH"
    INSUFFICIENT_SHARES = "INSUFFICIENT_SHARES"


class InfeasibleTrade(ValueError):
    def __init__(self, outcome):
        self.outcome = outcome
        super().__init__(outcome.value)


@dataclass(frozen=True)
class Trade:
    side: str
    security_id: str
    quantity: int

    def __post_init__(self):
        if type(self.quantity) is not int or self.quantity < 1:
            raise ValueError("Quantity must be a positive whole number")
        if self.side not in ("BUY", "SELL"):
            raise ValueError("Side must be BUY or SELL")
        if not isinstance(self.security_id, str) or not self.security_id:
            raise ValueError("Security must be a nonempty identifier")


def trade_amount_cents(trade: Trade, fixture: PriceFixture):
    """Positive cost or credit at the final aligned fixture date."""
    return trade.quantity * fixture.valuation_price_cents(trade.security_id)


def feasibility(cash_cents, holdings, trade: Trade, fixture: PriceFixture):
    """Return a protocol-free outcome for an existing portfolio state."""
    amount = trade_amount_cents(trade, fixture)
    if trade.side == "BUY" and amount > cash_cents:
        return TradeOutcome.INSUFFICIENT_CASH
    if trade.side == "SELL" and trade.quantity > holdings.get(trade.security_id, 0):
        return TradeOutcome.INSUFFICIENT_SHARES
    return TradeOutcome.OK


def apply_trade(cash_cents, holdings, trade: Trade, fixture: PriceFixture):
    """Return (new cash cents, new holdings) without changing the input state.

    Infeasible trades raise InfeasibleTrade carrying the same domain outcome.
    Fully sold positions are omitted, matching the positive-holdings invariant.
    """
    outcome = feasibility(cash_cents, holdings, trade, fixture)
    if outcome is not TradeOutcome.OK:
        raise InfeasibleTrade(outcome)
    amount = trade_amount_cents(trade, fixture)
    direction = 1 if trade.side == "BUY" else -1
    new_holdings = dict(holdings)
    quantity = holdings.get(trade.security_id, 0) + direction * trade.quantity
    if quantity:
        new_holdings[trade.security_id] = quantity
    else:
        new_holdings.pop(trade.security_id, None)
    return cash_cents - direction * amount, new_holdings
