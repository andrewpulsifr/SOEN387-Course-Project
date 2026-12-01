"""Demo credentials and session isolation at the public HTTP boundary (#46)."""

import json
import secrets
import time

import pytest

from clearfolio.app import create_app
from clearfolio.auth import TokenAuth


@pytest.fixture
def settings():
    return {"DEMO_MODE": True, "DEMO_SESSION_SECRET": secrets.token_urlsafe(48),
            "DEMO_PASSCODES": json.dumps({"g1-member": secrets.token_urlsafe(24),
                                          "g1-approver1": secrets.token_urlsafe(24)})}


def login(client, settings, username="g1-member"):
    return client.post("/demo/session", json={"username": username,
        "passcode": json.loads(settings["DEMO_PASSCODES"])[username]})


def test_credentials_gate_single_account_bootstrap_and_isolate_clients(settings):
    app = create_app(settings)
    author, reviewer = app.test_client(), app.test_client()
    assert author.get("/demo/bootstrap").status_code == 401
    assert login(author, settings).status_code == 204
    assert login(reviewer, settings, "g1-approver1").status_code == 204
    body = author.get("/demo/bootstrap?subject=g1-approver1").get_json()
    assert set(body) == {"subject", "groupId", "role", "token", "expiresAt"}
    assert body["subject"] == "g1-member" and body["groupId"] == 1
    assert TokenAuth.from_environment().verify(body["token"]) == "g1-member"
    assert int(time.time()) < body["expiresAt"] <= int(time.time()) + 3600
    assert reviewer.get("/demo/bootstrap").get_json()["subject"] == "g1-approver1"
    assert author.delete("/demo/session").status_code == 204
    assert author.get("/demo/bootstrap").status_code == 401
    assert reviewer.get("/demo/bootstrap").status_code == 200


@pytest.mark.parametrize("data,status", [({}, 400), ({"username": "g1-member", "passcode": ""}, 400),
    ({"username": "g1-member", "passcode": "invalid"}, 401),
    ({"username": "unseeded", "passcode": "invalid"}, 401)])
def test_invalid_credentials_use_error_boundary(settings, data, status):
    client = create_app(settings).test_client()
    response = client.post("/demo/session", json=data)
    assert response.status_code == status
    assert set(response.get_json()) == {"code", "message"}
    assert response.headers["Cache-Control"] == "no-store"
    assert client.get("/demo/bootstrap").status_code == 401


def test_expired_or_tampered_cookie_requires_login_again(settings):
    settings["DEMO_SESSION_SECONDS"] = 1
    client = create_app(settings).test_client()
    response = login(client, settings)
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Strict" in cookie and "Path=/demo" in cookie
    assert "Domain=" not in cookie
    time.sleep(1.1)
    assert client.get("/demo/bootstrap").status_code == 401
    assert login(client, settings).status_code == 204
    client.set_cookie("clearfolio_demo", "forged", path="/demo")
    assert client.get("/demo/bootstrap").status_code == 401


@pytest.mark.parametrize("method,path", [("post", "/demo/session"),
    ("delete", "/demo/session"), ("get", "/demo/bootstrap"), ("get", "/demo/info")])
def test_demo_only_loopback_and_origin_guards(settings, method, path):
    assert getattr(create_app().test_client(), method)(path).status_code == 404
    client = create_app(settings).test_client()
    assert getattr(client, method)(path, headers={"Host": "evil.example"}).status_code == 404
    assert getattr(client, method)(path, headers={"Origin": "http://evil.example"}).status_code == 403


def test_missing_demo_secrets_fail_closed(settings):
    for name in ("DEMO_SESSION_SECRET", "DEMO_PASSCODES"):
        with pytest.raises(ValueError):
            create_app({**settings, name: ""})


def test_cookie_does_not_authorize_domain_requests(settings):
    client = create_app(settings).test_client()
    login(client, settings)
    assert client.get("/groups/1/portfolio").status_code == 401


def test_http_logs_never_record_passcodes_or_bearers(settings, capsys):
    client = create_app(settings).test_client()
    login(client, settings)
    token = client.get("/demo/bootstrap").get_json()["token"]
    client.get("/groups/1/portfolio", headers={"Authorization": "Bearer invalid"})
    client.delete("/demo/session")
    logged = capsys.readouterr().out
    assert token not in logged
    assert settings["DEMO_SESSION_SECRET"] not in logged
    assert all(code not in logged for code in json.loads(settings["DEMO_PASSCODES"]).values())
