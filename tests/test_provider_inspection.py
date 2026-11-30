"""Inspection authority exposes evidence without consuming controls or effects."""

from copy import deepcopy

import pytest

from price_provider.app import create_app
from price_provider.service import MeteredPrices
from test_price_provider import CONFIG, http, live_provider, post
from test_price_provider_controls import CONTROL_CONFIG, arm


def inspect(client, scenario=1, credential="test-inspection"):
    return client.get(f"/holds/scenario-{scenario}",
                      headers={"X-Inspection-Key": credential})


@pytest.mark.parametrize("credential", ["", "wrong", "test-plan", "test-control"])
def test_only_inspection_credential_reads_evidence(credential):
    client = create_app(CONTROL_CONFIG).test_client()
    post(client, "snapshots")
    assert inspect(client, credential=credential).status_code == 401
    assert inspect(client).json["chargeCount"] == 0


def test_inspection_neither_mutates_nor_consumes_controls_and_cannot_write():
    client = create_app(CONTROL_CONFIG).test_client()
    post(client, "snapshots")
    arm(client, {"mode": "503", "times": 1, "operation": "capture"})
    before = inspect(client).json
    for operation in ("snapshots", "captures", "voids"):
        assert post(client, operation, credential="test-inspection").status_code == 401
    assert arm(client, {"mode": "503", "times": 1}, "test-inspection").status_code == 401
    assert inspect(client).json == before
    assert post(client, "captures").status_code == 503
    captured = post(client, "captures").json
    assert post(client, "captures").json == captured
    evidence = inspect(client).json
    assert evidence == {**before, "status": "CAPTURED", "chargeCount": 1,
                        "captureOutcome": captured}


def test_expiry_inspection_is_a_read_and_void_is_confirmed_uncharged():
    now = [1000]
    service = MeteredPrices(fixture="prices-v1", plan_units=2, hold_seconds=30,
                            clock=lambda: now[0])
    service.execute("snapshot", "scenario-1", {})
    service.execute("snapshot", "scenario-2", {})
    service.execute("void", "void-2", {"snapshotKey": "scenario-2"})
    now[0] += 30
    before = deepcopy((service.holds, service.outcomes, service.controls))
    evidence = service.inspect("scenario-1")[1]
    assert evidence["status"] == "EXPIRED" and evidence["chargeCount"] == 0
    assert evidence["captureOutcome"] is None
    assert service.inspect("scenario-2")[1]["status"] == "VOIDED"
    assert (service.holds, service.outcomes, service.controls) == before


def test_live_capture_evidence_and_restart_absence_have_distinct_processes():
    with live_provider(CONFIG) as url:
        assert http(url, "/snapshots", {}, {"X-Api-Key": "test-plan",
                    "Idempotency-Key": "scenario-1"})[0] == 200
        assert http(url, "/captures", {"snapshotKey": "scenario-1"}, {
            "X-Api-Key": "test-plan", "Idempotency-Key": "capture-1"})[0] == 200
        status, captured = http(url, "/holds/scenario-1",
                               headers={"X-Inspection-Key": "test-inspection"})
        assert status == 200 and captured["chargeCount"] == 1
        assert captured["captureKey"] == "capture-1"
    with live_provider(CONFIG) as url:
        status, missing = http(url, "/holds/scenario-1",
                              headers={"X-Inspection-Key": "test-inspection"})
        assert status == 404 and missing["status"] == "MISSING"
        assert missing["chargeCount"] == 0 and missing["captureOutcome"] is None
        assert missing["providerInstance"] != captured["providerInstance"]
