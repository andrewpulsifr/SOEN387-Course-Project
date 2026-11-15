"""SQL access for membership and a consistent portfolio snapshot."""

from contextlib import contextmanager

import psycopg

from clearfolio.db.errors import DatabaseUnavailable


@contextmanager
def read_group(conninfo):
    # One snapshot keeps membership, cash, version and holdings consistent.
    try:
        with psycopg.connect(
            conninfo, connect_timeout=3, options="-c statement_timeout=3000",
        ) as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            yield conn
    except (psycopg.OperationalError, psycopg.InterfaceError):
        raise DatabaseUnavailable() from None


def membership_role(conn, group_id, subject):
    row = conn.execute(
        "SELECT m.role FROM memberships m JOIN users u ON u.id = m.user_id "
        "WHERE m.group_id = %s AND u.subject = %s", (group_id, subject),
    ).fetchone()
    return row[0] if row else None


def load_portfolio(conn, group_id):
    row = conn.execute(
        "SELECT cash_cents, version FROM portfolios WHERE group_id = %s", (group_id,),
    ).fetchone()
    if row is None:
        return None
    holdings = conn.execute(
        "SELECT security_id, quantity FROM holdings "
        "WHERE group_id = %s AND quantity > 0 ORDER BY security_id", (group_id,),
    ).fetchall()
    return row[0], row[1], holdings
