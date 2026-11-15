"""Apply the numbered SQL migrations to PostgreSQL, each exactly once.

Course: Ch. 6 listing 6.5 `migrate.py`. Each file named NNN_name.sql is one
step, applied in version order and recorded in the `schema_migrations`
ledger. Extended from Assignment 2's `migrate.py`: a step and its ledger row
commit in one transaction, and a PostgreSQL advisory lock lets one migrator
run at a time, so a second process started together waits and then sees the
steps the first recorded.
"""

import re
from pathlib import Path

import psycopg

MIGRATIONS_DIR = Path(__file__).with_name("migrations")
MIGRATION_LOCK_KEY = 387_005  # advisory lock key shared by every migrator
_STEP_NAME = re.compile(r"^(\d+)_\w+\.sql$")


def migrate(conninfo, directory=MIGRATIONS_DIR):
    """Apply every pending step and return the file names applied, in order.

    A failing step is rolled back with its ledger row and its database error
    propagates; steps before it stay applied.
    """
    steps = _steps(Path(directory))
    applied_now = []
    with psycopg.connect(conninfo, autocommit=True) as conn:
        # Session-level lock: released when this connection closes.
        conn.execute("SELECT pg_advisory_lock(%s)", (MIGRATION_LOCK_KEY,))
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            " version INTEGER PRIMARY KEY,"
            " name TEXT NOT NULL,"
            " applied_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp())"
        )
        applied = {v for (v,) in conn.execute("SELECT version FROM schema_migrations")}
        for version, path in steps:
            if version in applied:
                continue
            with conn.transaction():
                conn.execute(path.read_bytes())
                conn.execute(
                    "INSERT INTO schema_migrations (version, name) VALUES (%s, %s)",
                    (version, path.name),
                )
            applied_now.append(path.name)
    return applied_now


def _steps(directory):
    """List migration files by version, rejecting bad names and duplicate versions."""
    steps = {}
    for path in directory.glob("*.sql"):
        match = _STEP_NAME.match(path.name)
        if match is None:
            raise ValueError(f"Migration file name must be NNN_name.sql: {path.name}")
        version = int(match.group(1))
        if version in steps:
            raise ValueError(f"Duplicate migration version {version}")
        steps[version] = path
    return sorted(steps.items())
