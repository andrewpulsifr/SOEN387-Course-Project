"""Chapter 2 listing 2.3, extended to every declared operation/status pair.

Only HTTP responses count as exercised. Infrastructure errors that cannot be
produced by a healthy service have explicit, operation-specific exemptions.
"""

from importlib.metadata import version
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import platform
import subprocess
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

from clearfolio.db.migrate import migrate
from clearfolio.db.seed import seed
from contract import load_contract, validate_response
from dbfixtures import disposable_database
from live_server import live_server, request_json, wait_scenario

HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
IN_PROCESS_EVIDENCE = "covered in-process by #3, #6, #7 and #15"
NAMED_EXEMPTIONS = {
    ("get", "/groups/{g}/portfolio/history", "500"): "INTERNAL_ERROR",
    ("get", "/groups/{g}/portfolio/history", "503"): "SERVICE_UNAVAILABLE",
    ("get", "/groups/{g}/proposals/{p}/receipt", "500"): "INTERNAL_ERROR",
    ("get", "/groups/{g}/proposals/{p}/receipt", "503"): "SERVICE_UNAVAILABLE",
    ("get", "/groups/{g}/proposals/{p}/revisions", "500"): "INTERNAL_ERROR",
    ("get", "/groups/{g}/proposals/{p}/revisions", "503"): "SERVICE_UNAVAILABLE",
    ("post", "/groups/{g}/proposals/{p}/revisions", "500"): "INTERNAL_ERROR",
    ("post", "/groups/{g}/proposals/{p}/revisions", "503"): "SERVICE_UNAVAILABLE",
    ("get", "/groups/{g}/proposals", "500"): "INTERNAL_ERROR",
    ("get", "/groups/{g}/proposals", "503"): "SERVICE_UNAVAILABLE",
    ("post", "/groups/{g}/proposals/{p}/reviews", "500"): "INTERNAL_ERROR",
    ("post", "/groups/{g}/proposals/{p}/reviews", "503"): "SERVICE_UNAVAILABLE",
    ("post", "/groups/{g}/proposals", "500"): "INTERNAL_ERROR",
    ("post", "/groups/{g}/proposals", "503"): "SERVICE_UNAVAILABLE",
    ("get", "/groups/{g}/portfolio", "500"): "INTERNAL_ERROR",
    ("get", "/groups/{g}/portfolio", "503"): "SERVICE_UNAVAILABLE",
    ("get", "/groups/{g}/proposals/{p}", "500"): "INTERNAL_ERROR",
    ("get", "/groups/{g}/proposals/{p}", "503"): "SERVICE_UNAVAILABLE",
    ("post", "/groups/{g}/proposals/{p}/scenarios", "500"): "INTERNAL_ERROR",
    ("post", "/groups/{g}/proposals/{p}/scenarios", "503"): "SERVICE_UNAVAILABLE",
    ("get", "/groups/{g}/scenarios/{s}", "500"): "INTERNAL_ERROR",
    ("get", "/groups/{g}/scenarios/{s}", "503"): "SERVICE_UNAVAILABLE",
    ("post", "/groups/{g}/proposals/{p}/commit", "500"): "INTERNAL_ERROR",
    ("post", "/groups/{g}/proposals/{p}/commit", "503"): "SERVICE_UNAVAILABLE",
    ("get", "/health/ready", "503"): "NOT_READY",
}


def coverage_diff(spec, exercised, exemptions=NAMED_EXEMPTIONS):
    """Return (untested, exempt) pairs from the contract, never from the checks.

    Each pair is (lowercase HTTP method, contract path template, status string).
    Path-item metadata is ignored; any new HTTP operation or status is required
    unless its exact tuple has been explicitly named as an exemption.
    """
    declared = {
        (method, path, str(status))
        for path, item in spec["paths"].items()
        for method, operation in item.items()
        if method in HTTP_METHODS
        for status in operation["responses"]
    }
    exempt = declared & set(exemptions)
    return declared - set(exercised) - exempt, exempt


class LiveChecks:
    """Record coverage only after the HTTP status and JSON body both validate."""

    def __init__(self, url):
        self.url = url
        self.exercised = set()

    def check(self, method, template, path, expected, *, subject=None, body=None,
              key=None, code=None):
        label = f"{method.upper()} {template} {expected}"
        try:
            status, response = request_json(self.url, path, subject, body, key)
            if status != expected:
                raise AssertionError(f"expected HTTP {expected}, got {status}: {response}")
            validate_response(method, template, status, response)
            if code is not None and response["code"] != code:
                raise AssertionError(f"expected {code}, got {response['code']}")
        except Exception as error:
            print(f"FAIL {label}: {error}", flush=True)
            raise
        self.exercised.add((method, template, str(status)))
        print(f"PASS {label}" + (f" {code}" if code else ""), flush=True)
        return response


def exercise(checks):
    """Set up business states only through HTTP, using the unchanged demo seed."""
    create = "/groups/{g}/proposals"
    portfolio = "/groups/{g}/portfolio"
    history = portfolio + "/history"
    proposal = create + "/{p}"
    scenarios = proposal + "/scenarios"
    scenario = "/groups/{g}/scenarios/{s}"
    commit = proposal + "/commit"
    review = proposal + "/reviews"
    revisions = proposal + "/revisions"
    receipt = proposal + "/receipt"
    trade = {"side": "BUY", "securityId": "C", "quantity": 1}
    member, approver, outsider = "g2-member", "g2-approver1", "g2-outsider"
    check = checks.check

    for endpoint in ("/health/live", "/health/ready"):
        check("get", endpoint, endpoint, 200)

    # Every group operation must authenticate and hide a non-member's resources.
    for method, template, path, body in (
        ("post", create, "/groups/2/proposals", trade),
        ("get", create, "/groups/2/proposals", None),
        ("post", review, "/groups/2/proposals/1/reviews", {"verdict": "APPROVE"}),
        ("get", portfolio, "/groups/2/portfolio", None),
        ("get", history, "/groups/2/portfolio/history", None),
        ("get", proposal, "/groups/2/proposals/1", None),
        ("get", revisions, "/groups/2/proposals/1/revisions", None),
        ("get", receipt, "/groups/2/proposals/1/receipt", None),
        ("post", revisions, "/groups/2/proposals/1/revisions", {"expectedRevision": 1, **trade}),
        ("post", scenarios, "/groups/2/proposals/1/scenarios", {}),
        ("get", scenario, "/groups/2/scenarios/1", None),
        ("post", commit, "/groups/2/proposals/1/commit",
         {"scenarioId": 1, "expectedVersion": 0}),
    ):
        check(method, template, path, 401, body=body, code="UNAUTHORIZED")
        check(method, template, path, 404, subject=outsider, body=body, code="NOT_FOUND")

    check("post", create, "/groups/2/proposals", 400, subject=member,
          body={}, code="INVALID_REQUEST")
    check("post", create, "/groups/2/proposals", 422, subject=member,
          body={**trade, "securityId": "UNKNOWN"}, code="INVALID_TRADE")
    check("get", portfolio, "/groups/2/portfolio", 200, subject=member)
    check("get", history, "/groups/2/portfolio/history", 200, subject=member)
    check("get", create, "/groups/2/proposals?author=other", 400, subject=member,
          code="INVALID_REQUEST")
    check("get", create, "/groups/2/proposals?author=me", 200, subject=member)

    drafted = check("post", create, "/groups/2/proposals", 201, subject=member, body=trade,
                    key="draft")
    replay = check("post", create, "/groups/2/proposals", 201, subject=member, body=trade,
                   key="draft")
    assert replay == drafted
    check("post", create, "/groups/2/proposals", 409, subject=approver, body=trade,
          key="draft", code="IDEMPOTENCY_KEY_REUSED")
    path = f"/groups/2/proposals/{drafted['proposalId']}"
    check("get", proposal, path, 200, subject=member)
    check("post", review, path + "/reviews", 403, subject=member,
          body={"verdict": "APPROVE"}, code="FORBIDDEN")
    check("post", review, path + "/reviews", 400, subject=approver,
          body={"verdict": "REQUEST_CHANGES"}, code="INVALID_REQUEST")
    check("post", review, path + "/reviews", 409, subject=approver,
          body={"verdict": "APPROVE"}, code="SCENARIO_NOT_READY")
    check("post", scenarios, path + "/scenarios", 400, subject=member,
          body={"extra": True}, code="INVALID_REQUEST")
    accepted = check("post", scenarios, path + "/scenarios", 202, subject=member, body={}, key="analysis")
    assert check("post", scenarios, path + "/scenarios", 202, subject=member,
                 body={}, key="analysis") == accepted
    check("post", scenarios, path + "/scenarios", 409, subject=approver,
          body={}, key="analysis", code="IDEMPOTENCY_KEY_REUSED")
    wait_scenario(checks.url, accepted, member)
    ready = check("get", scenario, accepted["statusUrl"], 200, subject=member)
    if ready["status"] != "READY":
        raise AssertionError(f"Scenario must finish READY: {ready}")
    terms = {"scenarioId": accepted["scenarioId"], "expectedVersion": ready["portfolioVersion"]}
    check("post", review, path + "/reviews", 200, subject=approver,
          body={"verdict": "APPROVE"}, key="review")
    check("post", commit, path + "/commit", 400, subject=member,
          body=terms, code="INVALID_REQUEST")  # required key omitted
    check("post", commit, path + "/commit", 403, subject=approver,
          body=terms, key="member", code="FORBIDDEN")
    check("post", commit, path + "/commit", 422, subject=member,
          body={**terms, "scenarioId": 2**63}, key="out-of-range", code="INVALID_TRADE")
    applied = check("post", commit, path + "/commit", 201, subject=member, body=terms, key="first")
    assert check("get", receipt, path + "/receipt", 200, subject=approver) == {
        "receipt": applied, "scenarioId": accepted["scenarioId"]}
    check("post", commit, path + "/commit", 409, subject=member,
          body=terms, key="second", code="PROPOSAL_ALREADY_COMMITTED")
    check("post", scenarios, path + "/scenarios", 409, subject=member,
          body={}, code="PROPOSAL_ALREADY_COMMITTED")

    drafted = check("post", create, "/groups/2/proposals", 201, subject=member, body=trade)
    path = f"/groups/2/proposals/{drafted['proposalId']}"
    check("get", revisions, path + "/revisions", 200, subject=member)
    check("post", revisions, path + "/revisions", 403, subject=approver,
          body={"expectedRevision": 1, **trade}, code="FORBIDDEN")
    check("post", revisions, path + "/revisions", 400, subject=member,
          body=trade, code="INVALID_REQUEST")
    check("post", revisions, path + "/revisions", 422, subject=member,
          body={"expectedRevision": 1, **trade, "securityId": "UNKNOWN"}, code="INVALID_TRADE")
    changed = {"expectedRevision": 1, **trade, "quantity": 2}
    saved = check("post", revisions, path + "/revisions", 200, subject=member,
                  body=changed, key="edit")
    assert saved["revision"] == 2
    assert check("post", revisions, path + "/revisions", 200, subject=member,
                 body=changed, key="edit") == saved
    check("post", revisions, path + "/revisions", 409, subject=member,
          body=changed, key="stale-edit", code="STALE_REVISION")
    check("post", scenarios, path + "/scenarios", 409, subject=member,
          body={}, code="REVISION_REQUIRED")


def describe_revision(root):
    """Commit id plus a dirty flag, or a plain note when there is no git checkout (a submission zip)."""
    try:
        revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, text=True,
                                  capture_output=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=root, text=True,
                               capture_output=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown (not a git checkout)"
    return revision + (" (dirty)" if dirty else "")


def exercise_demo(url, exercised, *, enabled):
    """Cover demo-only statuses over HTTP with a real host-only cookie jar."""
    opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def check(method, path, expected, data=None, headers=None):
        request = Request(url + path, method=method.upper(), headers=headers or {},
                          data=json.dumps(data).encode() if data is not None else None)
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            response = opener.open(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            body = response.read()
            assert response.status == expected, (method, path, response.status, body)
            assert response.headers["Cache-Control"] == "no-store"
            if expected != 204:
                validate_response(method, path, expected, json.loads(body))
            else:
                assert body == b""
        exercised.add((method, path, str(expected)))
        print(f"PASS {method.upper()} {path} {expected}", flush=True)

    routes = [("get", "/demo/info"), ("get", "/demo/bootstrap"),
              ("post", "/demo/session"), ("delete", "/demo/session")]
    if not enabled:
        for method, path in routes:
            check(method, path, 404)
        return
    check("get", "/demo/info", 200)
    for method, path in routes:
        check(method, path, 403, headers={"Origin": "http://foreign.example"})
    check("get", "/demo/bootstrap", 401)
    check("post", "/demo/session", 400, {})
    check("post", "/demo/session", 401, {"username": "unknown", "passcode": "invalid"})
    check("post", "/demo/session", 204, {"username": "g1-member", "passcode":
          json.loads(os.environ["CLEARFOLIO_DEMO_PASSCODES"])["g1-member"]})
    check("get", "/demo/bootstrap", 200)
    check("delete", "/demo/session", 204)
    check("get", "/demo/bootstrap", 401)


def print_header(command):
    root = Path(__file__).resolve().parents[1]
    packages = ("Flask", "gunicorn", "psycopg", "jsonschema", "PyYAML", "PyJWT")
    print("ClearFolio live conformance (Chapter 2)", flush=True)
    print(f"Command: {command}", flush=True)
    print(f"Revision: {describe_revision(root)}", flush=True)
    print("Versions: Python " + platform.python_version() + ", "
          + ", ".join(f"{name} {version(name)}" for name in packages)
          + f", contract {load_contract()['info']['version']}", flush=True)


def run_conformance(command="python3 tests/run_conformance.py"):
    """Launch the production service on a disposable DB; return success/failure."""
    print_header(command)
    exercised = set()
    failed = False
    try:
        with disposable_database() as conninfo:
            migrate(conninfo)
            seed(conninfo)
            with live_server(conninfo) as url:
                checks = LiveChecks(url)
                exercised = checks.exercised
                exercise(checks)
                exercise_demo(url, exercised, enabled=False)
            with live_server(conninfo, config={"DEMO_MODE": True}, analysis=False) as url:
                exercise_demo(url, exercised, enabled=True)
    except Exception as error:
        print(f"FAIL live conformance: {error}", flush=True)
        failed = True
    missing, exempt = coverage_diff(load_contract(), exercised)
    for method, path, status in sorted(exempt):
        code = NAMED_EXEMPTIONS[(method, path, status)]
        evidence = ("covered in-process by #51 tests/test_portfolio_history.py"
                    if path.endswith("/portfolio/history") else
                    "covered in-process by #49 tests/test_revisions.py"
                    if path.endswith("/revisions") else
                    "covered by #50 tests/test_proposal_receipts.py"
                    if path.endswith("/receipt") else IN_PROCESS_EVIDENCE)
        print(f"EXEMPT {method.upper()} {path} {status} {code}: {evidence}", flush=True)
    for method, path, status in sorted(missing):
        print(f"FAIL UNTESTED {method.upper()} {path} {status}", flush=True)
    print(f"Coverage: exercised={len(exercised)}, exempt={len(exempt)}, untested={len(missing)}",
          flush=True)
    return not failed and not missing
