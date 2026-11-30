"""Test-only threaded live process, shared by HTTP evidence harnesses.

Only this test module chooses the unsafe adapter. The normal app factory and
WSGI entrypoint never inspect a flag, config key or environment value for it.
"""

from contextlib import contextmanager
import json
import multiprocessing
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from werkzeug.serving import make_server

from clearfolio.app import create_app
from clearfolio.auth import TokenAuth


def request_json(url, path, subject=None, body=None, key=None):
    headers = {}
    if subject:
        headers["Authorization"] = "Bearer " + TokenAuth.from_environment().mint(subject)
    if key:
        headers["Idempotency-Key"] = key
    if isinstance(body, dict):
        body = json.dumps(body).encode()
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url + path, data=body, headers=headers)
    try:
        response = urlopen(request, timeout=12)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


def wait_scenario(url, accepted, subject="g1-member", timeout=10):
    """Poll the real service, allowing all four lifecycle states."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status, body = request_json(url, accepted["statusUrl"], subject)
        if status != 200 or body["status"] in {"READY", "FAILED"}:
            return status, body
        time.sleep(0.02)
    raise AssertionError("Scenario did not reach a terminal state")


def _work(conninfo, provider):
    from clearfolio.db.analysis import AnalysisRepository
    from clearfolio.integrations.prices import PriceProvider
    from clearfolio.services.analysis import AnalysisWorker
    from clearfolio.worker import run
    run(AnalysisWorker(AnalysisRepository(conninfo), PriceProvider(provider, "test-plan")),
        threading.Event(), poll_interval=0.01)


def _serve(conninfo, unsafe, barrier_timeout, ready, config):
    kwargs = {}
    if unsafe:
        from unsafe_adapter import UnsafeProposalRepository

        kwargs["proposal_repository_factory"] = lambda url: UnsafeProposalRepository(
            url, barrier_timeout=barrier_timeout,
        )
    app = create_app({"DATABASE_URL": conninfo, "DEBUG": False, **(config or {})}, **kwargs)
    with make_server("127.0.0.1", 0, app, threaded=True) as server:
        ready.send(server.server_port)
        ready.close()
        server.serve_forever()


@contextmanager
def live_server(conninfo, *, unsafe=False, barrier_timeout=5, config=None, analysis=True):
    """Bind an ephemeral local port; always reap the child, including on failure.

    `config` adds app settings such as PRICE_FIXTURE (explicit composition).
    """
    context = multiprocessing.get_context("spawn")
    reader, writer = context.Pipe(duplex=False)
    process = context.Process(target=_serve,
                              args=(conninfo, unsafe, barrier_timeout, writer, config))
    process.start()
    writer.close()
    from contextlib import ExitStack
    from test_price_provider import CONFIG, live_provider
    resources = ExitStack()
    worker = None
    try:
        if analysis:
            provider = resources.enter_context(live_provider({**CONFIG, "PLAN_UNITS": 10000,
                "FIXTURE": (config or {}).get("PRICE_FIXTURE", "prices-v1")}))
            worker = context.Process(target=_work, args=(conninfo, provider))
            worker.start()
        if not reader.poll(10):
            raise RuntimeError("Live service did not start within 10 seconds")
        try:
            port = reader.recv()
        except EOFError:
            raise RuntimeError("Live service exited before reporting its port") from None
        url = f"http://127.0.0.1:{port}"
        status, body = request_json(url, "/health/ready")
        if status != 200:
            raise RuntimeError(f"Live service not ready: HTTP {status} {body}")
        yield url
    finally:
        if worker:
            worker.terminate()
            worker.join(timeout=5)
        resources.close()
        reader.close()
        process.terminate()
        process.join(timeout=5)
        if process.is_alive():
            process.kill()
            process.join(timeout=5)

def approve_proposal(origin, proposal, group=1):
    """Prepare an independent approval through HTTP for Apply regressions."""
    path = f"/groups/{group}/proposals/{proposal}"
    status, detail = request_json(origin, path, f"g{group}-member")
    assert status == 200, detail
    first = f"g{group}-approver1"
    reviewer = f"g{group}-approver2" if detail["author"] == first else first
    status, body = request_json(origin, path + "/reviews", reviewer, {"verdict": "APPROVE"})
    assert status == 200, body
