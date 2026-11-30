"""Real HTTP lost-update evidence, Chapter 7's unsafe control (ticket #13)."""

from pathlib import Path
import subprocess
import sys
import time

import pytest

from clearfolio.app import create_app
from clearfolio.db.proposals import PostgresProposalRepository
from race_harness import run_unsafe_control
from live_server import live_server, request_json


def test_production_composition_ignores_unsafe_config_and_environment(monkeypatch):
    # Only an explicit Python dependency can change persistence, never deployment config.
    monkeypatch.setenv("CLEARFOLIO_UNSAFE", "1")
    app = create_app({"UNSAFE": True, "PROPOSAL_REPOSITORY": "unsafe"})
    assert type(app.extensions["proposal_service"].repository) is PostgresProposalRepository
    sources = Path(__file__).resolve().parents[1] / "clearfolio"
    assert all("unsafe_adapter" not in p.read_text() for p in sources.rglob("*.py"))


@pytest.mark.dod2
def test_unsafe_control_over_http_preserves_demo_database(fresh_db, monkeypatch, capsys):
    import race_harness
    from clearfolio.db.seed import seed

    # The usual db-only Compose stack may have no demo tables yet. Use an
    # independently seeded disposable stand-in so this check cannot be vacuous.
    seed(fresh_db)

    def demo_url(name):
        assert name == "clearfolio"
        return fresh_db

    monkeypatch.setattr(race_harness, "database_url", demo_url)
    before = race_harness.demo_snapshot()
    assert len(before["users"]) == 8
    assert len(before["memberships"]) == 6
    assert len(before["portfolios"]) == 2
    assert len(before["holdings"]) == 1
    result = run_unsafe_control()
    assert race_harness.demo_snapshot() == before
    assert [response[0] for response in result["responses"]] == [201, 201]
    assert result["state"]["cashCents"] == 2000
    assert result["state"]["holdings"] == [("C", 8)]
    assert result["state"]["version"] == 1
    assert len(result["state"]["ledger"]) == 2
    assert result["state"]["ledgerImpliedCashCents"] == -6000
    output = capsys.readouterr().out
    assert output.count("HTTP 201") == 2
    assert "CAD160.00" in output
    assert "CAD20.00" in output
    assert "-CAD60.00" in output
    assert "Demo seed rows unchanged" in output


@pytest.mark.dod2
def test_missing_barrier_peer_fails_explicitly_without_writes(fresh_db, capfd):
    from clearfolio.db.seed import seed
    from race_harness import prepare_case, read_state

    seed(fresh_db)
    with live_server(fresh_db, unsafe=True, barrier_timeout=0.2) as url:
        cases = prepare_case(url)
        started = time.monotonic()
        status, body = request_json(url, cases[0]["path"], cases[0]["author"],
                                    cases[0]["body"], key="lonely")
        assert status == 500
        assert body["code"] == "INTERNAL_ERROR"
        assert time.monotonic() - started < 5
    captured = capfd.readouterr()
    assert '"status": 500' in captured.out
    assert "Unsafe commit barrier timed out" not in captured.err
    state = read_state(fresh_db)
    assert state["cashCents"] == 10000
    assert state["holdings"] == []
    assert state["version"] == 0
    assert state["ledger"] == []


def test_live_launcher_also_uses_production_adapter(fresh_db):
    from clearfolio.db.seed import seed
    from race_harness import prepare_case

    seed(fresh_db)
    with live_server(fresh_db) as url:
        case = prepare_case(url)[0]
        status, body = request_json(url, case["path"], case["author"], case["body"], key="safe")
        assert status == 201
        assert body["cashCad"] == "20.00"


@pytest.mark.dod2
@pytest.mark.dod1
def test_documented_race_command():
    result = subprocess.run([sys.executable, "tests/run_races.py"], text=True,
                            capture_output=True, timeout=40)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Unsafe control reproduced" in result.stdout
    assert "Demo seed rows unchanged" in result.stdout
    for number in (1, 2, 3):
        assert f"Protected case {number} passed" in result.stdout


@pytest.mark.dod1
@pytest.mark.parametrize("number", [1, 2, 3])
def test_protected_race_over_http(number, capsys):
    from race_harness import run_protected_case

    result = run_protected_case(number)
    state = result["state"]
    assert state["cashCents"] == state["ledgerImpliedCashCents"] == 2000
    assert state["holdings"] == state["ledgerImpliedHoldings"] == [("C", 8)]
    assert state["version"] == 1
    assert len(state["ledger"]) == 1
    assert len(state["keyOutcomes"]) == (1 if number == 3 else 2)
    output = capsys.readouterr().out
    assert f"Protected case {number} passed" in output
    assert "Author 1: HTTP" in output
    if number == 3:
        assert output.count("Author 1: HTTP") == 2
    else:
        assert "Author 2: HTTP" in output
    assert "Final state:" in output and "Demo seed rows unchanged" in output


def test_race_command_exits_nonzero_when_an_expectation_fails(monkeypatch, capsys):
    import race_harness
    from run_races import main

    def failed_control():
        raise AssertionError("Lost update was not reproduced")

    monkeypatch.setattr(race_harness, "run_unsafe_control", failed_control)
    assert main() == 1
    assert "Race harness FAILED: Lost update was not reproduced" in capsys.readouterr().err


def test_race_command_exits_nonzero_when_a_protected_case_fails(monkeypatch, capsys):
    import race_harness
    from run_races import main

    def failed_case(number):
        raise AssertionError(f"Protected case {number} failed")

    monkeypatch.setattr(race_harness, "run_unsafe_control", lambda: None)
    monkeypatch.setattr(race_harness, "run_protected_case", failed_case)
    assert main() == 1
    assert "Race harness FAILED: Protected case 1 failed" in capsys.readouterr().err
