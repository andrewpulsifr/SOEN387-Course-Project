"""Atomic first-start seed, repeat startup and partial-state refusal (#6).

Course: Assignment 2 seed_fresh's transaction and populated-data guard,
extended per accepted design section 4 to reject incomplete initialization.
"""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import psycopg
from psycopg import sql
import pytest

from clearfolio.wsgi import build_app
from contract import validate_response

pytestmark = pytest.mark.dod10

TABLES = (
    "users", "groups", "memberships", "portfolios", "holdings", "proposals",
    "ledger_transactions", "scenarios", "idempotency_outcomes",
)


def snapshot(url):
    with psycopg.connect(url) as conn:
        return {
            name: conn.execute(sql.SQL("SELECT * FROM {} ORDER BY 1, 2").format(
                sql.Identifier(name)
            )).fetchall()
            for name in TABLES
        }


def test_first_start_seeds_the_demo_state(empty_database, monkeypatch):
    monkeypatch.setenv("CLEARFOLIO_DATABASE_URL", empty_database)
    app = build_app()
    with psycopg.connect(empty_database) as conn:
        assert conn.execute("SELECT subject FROM users ORDER BY subject").fetchall() == [
            (f"g{g}-{role}",)
            for g in (1, 2)
            for role in ("approver1", "approver2", "member", "outsider")
        ]
        assert conn.execute("SELECT id FROM groups ORDER BY id").fetchall() == [(1,), (2,)]
        assert conn.execute(
            "SELECT m.group_id, u.subject, m.role FROM memberships m "
            "JOIN users u ON u.id = m.user_id ORDER BY 1, 2"
        ).fetchall() == [
            (g, f"g{g}-{subject}", role)
            for g in (1, 2)
            for subject, role in (
                ("approver1", "write"), ("approver2", "write"), ("member", "write")
            )
        ]
        assert conn.execute(
            "SELECT group_id, cash_cents, version FROM portfolios ORDER BY group_id"
        ).fetchall() == [(1, 10000, 0), (2, 10000, 0)]
        assert conn.execute(
            "SELECT group_id, security_id, quantity FROM holdings"
        ).fetchall() == [(1, "A", 1)]
    response = app.test_client().get("/health/ready")
    assert response.status_code == 200
    validate_response("get", "/health/ready", response.status_code, response.get_json())


@pytest.mark.dod7
def test_second_start_preserves_rows_and_changed_portfolio(empty_database, monkeypatch):
    monkeypatch.setenv("CLEARFOLIO_DATABASE_URL", empty_database)
    build_app()
    initial = snapshot(empty_database)
    build_app()
    assert snapshot(empty_database) == initial
    with psycopg.connect(empty_database) as conn:
        conn.execute("UPDATE portfolios SET cash_cents = 10500, version = 1 WHERE group_id = 1")
        conn.execute("DELETE FROM holdings WHERE group_id = 1")
    changed = snapshot(empty_database)
    build_app()
    assert snapshot(empty_database) == changed


@pytest.mark.parametrize("partial", [
    "INSERT INTO users (subject) VALUES ('g1-member')",
    "DELETE FROM memberships WHERE group_id = 1",
    "DELETE FROM portfolios WHERE group_id = 2",
    "DELETE FROM holdings WHERE group_id = 1",
])
def test_partial_initialization_exits_nonzero_without_changes(
    fresh_db, monkeypatch, partial,
):
    monkeypatch.setenv("CLEARFOLIO_DATABASE_URL", fresh_db)
    if not partial.startswith("INSERT"):
        build_app()
    with psycopg.connect(fresh_db) as conn:
        conn.execute(partial)
    before = snapshot(fresh_db)
    result = subprocess.run(
        [sys.executable, "-c", "from clearfolio.wsgi import build_app; build_app()"],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode != 0
    assert "Partial initialization" in result.stderr
    assert snapshot(fresh_db) == before


def test_seed_failure_rolls_back_every_seed_row(fresh_db, monkeypatch):
    monkeypatch.setenv("CLEARFOLIO_DATABASE_URL", fresh_db)
    with psycopg.connect(fresh_db) as conn:
        conn.execute("""
            CREATE FUNCTION reject_holding() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'injected seed failure'; END $$;
            CREATE TRIGGER reject_seed BEFORE INSERT ON holdings
                FOR EACH ROW EXECUTE FUNCTION reject_holding();
        """)
    with pytest.raises(psycopg.Error, match="injected seed failure"):
        build_app()
    assert all(not rows for rows in snapshot(fresh_db).values())


def test_two_workers_start_with_one_seed(empty_database, monkeypatch):
    monkeypatch.setenv("CLEARFOLIO_DATABASE_URL", empty_database)
    with ThreadPoolExecutor(max_workers=2) as workers:
        apps = list(workers.map(lambda _: build_app(), range(2)))
    assert len(apps) == 2
    rows = snapshot(empty_database)
    assert len(rows["users"]) == 8
    assert len(rows["groups"]) == 2
    assert len(rows["memberships"]) == 6
    assert len(rows["holdings"]) == 1


@pytest.mark.parametrize("legacy_role", ["member", "approver"])
def test_restart_accepts_legacy_write_alias_without_reseeding(empty_database, monkeypatch, legacy_role):
    monkeypatch.setenv("CLEARFOLIO_DATABASE_URL", empty_database)
    build_app()
    with psycopg.connect(empty_database) as conn:
        conn.execute("UPDATE memberships SET role=%s WHERE user_id="
                     "(SELECT id FROM users WHERE subject='g1-member')", (legacy_role,))
    before = snapshot(empty_database)
    build_app()
    assert snapshot(empty_database) == before
