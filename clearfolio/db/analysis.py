"""PostgreSQL outbox claims. The lock lasts for exactly one bounded attempt."""

from contextlib import contextmanager
from dataclasses import dataclass

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


@dataclass
class AnalysisJob:
    id: int
    scenario_id: int
    phase: str
    attempts: int
    void_attempts: int
    original_reason: str | None


class AnalysisRepository:
    def __init__(self, conninfo, *, idle_timeout=10):
        self.conninfo, self.idle_timeout = conninfo, idle_timeout

    def connect(self):
        return psycopg.connect(self.conninfo, connect_timeout=3, row_factory=dict_row,
                               options="-c statement_timeout=3000")

    @contextmanager
    def claim(self):
        with self.connect() as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
            conn.execute("SELECT set_config('idle_in_transaction_session_timeout', %s, true)",
                         (f"{self.idle_timeout}s",))
            row = conn.execute(
                "SELECT id, scenario_id, phase, attempts, void_attempts, original_reason "
                "FROM outbox WHERE status = 'pending' AND next_attempt_at <= now() "
                "ORDER BY next_attempt_at, id FOR UPDATE SKIP LOCKED LIMIT 1",
            ).fetchone()
            yield AnalysisAttempt(conn, AnalysisJob(**row)) if row else None

    def mark_running(self, scenario_id):
        # This connection never touches outbox, which the attempt already owns.
        with self.connect() as conn:
            conn.execute("UPDATE scenarios SET status = 'RUNNING' WHERE id = %s AND status = 'QUEUED'",
                         (scenario_id,))

    def save_intent(self, scenario_id, proposal_id, result):
        with self.connect() as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
            proposal = conn.execute("SELECT state FROM proposals WHERE id = %s FOR SHARE",
                                    (proposal_id,)).fetchone()
            if proposal["state"] != "DRAFT":
                return None
            conn.execute(
                "UPDATE scenarios SET capture_intent = jsonb_build_object("
                "'requestedAt', clock_timestamp(), 'result', %s::jsonb) "
                "WHERE id = %s AND status = 'RUNNING' AND capture_intent IS NULL",
                (Jsonb(result), scenario_id),
            )
            row = conn.execute("SELECT capture_intent FROM scenarios WHERE id = %s AND status = 'RUNNING'",
                               (scenario_id,)).fetchone()
            return row["capture_intent"] if row else None


class AnalysisAttempt:
    def __init__(self, conn, job):
        self.conn, self.job = conn, job

    def alive(self):
        # Detect a killed attempt before performing an external effect or using
        # a second connection. Connection errors escape and roll back the claim.
        self.conn.execute("SELECT 1")

    def scenario(self):
        return self.conn.execute("SELECT * FROM scenarios WHERE id = %s",
                                 (self.job.scenario_id,)).fetchone()

    def proposal_is_draft(self, scenario):
        return self.conn.execute("SELECT state FROM proposals WHERE id = %s",
                                 (scenario["proposal_id"],)).fetchone()["state"] == "DRAFT"

    def count_processing(self):
        self.job.attempts += 1
        self.conn.execute("UPDATE outbox SET attempts = %s WHERE id = %s",
                         (self.job.attempts, self.job.id))

    def retry(self, delay):
        self.conn.execute("UPDATE outbox SET next_attempt_at = clock_timestamp() + %s * interval '1 second' "
                          "WHERE id = %s", (delay, self.job.id))

    def compensate(self, reason):
        self.conn.execute("UPDATE outbox SET phase = 'compensating', original_reason = %s, "
                          "next_attempt_at = now() WHERE id = %s", (reason, self.job.id))

    def ready(self, intent):
        changed = self.conn.execute(
            "UPDATE scenarios SET status = 'READY', results = %s "
            "WHERE id = %s AND status = 'RUNNING' AND capture_intent = %s RETURNING id",
            (Jsonb(intent["result"]), self.job.scenario_id, Jsonb(intent)),
        ).fetchone()
        if changed:
            self.close()
        return changed is not None

    def close(self):
        self.conn.execute("UPDATE outbox SET status = 'done' WHERE id = %s", (self.job.id,))

    def count_void(self):
        self.job.void_attempts += 1
        self.conn.execute("UPDATE outbox SET void_attempts = %s WHERE id = %s",
                         (self.job.void_attempts, self.job.id))

    def fail(self, details, *, dead_letter=None):
        changed = self.conn.execute(
            "UPDATE scenarios SET status = 'FAILED', failure = %s "
            "WHERE id = %s AND status = 'RUNNING' RETURNING id",
            (Jsonb(details), self.job.scenario_id),
        ).fetchone()
        if changed:
            self.conn.execute("UPDATE outbox SET status = %s, dead_letter = %s WHERE id = %s",
                              ("dead" if dead_letter else "done", Jsonb(dead_letter), self.job.id))
        return changed is not None
