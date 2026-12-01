"""Ordered migrations and the database test fixture (ticket #5).

Course: Ch. 6 listing 6.5 `migrate.py` (numbered steps recorded in a version
table and applied once) and `001_initial.sql` (child rows with their own
keys). Extended with Assignment 2's PostgreSQL advisory lock so concurrent
starters apply each step once, and D-0022's `UNIQUE(proposal_id)` backstop on
ledger transactions.
"""

import threading

import psycopg
import pytest

from clearfolio.db.migrate import migrate

EXPECTED_STEPS = ["001_core.sql", "002_scenarios_idempotency.sql", "003_owned_records.sql",
                  "004_analysis_outbox.sql", "005_proposal_reviews.sql", "006_shared_write.sql",
                  "007_proposal_revisions.sql"]


def ledger(url):
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT version, name FROM schema_migrations ORDER BY version"
        ).fetchall()


@pytest.mark.dod7
def test_empty_database_gets_migrations_in_order(empty_database):
    assert migrate(empty_database) == EXPECTED_STEPS
    assert ledger(empty_database) == list(enumerate(EXPECTED_STEPS, start=1))


@pytest.mark.dod7
def test_running_migrations_again_applies_nothing(empty_database):
    migrate(empty_database)
    assert migrate(empty_database) == []
    assert len(ledger(empty_database)) == len(EXPECTED_STEPS)


@pytest.mark.dod7
def test_two_concurrent_runs_apply_each_migration_once(empty_database):
    start = threading.Barrier(2)
    results, errors = [], []

    def run():
        start.wait()
        try:
            results.append(migrate(empty_database))
        except Exception as exc:  # surfaced by the assertion below
            errors.append(exc)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert errors == []
    assert sorted(results, key=len) == [[], EXPECTED_STEPS]
    assert len(ledger(empty_database)) == len(EXPECTED_STEPS)


def test_failing_step_rolls_back_with_its_ledger_row(empty_database, tmp_path):
    (tmp_path / "001_ok.sql").write_text("CREATE TABLE ok_table (id INTEGER);")
    (tmp_path / "002_bad.sql").write_text(
        "CREATE TABLE half_done (id INTEGER); SELECT no_such_column FROM ok_table;"
    )
    with pytest.raises(psycopg.errors.UndefinedColumn):
        migrate(empty_database, tmp_path)
    assert ledger(empty_database) == [(1, "001_ok.sql")]
    with psycopg.connect(empty_database) as conn:
        assert conn.execute("SELECT to_regclass('half_done')").fetchone() == (None,)


@pytest.mark.parametrize("names, message", [
    (["1-bad.sql"], "NNN_name.sql"),
    (["001_a.sql", "1_b.sql"], "Duplicate migration version 1"),
])
def test_bad_migration_file_names_are_rejected(tmp_path, names, message):
    for name in names:
        (tmp_path / name).write_text("SELECT 1;")
    with pytest.raises(ValueError, match=message):
        migrate("postgresql://unused", tmp_path)


# Constraints. Each case builds a valid group, portfolio and proposal, then
# runs one statement the schema must reject.
SETUP = """
INSERT INTO users (id, subject) VALUES (1, 'alice');
INSERT INTO groups (id, name) VALUES (1, 'g1');
INSERT INTO memberships (group_id, user_id, role) VALUES (1, 1, 'approver');
INSERT INTO portfolios (group_id, cash_cents, version) VALUES (1, 10000, 0);
INSERT INTO holdings (group_id, security_id, quantity) VALUES (1, 'A', 1);
INSERT INTO proposals (id, group_id, side, security_id, quantity, draft_version, author_subject)
    VALUES (1, 1, 'BUY', 'A', 1, 0, 'alice');
INSERT INTO scenarios (id, group_id, proposal_id, status, portfolio_version, inputs, results)
    VALUES (1, 1, 1, 'READY', 0, '{}', '{}');
INSERT INTO ledger_transactions (group_id, proposal_id, scenario_id, side, security_id,
    quantity, price_cents, amount_cents, portfolio_version)
    VALUES (1, 1, 1, 'BUY', 'A', 1, 500, 500, 1);
"""

REJECTED = {
    "negative-cash": (
        "UPDATE portfolios SET cash_cents = -1 WHERE group_id = 1",
        psycopg.errors.CheckViolation,
    ),
    "negative-holding": (
        "UPDATE holdings SET quantity = -1 WHERE group_id = 1",
        psycopg.errors.CheckViolation,
    ),
    "zero-quantity-proposal": (
        "INSERT INTO proposals (group_id, side, security_id, quantity, draft_version)"
        " VALUES (1, 'SELL', 'A', 0, 0)",
        psycopg.errors.CheckViolation,
    ),
    "duplicate-membership": (
        "INSERT INTO memberships (group_id, user_id, role) VALUES (1, 1, 'member')",
        psycopg.errors.UniqueViolation,
    ),
    "second-ledger-transaction-for-proposal": (
        "INSERT INTO ledger_transactions (group_id, proposal_id, scenario_id, side,"
        " security_id, quantity, price_cents, amount_cents, portfolio_version)"
        " VALUES (1, 1, 1, 'BUY', 'A', 1, 500, 500, 2)",
        psycopg.errors.UniqueViolation,
    ),
    "scenario-for-proposal-in-another-group": (
        "INSERT INTO groups (id, name) VALUES (2, 'g2');"
        " INSERT INTO scenarios (id, group_id, proposal_id, status, portfolio_version, inputs)"
        " VALUES (2, 2, 1, 'QUEUED', 0, '{}')",
        psycopg.errors.ForeignKeyViolation,
    ),
}


@pytest.mark.parametrize("statement, error", REJECTED.values(), ids=REJECTED.keys())
def test_schema_rejects_invalid_state(fresh_db, statement, error):
    with psycopg.connect(fresh_db) as conn:
        conn.execute(SETUP)
        conn.commit()
        with pytest.raises(error):
            conn.execute(statement)


def test_valid_rows_are_accepted(fresh_db):
    with psycopg.connect(fresh_db) as conn:
        conn.execute(SETUP)
        assert conn.execute("SELECT count(*) FROM ledger_transactions").fetchone() == (1,)


def test_test_database_is_cloned_from_the_migrated_template(db_template, fresh_db):
    # A clone carries the template's ledger rows byte for byte, including the
    # clock timestamps of when they were applied; a rerun would record new ones.
    query = "SELECT version, name, applied_at FROM schema_migrations ORDER BY version"
    with psycopg.connect(db_template) as conn:
        template_rows = conn.execute(query).fetchall()
    with psycopg.connect(fresh_db) as conn:
        clone_rows = conn.execute(query).fetchall()
    assert len(clone_rows) == len(EXPECTED_STEPS)
    assert clone_rows == template_rows
    assert fresh_db != db_template
