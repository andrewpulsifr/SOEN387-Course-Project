"""Database-backed tests fail, never skip, when PostgreSQL is down (ticket #5).

The unreachable case points the database URL at a closed local port in an
inner pytest run; the Compose database is never stopped to test this.
pytest reports a fixture's `pytest.fail` as an error: the run exits 1 and
nothing is counted as skipped.
"""

import socket
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

INNER_CONFTEST = """
import os
os.environ["CLEARFOLIO_DATABASE_URL"] = "postgresql://clearfolio:clearfolio@127.0.0.1:{port}/clearfolio_test"
from dbfixtures import db_template, db_template_name, empty_database, fresh_db
"""

INNER_TEST = """
def test_needs_database(fresh_db):
    pass
"""


def closed_port():
    """A local port nothing listens on: bind an ephemeral port, then release it."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_unreachable_database_fails_with_compose_hint(tmp_path):
    (tmp_path / "conftest.py").write_text(INNER_CONFTEST.format(port=closed_port()))
    (tmp_path / "test_inner.py").write_text(INNER_TEST)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-rA", "-p", "no:cacheprovider",
         "--rootdir", str(tmp_path), "-o", f"pythonpath={REPO} {REPO / 'tests'}",
         str(tmp_path)],
        cwd=tmp_path, capture_output=True, text=True, timeout=60,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert "1 error" in output, output
    assert "skipped" not in output, output
    assert "PostgreSQL is not reachable" in output, output
    assert "docker compose up -d --wait db" in output, output
