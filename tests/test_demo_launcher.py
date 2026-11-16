"""The real demo launcher, driven end to end against a disposable project (#24).

Course: Ch. 6 §6.9 and Assignment 2's `tests/run_restart.py` (persistent data
survives a restart, nothing is reseeded), extended to a dedicated Compose
project: a normal relaunch keeps the demo volume and replaces only the API,
`--fresh` resets only that project, and the ordinary project's containers,
database rows and `.env` stay exactly as they were. Chromium drives the page
at the origin the launcher discovered.

The launch case builds the demo image from this checkout first (`--prepare`,
Docker layer cache) so it exercises the current code. Rows LA-01 to LA-04 of
`docs/control-inventory.md` are executed here. Nothing is skipped.
"""

from contextlib import closing
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import uuid
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest

try:
    import pytest_playwright  # noqa: F401 (the plugin supplies the page fixture)
    from playwright.sync_api import expect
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
    status, _ = post(path + "/commit", "g1-approver1",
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


EXECUTED_ROWS = {
    row: test_launcher_preserves_refreshes_and_resets_only_its_own_project
    for row in ("LA-01", "LA-02", "LA-03", "LA-04")
}
