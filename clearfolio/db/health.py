"""Database dependency probe for readiness (accepted design section 6)."""

import psycopg


def migrations_applied(conninfo):
    """A live database with every required migration is ready; failures are not."""
    try:
        with psycopg.connect(
            conninfo, connect_timeout=3, options="-c statement_timeout=3000",
        ) as conn:
            versions = {row[0] for row in conn.execute(
                "SELECT version FROM schema_migrations WHERE version IN (1, 2, 3, 4, 5)"
            )}
            return versions == {1, 2, 3, 4, 5}
    except psycopg.Error:
        return False
