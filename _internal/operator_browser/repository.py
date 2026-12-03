"""Read the metered scenarios already stored by the demo."""

import psycopg
from psycopg.rows import dict_row


class StorageUnavailable(Exception):
    """The read could not be served from the demo database."""


class Scenarios:
    def __init__(self, database_url):
        self.database_url = database_url

    def recent(self):
        return self._select(
            """SELECT s.id, s.proposal_id, s.status, s.created_at,
                      (o.dead_letter->>'code' = 'CAPTURE_UNRESOLVED') AS needs_review
               FROM scenarios s JOIN outbox o ON o.scenario_id = s.id
               WHERE o.kind = 'analyze'
               ORDER BY s.created_at DESC, s.id DESC
               LIMIT 25"""
        )

    def find(self, scenario_id):
        rows = self._select(
            """SELECT o.dead_letter->'operatorFinding' AS finding
               FROM scenarios s JOIN outbox o ON o.scenario_id = s.id
               WHERE o.kind = 'analyze' AND s.id = %s""",
            (scenario_id,),
        )
        return rows[0] if rows else None

    def _select(self, statement, params=()):
        try:
            with psycopg.connect(self.database_url, connect_timeout=3, row_factory=dict_row,
                                 options="-c statement_timeout=3000") as conn:
                conn.read_only = True
                return conn.execute(statement, params).fetchall()
        except psycopg.Error:
            raise StorageUnavailable from None
