"""Test-only stale read/check/write control (Ch. 7 reserve_unsafe).

The barrier runs at record_trade: the service has finished authorization,
proposal/version/scenario checks and domain feasibility, but has not written
anything (including a ledger identifier). No production constraint is removed.
"""

from contextlib import contextmanager
from threading import Barrier, BrokenBarrierError

from clearfolio.db.portfolio import load_portfolio
from clearfolio.db.proposals import PostgresProposalRepository, ProposalSession


class UnsafeProposalRepository(PostgresProposalRepository):
    def __init__(self, conninfo, barrier_timeout=5):
        super().__init__(conninfo)
        self.barrier = Barrier(2, timeout=barrier_timeout)

    @contextmanager
    def session(self, read_only=False):
        with super().session(read_only=read_only) as session:
            yield UnsafeProposalSession(session.conn, self.barrier)


class UnsafeProposalSession(ProposalSession):
    def __init__(self, conn, barrier):
        super().__init__(conn)
        self.barrier = barrier

    def lock_portfolio(self, group_id):
        # Deliberately bypass the production portfolio lock for this control.
        return load_portfolio(self.conn, group_id)

    def record_trade(self, *args, **kwargs):
        try:
            self.barrier.wait()
        except BrokenBarrierError:
            raise RuntimeError("Unsafe commit barrier timed out before shared writes") from None
        return super().record_trade(*args, **kwargs)

    def save_commit(self, group_id, proposal_id, cash, holdings, version):
        # Absolute stale values: both commits save CAD20, eight C, version 1.
        # PostgreSQL serializes physical UPDATEs, but cannot repair stale inputs.
        self.conn.execute(
            "UPDATE portfolios SET cash_cents = %s, version = %s WHERE group_id = %s",
            (cash, version, group_id),
        )
        self.conn.execute("DELETE FROM holdings WHERE group_id = %s", (group_id,))
        for security, quantity in holdings.items():
            self.conn.execute(
                "INSERT INTO holdings (group_id, security_id, quantity) VALUES (%s, %s, %s)",
                (group_id, security, quantity),
            )
        self.conn.execute(
            "UPDATE proposals SET state = 'COMMITTED' WHERE group_id = %s AND id = %s",
            (group_id, proposal_id),
        )
