"""The real demo launcher, driven end to end against a disposable project (#24).

Course: Ch. 6 §6.9 and Assignment 2's `tests/run_restart.py` (persistent data
survives a restart, nothing is reseeded), extended to a dedicated Compose
project: a normal relaunch keeps the demo volume and replaces only the API,
`--fresh` resets only that project, and the ordinary project's containers,
database rows and `.env` stay exactly as they were. Chromium drives the page
at the origin the launcher discovered.

The launch case builds the demo image from this checkout first (`--prepare`,
Docker layer cache) so it exercises the current code. Rows LA-01 to LA-04 of
`docs/control-inventory.md` are executed here. Ticket #30 adds LA-05 to
LA-07: an offline rehearsal on the prepared images (no pull or build event),
Chromium with no external name resolution running the whole workflow, and a
relaunch that keeps the saved scenario unchanged. Nothing is skipped.
"""

from contextlib import closing
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import uuid
from urllib.error import HTTPError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen

import psycopg
import pytest

try:
    import pytest_playwright  # noqa: F401 (the plugin supplies the page fixture)
    from playwright.sync_api import Error as PlaywrightError, expect
except ImportError as exc:  # pragma: no cover - exercised only on a broken setup
    pytest.fail(f"Browser tests need the pinned Playwright stack ({exc}).", pytrace=False)

from clearfolio.db.seed import seed
from conftest import TEST_ENV
from live_server import live_server
from test_browser_swagger import CAPTURE_OPTIONS
from test_browser_workspace import shown_portfolio

REPO = Path(__file__).resolve().parent.parent
LAUNCHER = REPO / "scripts" / "demo.py"


def load_launcher():
    spec = importlib.util.spec_from_file_location("clearfolio_demo_launcher", LAUNCHER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def free_port():
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def launcher(*args, timeout=600):
    return subprocess.run([sys.executable, str(LAUNCHER), *args], cwd=REPO,
                          capture_output=True, text=True, timeout=timeout)


def database_url(port_or_url, name="clearfolio"):
    if isinstance(port_or_url, int):
        return f"postgresql://clearfolio:clearfolio@127.0.0.1:{port_or_url}/{name}"
    parts = urlsplit(port_or_url)
    return urlunsplit(parts._replace(path="/" + name))


def snapshot(url):
    """Every demo-relevant row of a database, or why it could not be read."""
    try:
        with psycopg.connect(url, connect_timeout=5) as conn:
            return {table: conn.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                    for table in ("portfolios", "holdings", "proposals", "scenarios",
                                  "ledger_transactions")}
    except psycopg.OperationalError as error:
        return f"unreachable: {type(error).__name__}"
    except psycopg.Error as error:  # reachable, but not migrated (API never started)
        return f"no tables: {type(error).__name__}"


def ordinary_project_state():
    """The ordinary project's containers (id, start time), data and .env bytes."""
    ids = subprocess.run(["docker", "compose", "-f", str(REPO / "compose.yaml"), "ps", "-aq"],
                         cwd=REPO, capture_output=True, text=True).stdout.split()
    started = subprocess.run(
        ["docker", "inspect", "-f", "{{.Id}} {{.State.StartedAt}}", *ids],
        capture_output=True, text=True).stdout.split("\n") if ids else []
    env_file = REPO / ".env"
    env_hash = hashlib.sha256(env_file.read_bytes()).hexdigest() if env_file.exists() else None
    return {"containers": sorted(filter(None, started)), "env": env_hash,
            "data": snapshot(database_url(TEST_ENV["CLEARFOLIO_DATABASE_URL"]))}


def ready_origin(result):
    assert result.returncode == 0, result.stderr
    match = re.search(r"ClearFolio demo ready at (http://127\.0\.0\.1:\d+)/", result.stdout)
    assert match, result.stdout
    return match.group(1)


def bootstrap(page, origin):
    body = page.request.get(origin + "/demo/bootstrap").json()
    return body["launchId"], {p["subject"]: p["token"] for p in body["profiles"]}


def commit_sell_one_a(page, origin, tokens):
    """A real portfolio change through the API with the launch's own tokens."""
    def post(path, subject, data, key=None):
        headers = {"Authorization": "Bearer " + tokens[subject]}
        if key:
            headers["Idempotency-Key"] = key
        response = page.request.post(origin + path, headers=headers, data=data)
        return response.status, response.json()

    status, proposal = post("/groups/1/proposals", "g1-member",
                            {"side": "SELL", "securityId": "A", "quantity": 1})
    assert status == 201
    path = f"/groups/1/proposals/{proposal['proposalId']}"
    status, accepted = post(path + "/scenarios", "g1-member", {})
    assert status == 202
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        response = page.request.get(origin + accepted["statusUrl"], headers={
            "Authorization": "Bearer " + tokens["g1-member"]})
        if response.json()["status"] in {"READY", "FAILED"}:
            break
        time.sleep(0.02)
    assert response.json()["status"] == "READY"
    assert post(path + "/reviews", "g1-approver1", {"verdict": "APPROVE"})[0] == 200
    status, _ = post(path + "/commit", "g1-member",
                     {"scenarioId": accepted["scenarioId"], "expectedVersion": 0}, key="la-01")
    assert status == 201


@pytest.fixture
def demo_project():
    project = f"clearfolio-demo-test-{uuid.uuid4().hex[:8]}"
    yield project
    subprocess.run(["docker", "compose", "-p", project, "-f", str(REPO / "compose.demo.yaml"),
                    "down", "-v", "--remove-orphans"], cwd=REPO, capture_output=True,
                   env={**os.environ, "CLEARFOLIO_DEMO_TOKEN_SECRET": "teardown",
                        "CLEARFOLIO_DEMO_LAUNCH_ID": "teardown"})


def test_listener_check_refuses_a_healthy_service_that_is_not_this_launch(fresh_db):
    module = load_launcher()
    seed(fresh_db)
    with live_server(fresh_db) as ordinary:  # healthy, but demo mode off
        assert module.verify_listener(ordinary, "any") is False
    with live_server(fresh_db, config={"DEMO_MODE": True, "DEMO_LAUNCH_ID": "abc"}) as demo:
        assert module.verify_listener(demo, "other-launch") is False
        assert module.verify_listener(demo, "abc") is True
    assert module.verify_listener(f"http://127.0.0.1:{free_port()}", "abc") is False


def test_launcher_refuses_a_project_outside_the_demo_namespace():
    result = launcher("--fresh", "--project", "soen387_cours_project", "--no-open")
    assert result.returncode == 2
    assert "--project must start with clearfolio-demo" in result.stderr


@pytest.mark.browser
def test_launcher_preserves_refreshes_and_resets_only_its_own_project(
    page, demo_project, pytestconfig, browser_name,
):
    assert browser_name == "chromium"
    for option in CAPTURE_OPTIONS:
        assert pytestconfig.getoption(option) == "off", f"--{option} must stay off"
    ordinary_before = ordinary_project_state()
    # The ordinary PostgreSQL server must be reachable, or the comparison proves nothing.
    assert not str(ordinary_before["data"]).startswith("unreachable"), ordinary_before["data"]
    api_port, db_port = free_port(), free_port()
    ports = ("--api-port", str(api_port), "--db-port", str(db_port))

    prepared = launcher("--prepare", "--project", demo_project)
    assert prepared.returncode == 0, prepared.stderr

    # LA-01: a fresh launch publishes its own origin, seeds, and opens as g1-member.
    first = launcher("--fresh", "--no-open", "--project", demo_project, *ports)
    origin = ready_origin(first)
    assert origin == f"http://127.0.0.1:{api_port}"
    with page.expect_response(origin + "/groups/1/portfolio") as info:
        page.goto(origin + "/")
    assert info.value.status == 200
    expect(page.locator("#profile")).to_have_value("g1-member")
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 100.00")
    assert shown_portfolio(page) == ("CAD 100.00", 0, [("A", 1)], False)
    first_launch, first_tokens = bootstrap(page, origin)
    assert sorted(first_tokens) == sorted(
        f"g{g}-{s}" for g in (1, 2) for s in ("member", "approver1", "approver2", "outsider"))
    for token in first_tokens.values():
        assert token not in first.stdout + first.stderr
    commit_sell_one_a(page, origin, first_tokens)
    with page.expect_response(origin + "/groups/1/portfolio"):
        page.click("#refresh-portfolio")
    expect(page.locator("#portfolio-cash")).to_have_text("CAD 200.00")
    demo_db = database_url(db_port)
    changed = snapshot(demo_db)
    assert [row[1:3] for row in changed["portfolios"]] == [(20000, 1), (10000, 0)]
    assert len(changed["ledger_transactions"]) == 1

    # LA-02: rerunning recreates only the API; old tokens are refused (expected
    # error demo), and a reload receives the new ones over the kept data.
    second = launcher("--no-open", "--project", demo_project, *ports)
    assert ready_origin(second) == origin
    with page.expect_response(origin + "/groups/1/portfolio") as info:
        page.click("#refresh-portfolio")
    assert info.value.status == 401
    expect(page.locator("#portfolio-error-heading")).to_have_text(
        "401 UNAUTHORIZED: credential rejected")
    expect(page.locator("#portfolio-error-text")).to_contain_text("rerun python3 scripts/demo.py")
    expect(page.locator("#portfolio-view")).to_be_hidden()
    with page.expect_response(origin + "/groups/1/portfolio") as info:
        page.reload()
    assert info.value.status == 200
    assert shown_portfolio(page) == ("CAD 200.00", 1, [], True)
    second_launch, second_tokens = bootstrap(page, origin)
    assert second_launch != first_launch
    assert set(second_tokens.values()).isdisjoint(first_tokens.values())
    assert snapshot(demo_db) == changed

    # LA-03: --fresh resets only this project's data back to the seed.
    third = launcher("--fresh", "--no-open", "--project", demo_project, *ports)
    assert ready_origin(third) == origin
    assert "Fresh start: deleting only the " + demo_project in third.stdout
    with page.expect_response(origin + "/groups/1/portfolio") as info:
        page.reload()
    assert info.value.status == 200
    assert shown_portfolio(page) == ("CAD 100.00", 0, [("A", 1)], False)
    reset = snapshot(demo_db)
    assert [row[1:3] for row in reset["portfolios"]] == [(10000, 0), (10000, 0)]
    assert reset["ledger_transactions"] == [] and reset["proposals"] == []

    # LA-04 (expected error demo): an API port held by another program is
    # reported as a conflict; no origin is announced or opened.
    with closing(socket.socket()) as blocker:
        blocker.bind(("127.0.0.1", 0))
        blocker.listen()
        busy = blocker.getsockname()[1]
        conflict = launcher("--no-open", "--project", demo_project,
                            "--api-port", str(busy), "--db-port", str(db_port))
    assert conflict.returncode == 1
    assert "Port conflict" in conflict.stderr
    assert "ready at" not in conflict.stdout

    # The ordinary project: same containers, same start times, same rows, same .env.
    assert ordinary_project_state() == ordinary_before


# ---- ticket #30: offline rehearsal of the packaged demo ----

# Chromium cannot resolve any host name: external networking is unavailable to
# the browser for the whole run. The loopback origin is an IP literal.
NO_EXTERNAL_DNS = "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"
_LAUNCHER = load_launcher()
IMAGES = (_LAUNCHER.API_IMAGE, _LAUNCHER.DB_IMAGE)
NARROW, DESKTOP = {"width": 390, "height": 844}, {"width": 1280, "height": 900}


def demo_compose(project, *args):
    env = {**os.environ, "CLEARFOLIO_DEMO_TOKEN_SECRET": "inspect-only",
           "CLEARFOLIO_DEMO_LAUNCH_ID": "inspect-only"}
    return subprocess.run(["docker", "compose", "-p", project, "-f",
                           str(REPO / "compose.demo.yaml"), *args], cwd=REPO, env=env,
                          capture_output=True, text=True, timeout=60, check=True).stdout.strip()


def image_ids():
    return {image: subprocess.run(["docker", "image", "inspect", "-f", "{{.Id}}", image],
                                  capture_output=True, text=True, check=True).stdout.strip()
            for image in IMAGES}


def image_events(since, until):
    """Docker image events (pull, build, tag, load ...) between two Unix times."""
    out = subprocess.run(["docker", "events", "--since", f"{since:.3f}", "--until",
                          f"{until:.3f}", "--filter", "type=image", "--format",
                          "{{.Action}} {{.Actor.ID}}"],
                         capture_output=True, text=True, timeout=60, check=True).stdout
    return [line for line in out.splitlines() if line.strip()]


def image_files():
    """Top-level /app entries and the SHA-256 of each served frontend file in the image."""
    script = ("import hashlib, json, os, pathlib; app = pathlib.Path('/app'); "
              "print(json.dumps([sorted(os.listdir(app)), {p.name: hashlib.sha256("
              "p.read_bytes()).hexdigest() for p in (app / 'frontend').iterdir()}]))")
    out = subprocess.run(["docker", "run", "--rm", "--network", "none", "--entrypoint",
                          "python", IMAGES[0], "-c", script],
                         capture_output=True, text=True, timeout=120, check=True).stdout
    return json.loads(out)


def http_get(url, host=None):
    request = Request(url, headers={"Host": host} if host else {})
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, dict(response.headers), json.load(response)
    except HTTPError as error:
        return error.code, dict(error.headers), json.load(error)


def watch(tab, origin, seen):
    """Sanitized evidence: console errors, failed requests and method/path/status only."""
    tab.on("console", lambda m: m.type == "error" and seen["console"].append(m.text))
    tab.on("requestfailed", lambda r: seen["failed"].append(r.url))
    tab.on("response", lambda r: seen["network"].append(
        (r.request.method, r.url.removeprefix(origin), r.status)))


def narrow_and_back(tab, shots, name):
    tab.screenshot(path=shots / f"{name}-desktop.png", full_page=True)
    tab.set_viewport_size(NARROW)
    assert tab.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth"), name
    tab.screenshot(path=shots / f"{name}-narrow.png", full_page=True)
    tab.set_viewport_size(DESKTOP)


@pytest.mark.browser
def test_offline_rehearsal_runs_the_whole_workflow_on_prepared_images(
    browser_type, browser_type_launch_args, demo_project, pytestconfig, tmp_path,
):
    from test_browser_analysis import analyze, open_page, saved
    from test_browser_commit import (PLANNED, commit_ok, commit_refused, expect_receipt,
                                     ledger_rows, reread_as)
    from test_browser_history import expect_charts, expect_literals
    from test_browser_proposals import create
    from test_browser_stale import STALE_LABEL
    from test_browser_workspace import assert_no_token_leak, portfolio_rows

    for option in CAPTURE_OPTIONS:
        assert pytestconfig.getoption(option) == "off", f"--{option} must stay off"
    ordinary_before = ordinary_project_state()
    assert not str(ordinary_before["data"]).startswith("unreachable"), ordinary_before["data"]
    api_port, db_port = free_port(), free_port()
    ports = ("--api-port", str(api_port), "--db-port", str(db_port))
    shots = tmp_path / "screens"
    shots.mkdir()

    # Online, once: images prepared (the browser was installed with the test stack).
    prepared = launcher("--prepare", "--project", demo_project)
    assert prepared.returncode == 0, prepared.stderr
    images = image_ids()
    time.sleep(1.1)  # keep the preparation's image events out of the launch window

    # LA-05: the launch uses only prepared images: no pull, build or tag event,
    # the same image ids, loopback-only bindings and the image's own frontend files.
    since = time.time()
    started = int(time.time())
    first = launcher("--fresh", "--no-open", "--project", demo_project, *ports)
    origin = ready_origin(first)
    ended = int(time.time())
    assert image_events(since, time.time()) == []
    assert image_ids() == images
    for service, port in (("api", 8000), ("db", 5432)):
        assert demo_compose(demo_project, "port", service, str(port)).startswith("127.0.0.1:")
    entries, served = image_files()
    assert {"clearfolio", "contracts", "frontend"} <= set(entries)
    assert not {"_internal", "tests", "scripts", "docs", ".env"} & set(entries), entries
    assert served == {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (REPO / "frontend").iterdir()}
    status, headers, body = http_get(origin + "/demo/bootstrap")
    assert status == 200 and "no-store" in headers["Cache-Control"]
    assert started + 3600 - 2 <= body["expiresAt"] <= ended + 3600 + 2  # one hour from launch
    tokens = {p["subject"]: p["token"] for p in body["profiles"]}
    status, _, refused = http_get(origin + "/demo/bootstrap", host="example.com")
    assert status == 404 and "profiles" not in refused  # loopback Host names only
    demo_db = database_url(db_port)

    # LA-06: Chromium with no external name resolution, every non-origin request
    # aborted and recorded, runs the whole workflow over the real API.
    browser = browser_type.launch(**{**browser_type_launch_args, "args": [
        *browser_type_launch_args.get("args", []), NO_EXTERNAL_DNS]})
    try:
        context = browser.new_context(viewport=DESKTOP)
        probe = context.new_page()
        with pytest.raises(PlaywrightError, match="ERR_NAME_NOT_RESOLVED"):
            probe.goto("https://example.com/", timeout=15000)
        probe.close()
        external = []

        def gate(route):
            if route.request.url.startswith(origin + "/"):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        context.route("**/*", gate)
        seen = {"console": [], "failed": [], "network": []}
        tab_a = context.new_page()
        watch(tab_a, origin, seen)
        open_page(tab_a, origin)
        expect(tab_a.locator("#profile")).to_have_value("g1-member")
        expect(tab_a.locator("#proposal-view")).to_be_hidden()
        expect(tab_a.locator("#commit")).to_be_disabled()
        expect(tab_a.locator("#attempt-note")).to_have_text(
            "No commit attempted in Group 1 from this tab.")
        narrow_and_back(tab_a, shots, "01-empty")

        # Draft and review BUY 1 B: charts, table and JSON agree with the SQL row
        # and the independent literals.
        pid_a = create(tab_a, demo_db, side="BUY", security="B",
                       quantity="1").json()["proposalId"]
        response, read = analyze(tab_a)
        reviewed = read.json()
        assert reviewed == saved(demo_db, response.json()["scenarioId"])
        assert reviewed["fixtureVersion"] == "prices-demo-v2"
        expect_charts(tab_a, reviewed)
        expect_literals(tab_a, reviewed, "BUY 1 B")
        narrow_and_back(tab_a, shots, "02-review-charts")

        # Independent approval uses this launch's credentials.
        approved = tab_a.request.post(
            origin + f"/groups/1/proposals/{pid_a}/reviews",
            headers={"Authorization": "Bearer " + tokens["g1-approver2"]},
            data={"verdict": "APPROVE"})
        assert approved.status == 200
        # Expected error demo: an approver cannot Apply another author's trade.
        reread_as(tab_a, "g1-approver1")
        refused = commit_refused(tab_a)
        assert refused.status == 403
        expect(tab_a.locator("#commit-error-heading")).to_have_text(
            "403 FORBIDDEN: author required")
        narrow_and_back(tab_a, shots, "03-error-403")

        # Tab B commits a separate SELL 1 A as an approver: receipt equals SQL.
        tab_b = context.new_page()
        watch(tab_b, origin, seen)
        open_page(tab_b, origin)
        with tab_b.expect_response(origin + "/groups/1/portfolio"):
            tab_b.select_option("#profile", "g1-approver2")
        pid_b = create(tab_b, demo_db, side="SELL", security="A", quantity="1").json()["proposalId"]
        analyze(tab_b)
        approved = tab_b.request.post(
            origin + f"/groups/1/proposals/{pid_b}/reviews",
            headers={"Authorization": "Bearer " + tokens["g1-approver1"]},
            data={"verdict": "APPROVE"})
        assert approved.status == 200
        receipt_b = commit_ok(tab_b, origin).json()
        expect_receipt(tab_b, receipt_b)
        assert (receipt_b["cashCad"], receipt_b["portfolioVersion"]) == ("200.00", 1)
        narrow_and_back(tab_b, shots, "04-receipt")

        # Tab A's author sends the analysis reviewed at version 0: real stale 409.
        reread_as(tab_a, "g1-member")
        refused = commit_refused(tab_a)
        assert refused.status == 409 and refused.json()["code"] == "STALE_PORTFOLIO"
        expect(tab_a.locator("#scenario-stale-heading")).to_have_text(STALE_LABEL)
        narrow_and_back(tab_a, shots, "05-stale-recovery")
        assert len(ledger_rows(demo_db)) == 1

        # Deliberate recovery: Analyze again, review, a new Commit with a new key.
        response, read = analyze(tab_a)
        assert read.json()["portfolioVersion"] == 1
        receipt_a = commit_ok(tab_a, origin).json()
        expect_receipt(tab_a, receipt_a)
        live = portfolio_rows(demo_db, 1)
        assert (live["cash_cents"], live["holdings"], live["version"]) == (10000, [("B", 1)], 2)
        assert [r[2:6] for r in ledger_rows(demo_db)] == [
            (receipt_b["proposalId"], "SELL", "A", 1), (pid_a, "BUY", "B", 1)]

        # Swagger UI renders from the bundled assets with no external request.
        docs = context.new_page()
        watch(docs, origin, seen)
        docs.goto(origin + "/docs")
        expect(docs.locator("#operations-portfolio-getPortfolio")).to_be_visible()
        docs.close()

        for tab in (tab_a, tab_b):
            assert_no_token_leak(tab, list(tokens.values()))
        assert external == []
        assert seen["failed"] == []
        planned = [t for t in seen["console"] if PLANNED.search(t)]
        unexpected = [t for t in seen["console"] if not PLANNED.search(t)]
        assert unexpected == [] and len(planned) == 2  # the 403 and the stale 409
        assert {status for _, _, status in seen["network"]} <= {200, 201, 202, 403, 409}
        (tmp_path / "evidence.json").write_text(json.dumps({
            "origin": origin, "browser": browser.version, "external": external,
            "planned_console": planned, "unexpected_console": unexpected,
            "network": seen["network"]}, indent=1))
        context.close()
    finally:
        browser.close()

    # LA-07: a normal relaunch recreates the API container with new tokens; the
    # saved scenario reads back equal to its JSON before, on the same fixture.
    second = launcher("--no-open", "--project", demo_project, *ports)
    assert ready_origin(second) == origin
    status, _, body = http_get(origin + "/demo/bootstrap")
    new_token = next(p["token"] for p in body["profiles"] if p["subject"] == "g1-member")
    assert new_token != tokens["g1-member"]
    request = Request(origin + f"/groups/1/scenarios/{reviewed['scenarioId']}",
                      headers={"Authorization": "Bearer " + new_token})
    with urlopen(request, timeout=5) as response:
        assert json.load(response) == reviewed == saved(demo_db, reviewed["scenarioId"])
    assert ordinary_project_state() == ordinary_before
    print(f"Offline rehearsal screenshots and evidence: {tmp_path}")


EXECUTED_ROWS = {
    **{row: test_launcher_preserves_refreshes_and_resets_only_its_own_project
       for row in ("LA-01", "LA-02", "LA-03", "LA-04")},
    **{row: test_offline_rehearsal_runs_the_whole_workflow_on_prepared_images
       for row in ("LA-05", "LA-06", "LA-07")},
}
