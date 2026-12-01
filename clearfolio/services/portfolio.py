"""Portfolio reads with current membership authorization (Ch. 8 p7)."""

from decimal import Decimal

from clearfolio.db.errors import DatabaseUnavailable
from clearfolio.db.portfolio import load_portfolio, membership_role, read_group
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
