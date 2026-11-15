"""PostgreSQL proposal repository; transaction sessions expose plain values."""

from contextlib import contextmanager

import psycopg

from clearfolio.db.errors import DatabaseUnavailable
from clearfolio.db.portfolio import membership_role, read_group

PROPOSAL_COLUMNS = "id, group_id, side, security_id, quantity, state, draft_version"


class PostgresProposalRepository:
    def __init__(self, conninfo):
        self.conninfo = conninfo

    @contextmanager
    def session(self, read_only=False):
        try:
            if read_only:
                with read_group(self.conninfo) as conn:
                    yield ProposalSession(conn)
            else:
                with psycopg.connect(
                    self.conninfo, connect_timeout=3, options="-c statement_timeout=3000",
                ) as conn:
                    yield ProposalSession(conn)
        except (psycopg.OperationalError, psycopg.InterfaceError):
            raise DatabaseUnavailable() from None


class ProposalSession:
    def __init__(self, conn):
        self.conn = conn

    def membership_role(self, group_id, subject):
        return membership_role(self.conn, group_id, subject)

    def draft(self, group_id, side, security_id, quantity):
        # Capture the version at INSERT time without changing the portfolio.
        return self.conn.execute(
            "INSERT INTO proposals (group_id, side, security_id, quantity, draft_version) "
            "SELECT group_id, %s, %s, %s, version FROM portfolios WHERE group_id = %s "
            "RETURNING " + PROPOSAL_COLUMNS,
            (side, security_id, quantity, group_id),
        ).fetchone()

    def load(self, group_id, proposal_id):
        return self.conn.execute(
            "SELECT " + PROPOSAL_COLUMNS + " FROM proposals WHERE group_id = %s AND id = %s",
            (group_id, proposal_id),
        ).fetchone()
