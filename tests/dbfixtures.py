"""Disposable PostgreSQL databases for database-backed tests (ticket #5).

Every database lives inside the Compose PostgreSQL instance and is named
`clearfolio_test_*`, so the demo database (`clearfolio`) is never touched.
One template database is migrated per test session; each test gets its own
copy through `CREATE DATABASE ... TEMPLATE`, so migrations do not rerun per
test. When PostgreSQL cannot be reached the fixtures fail (never skip) with a
message that names the Compose database as the fix.

The template clone is a test-speed choice, not a course pattern.
"""

import os
import uuid
from contextlib import contextmanager
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from psycopg import sql

from clearfolio.db.migrate import migrate

DB_PREFIX = "clearfolio_test_"
CONNECT_TIMEOUT = 3  # seconds; a closed port is refused at once anyway
START_DB_HINT = (
    "Start the Compose database: docker compose up -d --wait db "
    "(copy .env.example to .env first)."
)


def database_url(name):
    """The test database URL with its database name replaced by name."""
    parts = urlsplit(os.environ["CLEARFOLIO_DATABASE_URL"])
    return urlunsplit(parts._replace(path="/" + name))


def _admin_connect():
    url = database_url("postgres")
    try:
        return psycopg.connect(url, autocommit=True, connect_timeout=CONNECT_TIMEOUT)
    except psycopg.OperationalError as exc:
        parts = urlsplit(url)
        reason = (str(exc).strip().splitlines() or [exc.__class__.__name__])[-1]
        pytest.fail(
            f"PostgreSQL is not reachable at {parts.hostname}:{parts.port} "
            f"({reason}). {START_DB_HINT}",
            pytrace=False,
        )


def _drop(conn, name):
    conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))


def _create_disposable_db(template=None):
    """Create a uniquely named database (optionally a template copy); return (name, url)."""
    name = DB_PREFIX + uuid.uuid4().hex[:12]
    create = sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name))
    if template is not None:
        create += sql.SQL(" TEMPLATE {}").format(sql.Identifier(template))
    with _admin_connect() as conn:
        conn.execute(create)
    return name, database_url(name)


def _drop_disposable_db(name):
    with _admin_connect() as conn:
        _drop(conn, name)


@contextmanager
def disposable_database(template=None):
    """Share the disposable-database lifecycle with standalone live harnesses."""
    name, url = _create_disposable_db(template)
    try:
        yield url
    finally:
        _drop_disposable_db(name)


# Fixture values are database URLs. The template has a per-session name, so two
# pytest sessions sharing the Compose instance never drop each other's template.
@pytest.fixture(scope="session")
def db_template_name():
    name, url = _create_disposable_db()
    migrate(url)
    yield name
    _drop_disposable_db(name)


@pytest.fixture(scope="session")
def db_template(db_template_name):
    """URL of the session's migrated template database."""
    return database_url(db_template_name)


@pytest.fixture
def fresh_db(db_template_name):
    """URL of a migrated database cloned from the template, dropped afterwards."""
    name, url = _create_disposable_db(template=db_template_name)
    yield url
    _drop_disposable_db(name)


@pytest.fixture
def empty_database():
    """URL of an empty database with no migrations applied, dropped afterwards."""
    name, url = _create_disposable_db()
    yield url
    _drop_disposable_db(name)
