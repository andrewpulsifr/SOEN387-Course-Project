"""First-start demo data, in one transaction, without overwriting any rows.

Course: Assignment 2's migrate.seed_fresh. The advisory lock serializes
startup workers, as with migrations. Accepted design section 4 / D-0023
extends the populated-data guard: incomplete seed data is an error, while
complete identities and portfolios permit later starts to preserve changes.
"""

import psycopg
from psycopg import sql

from clearfolio.db.migrate import MIGRATION_LOCK_KEY

SUBJECT_ROLES = (
    ("member", "write"), ("approver1", "write"),
    ("approver2", "write"), ("outsider", None),
)
SEEDED_GROUPS = (1, 2)


def subject_name(group_id, suffix):
    """The seeded token subject, e.g. g1-member."""
    return f"g{group_id}-{suffix}"
DATA_TABLES = (
    "users", "groups", "memberships", "portfolios", "holdings", "proposals",
    "ledger_transactions", "scenarios", "idempotency_outcomes",
)


def seed(conninfo):
    """Seed an empty database; return False if already initialized.

    No INSERT happens on a populated database. Missing identities,
    memberships or portfolios (or a damaged version-zero fixture) cause a
    clear startup failure. Holdings and cash at later versions are mutable
    portfolio state and must never be reset to their initial values.
    """
    with psycopg.connect(conninfo) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_LOCK_KEY,))
        populated = any(
            conn.execute(sql.SQL("SELECT EXISTS (SELECT 1 FROM {})").format(
                sql.Identifier(table)
            )).fetchone()[0]
            for table in DATA_TABLES
        )
        if populated:
            _check_initialized(conn)
            return False

        for group_id in SEEDED_GROUPS:
            conn.execute("INSERT INTO groups (id, name) VALUES (%s, %s)",
                         (group_id, f"Group {group_id}"))
            for suffix, role in SUBJECT_ROLES:
                user_id = conn.execute(
                    "INSERT INTO users (subject) VALUES (%s) RETURNING id",
                    (subject_name(group_id, suffix),),
                ).fetchone()[0]
                if role is not None:
                    conn.execute(
                        "INSERT INTO memberships (group_id, user_id, role) VALUES (%s, %s, %s)",
                        (group_id, user_id, role),
                    )
            conn.execute(
                "INSERT INTO portfolios (group_id, cash_cents, version) VALUES (%s, 10000, 0)",
                (group_id,),
            )
        conn.execute("INSERT INTO holdings (group_id, security_id, quantity) VALUES (1, 'A', 1)")
        # Explicit demo group IDs must not collide with later generated IDs.
        # ALTER SEQUENCE, unlike setval(), rolls back with this transaction.
        conn.execute("ALTER SEQUENCE groups_id_seq RESTART WITH 3")
    return True


def _check_initialized(conn):
    users = dict(conn.execute("SELECT subject, id FROM users"))
    groups = {row[0] for row in conn.execute("SELECT id FROM groups")}
    memberships = set(conn.execute("SELECT group_id, user_id, role FROM memberships"))
    portfolios = {
        group_id: (cash, version)
        for group_id, cash, version in conn.execute(
            "SELECT group_id, cash_cents, version FROM portfolios FOR SHARE"
        )
    }
    for group_id in SEEDED_GROUPS:
        if group_id not in groups or group_id not in portfolios:
            _partial(f"missing group {group_id} or its portfolio")
        for suffix, role in SUBJECT_ROLES:
            subject = subject_name(group_id, suffix)
            user_id = users.get(subject)
            if user_id is None:
                _partial(f"missing subject {subject}")
            expected = set() if role is None else {(group_id, user_id, role)}
            actual = {
                (g, u, "write" if r in {"member", "approver", "write"} else r)
                for g, u, r in memberships if u == user_id
            }
            if actual != expected:
                _partial(f"unexpected memberships for {subject}")
        cash, version = portfolios[group_id]
        if version == 0:
            holdings = set(conn.execute(
                "SELECT security_id, quantity FROM holdings WHERE group_id = %s", (group_id,)
            ))
            expected = {("A", 1)} if group_id == 1 else set()
            if cash != 10000 or holdings != expected:
                _partial(f"incomplete initial portfolio for group {group_id}")


def _partial(detail):
    raise RuntimeError(f"Partial initialization: {detail}; seed will not modify existing data.")
