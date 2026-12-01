"""PostgreSQL proposal repository; transaction sessions expose plain values."""

from contextlib import contextmanager

import psycopg
from psycopg.types.json import Jsonb

from clearfolio.db.errors import DatabaseUnavailable, TransactionDeadlocked
from clearfolio.db.portfolio import load_portfolio, membership_role, read_group

PROPOSAL_COLUMNS = ("id, group_id, side, security_id, quantity, state, draft_version, "
                    "author_subject, current_revision")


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
                    conn.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
                    yield ProposalSession(conn)
        except psycopg.errors.DeadlockDetected:
            raise TransactionDeadlocked() from None
        except (psycopg.OperationalError, psycopg.InterfaceError):
            raise DatabaseUnavailable() from None


class ProposalSession:
    def __init__(self, conn):
        self.conn = conn
        self.response_headers = {}

    def membership_role(self, group_id, subject):
        return membership_role(self.conn, group_id, subject)

    def draft(self, group_id, subject, side, security_id, quantity):
        # Capture the version at INSERT time without changing the portfolio.
        return self.conn.execute(
            "INSERT INTO proposals (group_id, author_subject, side, security_id, quantity, draft_version) "
            "SELECT group_id, %s, %s, %s, %s, version FROM portfolios WHERE group_id = %s "
            "RETURNING " + PROPOSAL_COLUMNS,
            (subject, side, security_id, quantity, group_id),
        ).fetchone()

    def load(self, group_id, proposal_id):
        return self.conn.execute(
            "SELECT " + PROPOSAL_COLUMNS + " FROM proposals WHERE group_id = %s AND id = %s",
            (group_id, proposal_id),
        ).fetchone()

    def portfolio(self, group_id):
        return load_portfolio(self.conn, group_id)

    def receipt(self, group_id, proposal_id):
        # The successful keyed outcome is the immutable post-trade snapshot.
        # Match ledger identity rather than rebuilding it from today's holdings.
        return self.conn.execute(
            "SELECT o.response_body, l.scenario_id FROM ledger_transactions l "
            "JOIN idempotency_outcomes o ON o.group_id=l.group_id "
            "AND o.method='POST' AND o.status_code=201 "
            "AND o.response_body->>'transactionId'=l.id::text "
            "AND o.response_body->>'proposalId'=l.proposal_id::text "
            "WHERE l.group_id=%s AND l.proposal_id=%s ORDER BY o.id LIMIT 1",
            (group_id, proposal_id),
        ).fetchone()

    def list(self, group_id):
        return self.conn.execute(
            "SELECT " + PROPOSAL_COLUMNS + " FROM proposals WHERE group_id=%s ORDER BY id",
            (group_id,),
        ).fetchall()

    def lock_proposal(self, group_id, proposal_id):
        return self.conn.execute(
            "SELECT " + PROPOSAL_COLUMNS + " FROM proposals "
            "WHERE group_id = %s AND id = %s FOR UPDATE", (group_id, proposal_id),
        ).fetchone()

    def revise(self, proposal_id, revision, side, security_id, quantity):
        self.conn.execute(
            "INSERT INTO proposal_revisions (proposal_id, revision, side, security_id, quantity) "
            "VALUES (%s, %s, %s, %s, %s)", (proposal_id, revision, side, security_id, quantity),
        )
        self.conn.execute(
            "UPDATE proposals SET current_revision=%s, side=%s, security_id=%s, quantity=%s WHERE id=%s",
            (revision, side, security_id, quantity, proposal_id),
        )

    def revisions(self, proposal_id):
        return self.conn.execute(
            "SELECT revision, side, security_id, quantity FROM proposal_revisions "
            "WHERE proposal_id=%s ORDER BY revision", (proposal_id,),
        ).fetchall()

    def review_history(self, proposal_id, revision):
        return self.conn.execute(
            "SELECT proposal_id, reviewer, verdict, reason FROM proposal_review_history "
            "WHERE proposal_id=%s AND proposal_revision=%s ORDER BY id", (proposal_id, revision),
        ).fetchall()

    def save_review(self, proposal_id, subject, verdict, reason, revision=1):
        return self.conn.execute(
            "INSERT INTO proposal_reviews (proposal_id, reviewer, verdict, reason, proposal_revision) "
            "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (proposal_id, reviewer) "
            "DO UPDATE SET verdict=EXCLUDED.verdict, reason=EXCLUDED.reason, "
            "proposal_revision=EXCLUDED.proposal_revision "
            "RETURNING proposal_id, reviewer, verdict, reason",
            (proposal_id, subject, verdict, reason, revision),
        ).fetchone()

    def reviews(self, proposal_id):
        return self.conn.execute(
            "SELECT proposal_id, reviewer, verdict, reason, proposal_revision FROM proposal_reviews "
            "WHERE proposal_id=%s ORDER BY reviewer", (proposal_id,),
        ).fetchall()

    def lock_portfolio(self, group_id):
        """Serialize commit decisions before loading any mutable proposal state."""
        self.conn.execute(
            "SELECT group_id FROM portfolios WHERE group_id = %s FOR UPDATE", (group_id,),
        ).fetchone()
        return self.portfolio(group_id)

    def claim_key(self, group_id, key, method, path, request_hash, subject):
        """Unique INSERT waits for an earlier claimant's commit or rollback."""
        claimed = self.conn.execute(
            "INSERT INTO idempotency_outcomes "
            "(group_id, idempotency_key, method, path, request_hash, subject) "
            "VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (group_id, idempotency_key) DO NOTHING RETURNING id",
            (group_id, key, method, path, request_hash, subject),
        ).fetchone()
        if claimed is not None:
            return None
        # READ COMMITTED takes a fresh snapshot after the blocking INSERT.
        stored = self.conn.execute(
            "SELECT method, path, request_hash, status_code = 409, response_body, subject, legacy, response_headers "
            "FROM idempotency_outcomes "
            "WHERE group_id = %s AND idempotency_key = %s",
            (group_id, key),
        ).fetchone()
        self.response_headers = stored[-1]
        return stored[:-1]

    def save_outcome(self, group_id, key, body, *, conflict=False, status_code=201,
                     response_headers=None):
        self.response_headers = response_headers or {}
        self.conn.execute(
            "UPDATE idempotency_outcomes SET status_code = %s, response_body = %s, response_headers = %s "
            "WHERE group_id = %s AND idempotency_key = %s",
            (409 if conflict else status_code, Jsonb(body), Jsonb(self.response_headers), group_id, key),
        )

    def record_trade(self, group_id, proposal_id, scenario_id, trade, price, version):
        return self.conn.execute(
            "INSERT INTO ledger_transactions "
            "(group_id, proposal_id, scenario_id, side, security_id, quantity, "
            "price_cents, amount_cents, portfolio_version) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (group_id, proposal_id, scenario_id, trade.side, trade.security_id,
             trade.quantity, price, trade.quantity * price, version),
        ).fetchone()[0]

    def save_commit(self, group_id, proposal_id, cash, holdings, version):
        self.conn.execute(
            "UPDATE portfolios SET cash_cents = %s, version = %s WHERE group_id = %s",
            (cash, version, group_id),
        )
        self.conn.execute("DELETE FROM holdings WHERE group_id = %s", (group_id,))
        if holdings:
            with self.conn.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO holdings (group_id, security_id, quantity) VALUES (%s, %s, %s)",
                    [(group_id, security, quantity) for security, quantity in holdings.items()],
                )
        self.conn.execute(
            "UPDATE proposals SET state = 'COMMITTED' WHERE group_id = %s AND id = %s",
            (group_id, proposal_id),
        )

    def save_scenario(self, group_id, proposal_id, version, inputs, results):
        return self.conn.execute(
            "INSERT INTO scenarios (group_id, proposal_id, status, portfolio_version, inputs, results) "
            "VALUES (%s, %s, 'READY', %s, %s, %s) RETURNING id",
            (group_id, proposal_id, version, Jsonb(inputs), Jsonb(results)),
        ).fetchone()[0]

    def enqueue_scenario(self, group_id, proposal_id, version, inputs):
        scenario_id = self.conn.execute(
            "INSERT INTO scenarios (group_id, proposal_id, status, portfolio_version, inputs, proposal_revision) "
            "VALUES (%s, %s, 'QUEUED', %s, %s, %s) RETURNING id",
            (group_id, proposal_id, version, Jsonb(inputs), inputs["proposalRevision"]),
        ).fetchone()[0]
        self.conn.execute("INSERT INTO outbox (kind, scenario_id) VALUES ('analyze', %s)",
                          (scenario_id,))
        return scenario_id

    def scenario(self, group_id, scenario_id):
        row = self.conn.execute(
            "SELECT results, inputs, status, failure FROM scenarios WHERE group_id = %s AND id = %s",
            (group_id, scenario_id),
        ).fetchone()
        if row is None:
            return None
        results, inputs, status, failure = row
        if results is not None:
            return results
        body = {**inputs["metadata"], "status": status, "current": None, "proposed": None}
        if status == "FAILED" and failure is not None:
            body["failure"] = failure
        return body

    def scenario_for_commit(self, group_id, scenario_id):
        return self.conn.execute(
            "SELECT proposal_id, status, portfolio_version, proposal_revision FROM scenarios "
            "WHERE group_id = %s AND id = %s", (group_id, scenario_id),
        ).fetchone()

    def scenario_summaries(self, group_id, proposal_id, revision=None):
        # Timestamp ties are broken by the unique id, including repeated reads.
        return self.conn.execute(
            "SELECT id, status, portfolio_version FROM scenarios "
            "WHERE group_id = %s AND proposal_id = %s "
            "AND (%s::integer IS NULL OR proposal_revision=%s) ORDER BY created_at DESC, id DESC",
            (group_id, proposal_id, revision, revision),
        ).fetchall()
