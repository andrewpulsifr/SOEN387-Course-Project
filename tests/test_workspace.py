"""Workspace page, assets and demo credential bootstrap (ticket #24).

Course: Ch. 5 §5.3 (composition root wires thin translators) and Ch. 8
§§8.2-8.5 (signed bearer identity, verified on every request). The workspace
is plain HTML/CSS/JavaScript under top-level `frontend/`; Flask only serves
those files and, when demo mode is explicitly on, a no-store bootstrap with
one token for the credential-checked session. Every domain
request still goes through real token verification and database membership.
"""

from html.parser import HTMLParser
import json
import os
from urllib.parse import urlparse

import pytest

from clearfolio.app import create_app
from clearfolio.auth import TokenAuth


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ("src", "href"):
            if attrs.get(key) and tag in ("script", "link", "img", "a"):
                self.urls.append(attrs[key])


@pytest.fixture
def ordinary():
    return create_app().test_client()


@pytest.fixture
def demo():
    client = create_app({"DEMO_MODE": True, "DEMO_LAUNCH_ID": "launch-abc"}).test_client()
    code = json.loads(os.environ["CLEARFOLIO_DEMO_PASSCODES"])["g1-member"]
    assert client.post("/demo/session", json={"username": "g1-member", "passcode": code}).status_code == 204
    return client


def test_workspace_page_is_served_from_the_frontend_directory(ordinary):
    response = ordinary.get("/")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    text = response.get_data(as_text=True)
    assert "ClearFolio" in text and "Shared Paper Portfolio" in text
    from clearfolio.routes import workspace
    assert response.get_data() == (workspace.FRONTEND_DIR / "index.html").read_bytes()


@pytest.mark.parametrize("path", ["/portfolio", "/proposals", "/workspace/groups/1/proposals/42"])
def test_workspace_routes_serve_only_the_public_shell(ordinary, path):
    response = ordinary.get(path)
    assert response.status_code == 200
    assert response.get_data() == ordinary.get("/").get_data()
    assert b"g1-member" not in response.get_data()


def test_every_referenced_asset_is_local_and_served(ordinary):
    parser = Assets()
    parser.feed(ordinary.get("/").get_data(as_text=True))
    assets = [u for u in parser.urls if u.startswith("/frontend/")]
    assert any(u.endswith(".js") for u in assets) and any(u.endswith(".css") for u in assets)
    for url in parser.urls:
        parsed = urlparse(url)
        assert not parsed.scheme and not parsed.netloc and not url.startswith("//"), url
    for url in assets:
        response = ordinary.get(url)
        assert response.status_code == 200 and response.get_data(), url


def test_asset_route_does_not_escape_the_frontend_directory(ordinary):
    assert ordinary.get("/frontend/../clearfolio/app.py").status_code == 404
    assert ordinary.get("/frontend/%2e%2e/README.md").status_code == 404


def test_no_python_module_embeds_workspace_markup_or_script():
    from pathlib import Path
    package = Path(__file__).resolve().parent.parent / "clearfolio"
    for path in package.rglob("*.py"):
        if path.name == "docs.py":  # the pre-existing Swagger UI loader page
            continue
        text = path.read_text(encoding="utf-8")
        assert "<html" not in text.lower() and "<script" not in text.lower(), path


def test_demo_bootstrap_is_off_by_default(ordinary):
    response = ordinary.get("/demo/bootstrap")
    assert response.status_code == 404
    assert response.get_json() == {"code": "NOT_FOUND", "message": "Not found."}


def test_demo_mode_reads_the_environment_switch(monkeypatch):
    monkeypatch.setenv("CLEARFOLIO_DEMO_MODE", "1")
    assert create_app().test_client().get("/demo/bootstrap").status_code == 401
    monkeypatch.setenv("CLEARFOLIO_DEMO_MODE", "yes")
    assert create_app().test_client().get("/demo/bootstrap").status_code == 404


def test_bootstrap_exposes_only_the_authenticated_account(demo):
    response = demo.get("/demo/bootstrap")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    body = response.get_json()
    assert (body["subject"], body["groupId"], body["role"]) == ("g1-member", 1, "member")
    assert "profiles" not in body
    assert TokenAuth.from_environment().verify(body["token"]) == "g1-member"


@pytest.mark.parametrize("host", ["example.com", "192.168.1.20:8387", "evil.localhost.example"])
def test_demo_bootstrap_refuses_non_loopback_hosts(demo, host):
    response = demo.get("/demo/bootstrap", headers={"Host": host})
    assert response.status_code == 404
    assert "token" not in response.get_data(as_text=True)


@pytest.mark.parametrize("host", ["127.0.0.1:8387", "localhost:8387", "[::1]:8387", "localhost"])
def test_demo_bootstrap_accepts_loopback_hosts(demo, host):
    # Cookie scope is host-only: aliases are allowed but do not share the session.
    assert demo.get("/demo/bootstrap", headers={"Host": host}).status_code == (
        200 if host.startswith("localhost") else 401)


def test_bootstrap_cannot_select_another_subject(demo):
    assert demo.get("/demo/bootstrap?subject=admin").get_json()["subject"] == "g1-member"
    assert demo.post("/demo/bootstrap", json={"subject": "admin"}).status_code == 404


RUNTIME_FILES = ["frontend/index.html", "frontend/workspace.css", "frontend/workspace.js",
                 "frontend/history-chart.js", "frontend/folio-mark.svg", "compose.demo.yaml", "scripts/demo.py",
                 "clearfolio/fixtures/prices-demo-v2.json"]


@pytest.mark.parametrize("path", RUNTIME_FILES)
def test_runtime_demo_files_go_into_the_submission(path):
    import subprocess
    from pathlib import Path
    repo = Path(__file__).resolve().parent.parent
    assert (repo / path).is_file()
    if not (repo / ".git").exists():
        # An unzipped submission has no git metadata; the file being present is the proof.
        return
    attr = subprocess.run(["git", "check-attr", "export-ignore", "--", path], cwd=repo,
                          capture_output=True, text=True, check=True).stdout
    assert attr.strip().endswith("unspecified"), attr


def test_service_image_contains_the_frontend():
    from pathlib import Path
    dockerfile = (Path(__file__).resolve().parent.parent / "Dockerfile").read_text()
    assert "COPY frontend ./frontend" in dockerfile
    assert "frontend" not in (Path(__file__).resolve().parent.parent / ".dockerignore").read_text()


def test_session_bearer_uses_the_real_verifier(demo):
    """A demo token is an ordinary bearer token; no route trusts the role label."""
    token = demo.get("/demo/bootstrap").get_json()["token"]
    response = demo.get("/groups/1/portfolio", headers={"Authorization": "Bearer x" + token})
    assert response.status_code == 401
