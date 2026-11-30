"""Append findings under the existing outbox lock, preserving the original letter."""

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


class OperatorFindingsRepository:
    def __init__(self, conninfo):
        self.conninfo = conninfo

    def append(self, scenario_id, finding):
        with psycopg.connect(self.conninfo, connect_timeout=3, row_factory=dict_row,
                            options="-c statement_timeout=3000") as conn:
            row = conn.execute(
                "SELECT o.id, o.dead_letter, s.inputs->>'requestId' AS request_id, "
                "clock_timestamp() AS recorded_at FROM outbox o "
                "JOIN scenarios s ON s.id = o.scenario_id "
                "WHERE o.scenario_id = %s AND o.status = 'dead' AND s.status = 'FAILED' "
                "AND o.dead_letter->>'code' = 'CAPTURE_UNRESOLVED' FOR UPDATE OF o",
                (scenario_id,),
            ).fetchone()
            if row is None:
                raise ValueError("No FAILED CAPTURE_UNRESOLVED dead letter for this scenario")
            finding = {**finding, "scenarioId": scenario_id, "requestId": row["request_id"],
                       "recordedAt": row["recorded_at"].isoformat()}
            letter = row["dead_letter"]
            letter["operatorFindings"] = [*letter.get("operatorFindings", []), finding]
            letter["operatorFinding"] = finding
            conn.execute("UPDATE outbox SET dead_letter = %s WHERE id = %s",
                         (Jsonb(letter), row["id"]))
        return finding
