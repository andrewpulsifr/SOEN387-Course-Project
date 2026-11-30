"""The service applies migrations at startup, before serving (ticket #5)."""

from pathlib import Path

import psycopg
import pytest
from flask import Flask

from clearfolio.wsgi import build_app

REPO = Path(__file__).resolve().parent.parent


@pytest.mark.dod7
def test_startup_migrates_before_returning_the_app(empty_database, monkeypatch):
    monkeypatch.setenv("CLEARFOLIO_DATABASE_URL", empty_database)
    app = build_app()
    assert isinstance(app, Flask)
    with psycopg.connect(empty_database) as conn:
        assert conn.execute("SELECT count(*) FROM schema_migrations").fetchone() == (5,)


def test_container_serves_through_the_migrating_entrypoint():
    dockerfile = (REPO / "Dockerfile").read_text(encoding="utf-8")
    assert '"clearfolio.wsgi:build_app()"' in dockerfile
