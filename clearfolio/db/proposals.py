"""PostgreSQL proposal repository; transaction sessions expose plain values."""

from contextlib import contextmanager

import psycopg
from psycopg.types.json import Jsonb

from clearfolio.db.errors import DatabaseUnavailable
from clearfolio.db.portfolio import load_portfolio, membership_role, read_group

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

    def portfolio(self, group_id):
        return load_portfolio(self.conn, group_id)

    def save_scenario(self, group_id, proposal_id, version, inputs, results):
        return self.conn.execute(
            "INSERT INTO scenarios (group_id, proposal_id, status, portfolio_version, inputs, results) "
            "VALUES (%s, %s, 'READY', %s, %s, %s) RETURNING id",
            (group_id, proposal_id, version, Jsonb(inputs), Jsonb(results)),
        ).fetchone()[0]

    def scenario(self, group_id, scenario_id):
        row = self.conn.execute(
            "SELECT results FROM scenarios WHERE group_id = %s AND id = %s",
            (group_id, scenario_id),
        ).fetchone()
        return row[0] if row else None

    def scenario_summaries(self, group_id, proposal_id):
        # Timestamp ties are broken by the unique id, including repeated reads.
        return self.conn.execute(
            "SELECT id, status, portfolio_version FROM scenarios "
            "WHERE group_id = %s AND proposal_id = %s ORDER BY created_at DESC, id DESC",
            (group_id, proposal_id),
        ).fetchall()
