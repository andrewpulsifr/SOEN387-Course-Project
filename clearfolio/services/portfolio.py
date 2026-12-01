"""Portfolio reads with current membership authorization (Ch. 8 p7)."""

from decimal import Decimal

from clearfolio.analysis import history_series
from clearfolio.db.errors import DatabaseUnavailable
from clearfolio.db.portfolio import load_portfolio, membership_role, read_group
from clearfolio.risk import calculate_risk
from clearfolio.services.errors import NotFound, ServiceUnavailable


def read_portfolio(conninfo, group_id, subject):
    """Allow Writers (including legacy role aliases); hide all other subjects."""
    try:
        with read_group(conninfo) as conn:
            if membership_role(conn, group_id, subject) not in {"member", "approver", "write"}:
                raise NotFound()
            portfolio = load_portfolio(conn, group_id)
            if portfolio is None:
                raise NotFound()
            cash_cents, version, holdings = portfolio
            return {
                "groupId": group_id,
                "cashCad": format(Decimal(cash_cents) / 100, ".2f"),
                "version": version,
                "holdings": [{"securityId": security, "quantity": quantity}
                             for security, quantity in holdings],
            }
    except DatabaseUnavailable:
        raise ServiceUnavailable() from None


def read_history(conninfo, group_id, subject, fixture):
    """Analyze the exact authorized snapshot, without jobs, provider I/O or writes.

    All inputs are copied by read_portfolio under one repeatable-read transaction.
    A later trade cannot change that returned allocation while we calculate it.
    """
    snapshot = read_portfolio(conninfo, group_id, subject)
    cash_cents = int(Decimal(snapshot["cashCad"]) * 100)
    holdings = {h["securityId"]: h["quantity"] for h in snapshot["holdings"]}
    provenance = {
        "snapshot": snapshot,
        "fixtureVersion": fixture.version,
        "valuationDate": fixture.valuation_date.isoformat(),
        "dateRange": {"start": fixture.dates[0].isoformat(),
                      "end": fixture.dates[-1].isoformat()},
        "observationCount": len(fixture.dates) - 1,
    }
    if cash_cents == 0 and not holdings:
        # A valid empty snapshot has no allocation weights. Keep it readable
        # without inventing growth/risk values or changing the pure risk rule.
        return {**provenance, "history": None, "unavailableReason": "ZERO_PORTFOLIO_VALUE"}
    metrics = calculate_risk(cash_cents, holdings, fixture)
    return {**provenance, "history": history_series(fixture, portfolio=metrics)}
