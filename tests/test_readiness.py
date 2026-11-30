"""Readiness checks database access and every migration via all three layers.

Course: chapter11/app.py:29-50, dependency readiness apart from liveness;
adapted to accepted design section 6's database and migration requirements.
"""

import psycopg
import pytest

from clearfolio.app import create_app
from contract import validate_response
from test_db_fixture_unreachable import closed_port


def readiness(url):
    response = create_app({"DATABASE_URL": url}).test_client().get("/health/ready")
    body = response.get_json()
    validate_response("get", "/health/ready", response.status_code, body)
    return response.status_code, body


@pytest.mark.dod5
def test_migrated_database_is_ready(fresh_db):
    assert readiness(fresh_db) == (200, {"status": "ready"})


@pytest.mark.dod5
def test_unreachable_database_is_not_ready():
    status, body = readiness(
        f"postgresql://clearfolio:clearfolio@127.0.0.1:{closed_port()}/unreachable"
    )
    assert status == 503
    assert body["code"] == "NOT_READY"
    assert "postgresql" not in body["message"]


@pytest.mark.dod5
def test_database_without_migration_ledger_is_not_ready(empty_database):
    status, body = readiness(empty_database)
    assert status == 503
    assert body["code"] == "NOT_READY"


@pytest.mark.dod5
@pytest.mark.parametrize("version", [1, 2, 3, 4, 5])
def test_any_missing_migration_is_not_ready(fresh_db, version):
    with psycopg.connect(fresh_db) as conn:
        conn.execute("DELETE FROM schema_migrations WHERE version = %s", (version,))
    status, body = readiness(fresh_db)
    assert status == 503
    assert body["code"] == "NOT_READY"
