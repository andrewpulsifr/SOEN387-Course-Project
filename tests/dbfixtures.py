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
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from psycopg import sql

from clearfolio.db.migrate import migrate

TEMPLATE_DB = "clearfolio_test_template"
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
        pytest.fail(
            f"PostgreSQL is not reachable at {parts.hostname}:{parts.port} "
            f"({exc.__class__.__name__}). {START_DB_HINT}",
            pytrace=False,
        )


def _create(name, template=None):
    with _admin_connect() as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        if template is None:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        else:
            conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                sql.Identifier(name), sql.Identifier(template)))
    return database_url(name)


def _drop(name):
    with _admin_connect() as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))


def _disposable(template=None):
    name = DB_PREFIX + uuid.uuid4().hex[:12]
    url = _create(name, template)
    return name, url


@pytest.fixture(scope="session")
def db_template():
    """URL of the session's migrated template database."""
    url = _create(TEMPLATE_DB)
    migrate(url)
    yield url
    _drop(TEMPLATE_DB)


@pytest.fixture
def fresh_db(db_template):
    """URL of a migrated database cloned from the template, dropped afterwards."""
    name, url = _disposable(template=TEMPLATE_DB)
    yield url
    _drop(name)


@pytest.fixture
def empty_database():
    """URL of an empty database with no migrations applied, dropped afterwards."""
    name, url = _disposable()
    yield url
    _drop(name)
