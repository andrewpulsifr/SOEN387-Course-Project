"""Fault controls at HTTP boundaries, including effects preceding lost replies."""

from concurrent.futures import ThreadPoolExecutor
import math
import socket
import time

import pytest

from price_provider.app import create_app
from test_price_provider import CONFIG, http, live_provider, post


CONTROL_CONFIG = {**CONFIG, "CONTROL_ENABLED": True, "CONTROL_KEY": "test-control"}


def arm(client, body, credential="test-control"):
    return client.post("/_control", json=body, headers={"X-Control-Key": credential})


def test_controls_are_disabled_by_default():
    client = create_app({**CONFIG, "CONTROL_KEY": "test-control"}).test_client()
    assert arm(client, {"mode": "503", "times": 1}).status_code == 404
    assert post(client, "snapshots").status_code == 200


@pytest.mark.parametrize("credential", ["", "wrong", "test-plan", "test-inspection"])
def test_control_credentials_are_isolated_and_rejections_do_not_arm(credential):
    client = create_app(CONTROL_CONFIG).test_client()
    assert arm(client, {"mode": "503", "times": 1}, credential).status_code == 401
    assert post(client, "snapshots").status_code == 200
    assert post(client, "snapshots", 2, credential="test-control").status_code == 401


@pytest.mark.parametrize("body", [
    None, [], {}, {"mode": "unknown", "times": 1},
    {"mode": "503", "times": 0}, {"mode": "503", "times": 1001},
    {"mode": "503", "times": True}, {"mode": "503", "times": 1.0},
    {"mode": "503", "times": "1"}, {"mode": "503", "times": 1, "extra": 1},
    {"mode": "503", "times": 1, "operation": []},
    {"mode": "503", "times": 1, "operation": "snapshots"},
    {"mode": "503", "times": 1, "key": "unknown"},
    {"mode": "503", "times": 1, "key": None},
    {"mode": "503", "times": 1, "key": "capture-1", "operation": "void"},
    {"mode": "misaligned", "times": 1, "operation": "capture"},
    {"mode": "malformed", "times": 1, "key": "void-1"},
    {"mode": "delay", "times": 1},
    {"mode": "delay", "times": 1, "delay": 0},
    {"mode": "delay", "times": 1, "delay": -1},
    {"mode": "delay", "times": 1, "delay": 31},
    {"mode": "delay", "times": 1, "delay": True},
    {"mode": "delay", "times": 1, "delay": "1"},
    {"mode": "delay", "times": 1, "delay": math.nan},
    {"mode": "delay", "times": 1, "delay": math.inf},
    {"mode": "503", "times": 1, "delay": 1},
])
def test_invalid_controls_leave_later_calls_unaffected(body):
    client = create_app(CONTROL_CONFIG).test_client()
    assert arm(client, body).status_code == 400
    assert post(client, "snapshots").status_code == 200


def test_scopes_count_and_auth_validation_before_control_consumption():
    client = create_app(CONTROL_CONFIG).test_client()
    assert arm(client, {"mode": "503", "times": 2, "operation": "capture", "key": "capture-1"}).status_code == 200
    post(client, "snapshots")
    post(client, "snapshots", 2)
    assert post(client, "captures", credential="wrong").status_code == 401
    assert client.post("/captures", json={}, headers={
        "X-Api-Key": "test-plan", "Idempotency-Key": "capture-1"}).status_code == 400
    assert client.get("/health").status_code == 200
    assert post(client, "captures", 2).status_code == 200
    assert post(client, "captures").status_code == 503
    assert post(client, "captures").status_code == 503
    assert post(client, "captures").json["status"] == "CAPTURED"


def test_rejected_control_does_not_replace_existing_control():
    client = create_app(CONTROL_CONFIG).test_client()
    arm(client, {"mode": "503", "times": 1})
    assert arm(client, {"mode": "delay", "times": 1}).status_code == 400
    assert arm(client, {"mode": "503", "times": 5}, "test-plan").status_code == 401
    assert post(client, "snapshots").status_code == 503
    assert post(client, "snapshots").status_code == 200


@pytest.mark.parametrize("mode", ["malformed", "misaligned"])
def test_data_fault_places_normal_hold_and_replays_corrupt_snapshot(mode):
    client = create_app({**CONTROL_CONFIG, "PLAN_UNITS": 1}).test_client()
    assert arm(client, {"mode": mode, "times": 1, "key": "scenario-1"}).status_code == 200
    response = post(client, "snapshots")
    assert (response.status_code, response.json["status"]) == (200, "HELD")
    if mode == "malformed":
        assert "securities" not in response.json["fixture"]
    else:
        rows = response.json["fixture"]["securities"]
        assert len(rows["A"]) == 60 and len(rows["B"]) == 61
        assert rows["A"][-1]["date"] == rows["B"][-1]["date"]
    assert post(client, "snapshots").json == response.json
    assert post(client, "snapshots", 2).status_code == 402
    assert post(client, "voids").json["status"] == "VOIDED"
    assert post(client, "snapshots", 3).status_code == 200


def test_data_control_does_not_rewrite_stored_snapshot():
    client = create_app(CONTROL_CONFIG).test_client()
    original = post(client, "snapshots").json
    arm(client, {"mode": "malformed", "times": 1})
    assert post(client, "snapshots").json == original
    assert "securities" in post(client, "snapshots", 2).json["fixture"]


def headers(prefix, scenario=1):
    return {"X-Api-Key": "test-plan", "Idempotency-Key": f"{prefix}-{scenario}"}


def wait_for_status(url, expected):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        status, body = http(url, "/holds/scenario-1", headers={"X-Inspection-Key": "test-inspection"})
        if status == 200 and body["status"] == expected:
            return
        time.sleep(0.01)
    pytest.fail("provider effect did not become visible")


@pytest.mark.parametrize("first,second,prefix,expected,second_status", [
    ("captures", "voids", "capture", "CAPTURED", 200),
    ("voids", "captures", "void", "VOIDED", 409),
])
def test_delayed_terminal_response_races_opposite_command(first, second, prefix, expected, second_status):
    with live_provider(CONTROL_CONFIG) as url:
        assert http(url, "/snapshots", {}, headers("scenario"))[0] == 200
        assert http(url, "/_control", {"mode": "delay", "times": 1, "operation": prefix,
                                      "delay": 1}, {"X-Control-Key": "test-control"})[0] == 200
        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(http, url, "/" + first, {"snapshotKey": "scenario-1"}, headers(prefix))
            wait_for_status(url, expected)
            assert not pending.done(), "response must remain delayed after the effect"
            other_prefix = "void" if prefix == "capture" else "capture"
            result = http(url, "/" + second, {"snapshotKey": "scenario-1"}, headers(other_prefix))
            assert result[0] == second_status
            assert result[1] == ({"snapshotKey": "scenario-1", "status": "CAPTURED"}
                                 if prefix == "capture" else {"error": "HOLD_VOIDED"})
            assert pending.result()[1]["status"] == expected


def test_real_http_lost_snapshot_reply_replays_one_hold():
    with live_provider({**CONTROL_CONFIG, "PLAN_UNITS": 1}) as url:
        assert http(url, "/_control", {"mode": "timeout", "times": 1, "delay": 0.5},
                    {"X-Control-Key": "test-control"})[0] == 200
        with pytest.raises((TimeoutError, socket.timeout)):
            http(url, "/snapshots", {}, headers("scenario"), timeout=0.1)
        wait_for_status(url, "HELD")
        response = http(url, "/snapshots", {}, headers("scenario"))
        assert response[0] == 200
        assert http(url, "/snapshots", {}, headers("scenario")) == response
        assert http(url, "/snapshots", {}, headers("scenario", 2))[0] == 402


def test_environment_supplies_credentials_and_enable_flag(monkeypatch):
    for key, value in {
        "PRICE_PROVIDER_API_KEY": "env-plan", "PRICE_PROVIDER_INSPECTION_KEY": "env-inspect",
        "PRICE_PROVIDER_CONTROL_KEY": "env-control", "PRICE_PROVIDER_CONTROL_ENABLED": "1",
    }.items():
        monkeypatch.setenv(key, value)
    client = create_app().test_client()
    assert arm(client, {"mode": "503", "times": 1}, "env-control").status_code == 200
    assert post(client, "snapshots", credential="env-plan").status_code == 503


@pytest.mark.parametrize("body,status", [("[" * 1200 + "]" * 1200, 400),
                                       (" " * 4097, 413), ("{bad", 400)])
def test_hostile_control_json_neither_consumes_nor_arms(body, status):
    client = create_app(CONTROL_CONFIG).test_client()
    arm(client, {"mode": "503", "times": 1})
    response = client.post("/_control", data=body, content_type="application/json",
                           headers={"X-Control-Key": "test-control"})
    assert response.status_code == status
    assert response.json == {"error": "INVALID_REQUEST"}
    assert post(client, "snapshots").status_code == 503
    assert post(client, "snapshots").status_code == 200


@pytest.mark.parametrize("config", [
    {"API_KEY": ""}, {"INSPECTION_KEY": "test-plan"},
    {"CONTROL_ENABLED": True, "CONTROL_KEY": ""},
    {"CONTROL_ENABLED": True, "CONTROL_KEY": "test-plan"},
    {"CONTROL_ENABLED": True, "CONTROL_KEY": "test-inspection"},
    {"CONTROL_ENABLED": "invalid"}, {"PLAN_UNITS": 0}, {"HOLD_SECONDS": -1},
])
def test_invalid_startup_settings_fail_closed(config):
    with pytest.raises(ValueError):
        create_app({**CONFIG, **config})
