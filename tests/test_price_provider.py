"""Provider lifecycle and real HTTP evidence, independent of the group ledger."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import multiprocessing
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import psycopg
import pytest
from werkzeug.serving import make_server

from clearfolio.db.seed import seed
from price_provider.app import create_app
from price_provider.service import MeteredPrices


CONFIG = {
    "API_KEY": "test-plan", "INSPECTION_KEY": "test-inspection",
    "PLAN_UNITS": 2, "HOLD_SECONDS": 30, "FIXTURE": "prices-v1",
}


def post(client, operation, scenario=1, credential="test-plan", **kwargs):
    prefix = {"snapshots": "scenario", "captures": "capture", "voids": "void"}[operation]
    body = {} if operation == "snapshots" else {"snapshotKey": f"scenario-{scenario}"}
    return client.post("/" + operation, json=body, headers={
        "X-Api-Key": credential, "Idempotency-Key": f"{prefix}-{scenario}",
    }, **kwargs)


def test_hold_capture_and_void_replay_with_original_snapshot():
    client = create_app(CONFIG).test_client()
    original = post(client, "snapshots").json
    expected = json.loads(Path("price_provider/fixtures/prices-v1.json").read_text())
    assert original["fixture"] == expected
    assert original["status"] == "HELD"
    assert post(client, "captures").json == {"snapshotKey": "scenario-1", "status": "CAPTURED"}
    assert post(client, "voids").json["status"] == "CAPTURED"
    assert post(client, "captures").json["status"] == "CAPTURED"
    assert post(client, "snapshots").json == original


def test_void_releases_capacity_and_fences_capture():
    client = create_app({**CONFIG, "PLAN_UNITS": 1}).test_client()
    assert post(client, "snapshots").status_code == 200
    exhausted = post(client, "snapshots", 2)
    assert (exhausted.status_code, exhausted.json) == (402, {"error": "PLAN_EXHAUSTED"})
    assert post(client, "voids").json["status"] == "VOIDED"
    assert post(client, "captures").status_code == 409
    assert post(client, "captures").json == {"error": "HOLD_VOIDED"}
    assert post(client, "voids").json["status"] == "VOIDED"
    assert post(client, "snapshots", 2).status_code == 402  # stored decline
    assert post(client, "snapshots", 3).status_code == 200


def test_expiry_is_enforced_at_boundary_without_sweep():
    now = [1000.0]
    service = MeteredPrices(fixture="prices-v1", plan_units=1, hold_seconds=30,
                           clock=lambda: now[0])
    assert service.execute("snapshot", "scenario-1", {})[0] == 200
    now[0] += 30
    assert service.execute("capture", "capture-1", {"snapshotKey": "scenario-1"}) == (
        409, {"error": "HOLD_EXPIRED"})
    assert service.execute("void", "void-1", {"snapshotKey": "scenario-1"})[1]["status"] == "EXPIRED"
    assert service.execute("snapshot", "scenario-2", {})[0] == 200


def test_capture_keeps_plan_consumed_past_expiry():
    now = [1000.0]
    service = MeteredPrices(fixture="prices-v1", plan_units=1, hold_seconds=30,
                           clock=lambda: now[0])
    service.execute("snapshot", "scenario-1", {})
    service.execute("capture", "capture-1", {"snapshotKey": "scenario-1"})
    now[0] += 31
    assert service.execute("void", "void-1", {"snapshotKey": "scenario-1"})[1]["status"] == "CAPTURED"
    assert service.execute("snapshot", "scenario-2", {})[0] == 402


def test_simultaneous_duplicates_and_capture_void_have_one_winner():
    service = MeteredPrices(fixture="prices-v1", plan_units=1, hold_seconds=30)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: service.execute("snapshot", "scenario-1", {}), range(20)))
    assert all(result == results[0] for result in results)
    with ThreadPoolExecutor(max_workers=2) as pool:
        capture = pool.submit(service.execute, "capture", "capture-1", {"snapshotKey": "scenario-1"})
        void = pool.submit(service.execute, "void", "void-1", {"snapshotKey": "scenario-1"})
    capture_status, capture_body = capture.result()
    void_body = void.result()[1]
    assert (capture_status, capture_body.get("status"), void_body["status"]) in {
        (200, "CAPTURED", "CAPTURED"), (409, None, "VOIDED"),
    }


@pytest.mark.parametrize("credential", ["", "wrong", "test-inspection"])
def test_authentication_precedes_effects_and_replay(credential):
    client = create_app({**CONFIG, "PLAN_UNITS": 1}).test_client()
    assert post(client, "snapshots", credential=credential).status_code == 401
    assert post(client, "snapshots").status_code == 200
    assert post(client, "captures", credential=credential).status_code == 401
    assert post(client, "voids", credential=credential).status_code == 401
    assert post(client, "snapshots", credential=credential).status_code == 401
    assert post(client, "captures").json["status"] == "CAPTURED"


@pytest.mark.parametrize("body,key", [([], "scenario-1"), ({"extra": 1}, "scenario-1"),
                                       ({}, ""), ({}, "capture-1"), ({}, "scenario-0")])
def test_invalid_requests_do_not_reserve_quota(body, key):
    client = create_app({**CONFIG, "PLAN_UNITS": 1}).test_client()
    response = client.post("/snapshots", json=body,
                           headers={"X-Api-Key": "test-plan", "Idempotency-Key": key})
    assert response.status_code == 400
    assert post(client, "snapshots").status_code == 200


def test_capture_and_void_must_address_same_hold_and_unknown_is_defined():
    client = create_app(CONFIG).test_client()
    assert post(client, "captures").status_code == 404
    assert post(client, "voids").json["status"] == "ABSENT"
    post(client, "snapshots")
    response = client.post("/captures", json={"snapshotKey": "scenario-2"}, headers={
        "X-Api-Key": "test-plan", "Idempotency-Key": "capture-1"})
    assert response.status_code == 400


def test_inspection_has_separate_authority_and_reports_stored_capture():
    client = create_app(CONFIG).test_client()
    post(client, "snapshots")
    for credential in ("", "test-plan"):
        assert client.get("/holds/scenario-1", headers={"X-Inspection-Key": credential}).status_code == 401
    headers = {"X-Inspection-Key": "test-inspection"}
    assert client.get("/holds/scenario-2", headers=headers).status_code == 404
    assert client.get("/holds/scenario-1", headers=headers).json["captureOutcome"] is None
    captured = post(client, "captures").json
    assert client.get("/holds/scenario-1", headers=headers).json == {
        **captured, "captureOutcome": captured,
        "captureKey": "capture-1", "chargeCount": 1,
        "providerInstance": client.get("/holds/scenario-1", headers=headers).json["providerInstance"],
    }


def _serve_provider(ready, config):
    with make_server("127.0.0.1", 0, create_app(config), threaded=True) as server:
        ready.send(server.server_port)
        ready.close()
        server.serve_forever()


@contextmanager
def live_provider(config=None):
    context = multiprocessing.get_context("spawn")
    reader, writer = context.Pipe(duplex=False)
    process = context.Process(target=_serve_provider, args=(writer, config or CONFIG))
    process.start()
    writer.close()
    try:
        assert reader.poll(10), "provider did not bind"
        yield f"http://127.0.0.1:{reader.recv()}"
    finally:
        reader.close()
        process.terminate()
        process.join(timeout=5)
        if process.is_alive():
            process.kill()
            process.join(timeout=5)


def http(url, path, body=None, headers=None, timeout=5):
    data = None if body is None else json.dumps(body).encode()
    request = Request(url + path, data=data, headers={
        "Content-Type": "application/json", **(headers or {}),
    })
    try:
        response = urlopen(request, timeout=timeout)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


def test_real_http_provider_effects_leave_postgresql_ledger_unchanged(fresh_db):
    seed(fresh_db)
    with psycopg.connect(fresh_db) as conn:
        before = conn.execute("SELECT * FROM portfolios ORDER BY group_id").fetchall()
        ledger_before = conn.execute("SELECT * FROM ledger_transactions").fetchall()
    with live_provider() as url:
        assert http(url, "/health") == (200, {"status": "ok"})
        assert http(url, "/snapshots", {})[0] == 401
        headers = {"X-Api-Key": "test-plan", "Idempotency-Key": "scenario-1"}
        snapshot = http(url, "/snapshots", {}, headers)
        assert snapshot[0] == 200
        assert http(url, "/snapshots", {}, headers) == snapshot
        for operation, prefix in (("captures", "capture"), ("voids", "void")):
            status, body = http(url, "/" + operation, {"snapshotKey": "scenario-1"}, {
                "X-Api-Key": "test-plan", "Idempotency-Key": prefix + "-1"})
            assert (status, body["status"]) == (200, "CAPTURED")
    with psycopg.connect(fresh_db) as conn:
        assert conn.execute("SELECT * FROM portfolios ORDER BY group_id").fetchall() == before
        assert conn.execute("SELECT * FROM ledger_transactions").fetchall() == ledger_before
