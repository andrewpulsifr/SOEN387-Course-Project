"""Chapter 2 live conformance and contract coverage accounting (#16)."""

from copy import deepcopy
import io
import json
import subprocess
import sys

import pytest

from contract import load_contract
from conformance import NAMED_EXEMPTIONS, coverage_diff


@pytest.mark.dod5
def test_coverage_diff_reports_new_status_and_new_operation_without_exempting_them():
    original = load_contract()
    observed = {
        (method, path, str(status))
        for path, item in original["paths"].items()
        for method, operation in item.items()
        if method in {"get", "post", "delete"}
        for status in operation["responses"]
    } - NAMED_EXEMPTIONS.keys()
    extended = deepcopy(original)
    extended["paths"]["/health/live"]["get"]["responses"]["418"] = {}
    # Future 500s must not silently inherit the current operations' exemptions.
    extended["paths"]["/new"] = {"get": {"responses": {"500": {}}}}

    missing, exempt = coverage_diff(extended, observed)

    assert missing == {("get", "/health/live", "418"), ("get", "/new", "500")}
    assert exempt == set(NAMED_EXEMPTIONS)
    assert ("get", "/health/ready", "503") in exempt


@pytest.mark.dod5
def test_documented_conformance_command_covers_the_live_contract():
    result = subprocess.run([sys.executable, "tests/run_conformance.py"],
                            text=True, capture_output=True, timeout=40)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Command: python3 tests/run_conformance.py" in result.stdout
    assert "Revision:" in result.stdout and "Versions:" in result.stdout
    assert "untested=0" in result.stdout
    assert "EXEMPT GET /health/ready 503 NOT_READY" in result.stdout
    assert "covered in-process by #3, #6, #7 and #15" in result.stdout
    assert ("EXEMPT GET /groups/{g}/portfolio/history 503 SERVICE_UNAVAILABLE: "
            "covered in-process by #51 tests/test_portfolio_history.py") in result.stdout


@pytest.mark.dod5
@pytest.mark.parametrize("status,body", [
    (200, {"status": "wrong-shape"}),
    (401, {"code": "UNAUTHORIZED", "message": "Unexpected authentication"}),
])
def test_command_fails_for_http_mismatch_and_does_not_count_it_as_coverage(
        monkeypatch, capsys, status, body):
    from run_conformance import main

    # Replace only the network boundary. Let database/process lifecycles and
    # the real schema validator run, including the launcher's readiness probe.
    def response(request, timeout):
        ready = request.full_url.endswith("/health/ready")
        result = io.BytesIO(json.dumps({"status": "ready"} if ready else body).encode())
        result.status = 200 if ready else status
        return result

    monkeypatch.setattr("live_server.urlopen", response)
    assert main() == 1
    output = capsys.readouterr().out
    assert "FAIL GET /health/live 200" in output
    assert "FAIL UNTESTED GET /health/live 200" in output
    assert "exercised=0" in output


@pytest.mark.dod5
def test_header_reports_unknown_revision_outside_a_git_checkout(monkeypatch, capsys):
    # The submission zip is not a git checkout; the harness must still run.
    import conformance

    def no_git(args, **kwargs):
        raise subprocess.CalledProcessError(128, args)

    monkeypatch.setattr(conformance.subprocess, "run", no_git)
    conformance.print_header("python3 tests/run_conformance.py")
    assert "Revision: unknown (not a git checkout)" in capsys.readouterr().out
