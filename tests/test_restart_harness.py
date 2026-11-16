"""Exercise restart evidence and failure cleanup without restarting Compose in pytest."""

from contextlib import contextmanager
from pathlib import Path

import psycopg
import pytest

from scripts import run_restart


@pytest.mark.dod7
@pytest.mark.parametrize("corrupt", [None, "ledger", "proposal", "history", "legacy"])
def test_restart_evidence_and_mismatch_cleanup(monkeypatch, capsys, corrupt):
    events = []
    databases = []
    fixtures = []
    original_database = run_restart.disposable_database
    original_server = run_restart.live_server

    @contextmanager
    def database():
        try:
            with original_database() as conninfo:
                databases.append(conninfo)
                yield conninfo
        finally:
            events.append("dropped")

    @contextmanager
    def server(conninfo, config=None):
        events.append("start")
        fixtures.append((config or {}).get("PRICE_FIXTURE", "default"))
        try:
            with original_server(conninfo, config=config) as url:
                yield url
        finally:
            events.append("stop")

    def restart():
        assert events == ["start", "stop"]
        events.append("restart")
        if corrupt == "ledger":
            with psycopg.connect(databases[0]) as conn:
                conn.execute("UPDATE ledger_transactions SET price_cents = 999, amount_cents = 7992"
                             " WHERE group_id = 2")
        elif corrupt == "proposal":
            with psycopg.connect(databases[0]) as conn:
                conn.execute("UPDATE proposals SET state = 'DRAFT'")
        elif corrupt == "history":
            with psycopg.connect(databases[0]) as conn:
                conn.execute("UPDATE scenarios SET results = results - 'history'")
        elif corrupt == "legacy":  # a rewritten legacy snapshot must be noticed
            with psycopg.connect(databases[0]) as conn:
                conn.execute("UPDATE scenarios SET results = jsonb_set(results, "
                             "'{current,cashCad}', '\"1.00\"') WHERE NOT results ? 'history'")

    monkeypatch.setattr(run_restart, "disposable_database", database)
    monkeypatch.setattr(run_restart, "live_server", server)
    monkeypatch.setattr(run_restart, "restart_database", restart)
    monkeypatch.setattr(run_restart, "wait_compose_ready", lambda: events.append("ready"))
    before = run_restart.demo_snapshot()
    assert run_restart.main() == (1 if corrupt else 0)
    assert run_restart.demo_snapshot() == before
    # Cleanup also runs when the before/after comparison fails.
    with pytest.raises(psycopg.OperationalError, match="does not exist"):
        psycopg.connect(databases[0])
    output = capsys.readouterr()
    assert "Before restart:" in output.out
    # Read failures stop before the after-state prints.
    assert ("After restart:" in output.out) == (corrupt not in {"proposal", "history",
                                                                 "legacy"})
    assert events == ["start", "stop", "restart", "start", "stop", "dropped", "ready"]
    # Saved on the demo fixture, read back on the default one (no recompute).
    assert fixtures == ["prices-demo-v2", "default"]
    if corrupt == "ledger":
        assert "state changed" in output.err
    elif corrupt == "proposal":
        assert "Read committed proposal failed" in output.err
    elif corrupt == "history":
        assert "Scenario lacks demo history" in output.err
    elif corrupt == "legacy":
        assert "Legacy scenario changed" in output.err
    else:
        assert not output.err


def test_restart_command_only_restarts_database_and_waits_for_health(monkeypatch):
    commands = []

    def run(command, **kwargs):
        assert kwargs["check"] is True
        assert kwargs["timeout"] <= 90
        commands.append(command)

    monkeypatch.setattr(run_restart.subprocess, "run", run)
    run_restart.restart_database()
    assert commands == [
        ["docker", "compose", "restart", "db"],
        ["docker", "compose", "up", "-d", "--wait", "--wait-timeout", "60",
         "--no-recreate", "db"],
    ]


def test_restart_is_standalone_and_documented():
    repo = Path(__file__).resolve().parents[1]
    assert "python3 scripts/run_restart.py" in (repo / "README.md").read_text()
    assert not (repo / "scripts/run_restart.py").name.startswith("test_")
