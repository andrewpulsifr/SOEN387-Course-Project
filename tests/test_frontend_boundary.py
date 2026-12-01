"""The frontend/backend boundary holds in source (ticket #30).

Course: Ch. 5 §§5.3, 5.5 and listing 5.1 (a rule written twice, once per
projection, drifts apart). The workspace under `frontend/` presents documented
HTTP responses only: it holds no SQL, no signing authority, no financial
formula and no permission rule, so every such rule exists once, in the
backend. Flask only serves the files and the enabled demo's bootstrap. Outbound
calls belong to the worker price adapter and the separate operator inspection
adapter; the HTTP application never calls either, so the packaged demo runs offline.
The browser rows prove the same behaviour at runtime (a member's commit is sent
and refused by the service; every shown number equals the saved JSON).
"""

from pathlib import Path
import re

import pytest

REPO = Path(__file__).resolve().parent.parent
FRONTEND = REPO / "frontend"
PACKAGE = REPO / "clearfolio"
SCRIPTS = sorted(FRONTEND.glob("*.js"))


def text(path):
    return path.read_text(encoding="utf-8")


def test_workspace_files_live_only_in_frontend():
    assert {p.name for p in FRONTEND.iterdir()} == {
        "index.html", "workspace.css", "workspace.js", "history-chart.js", "folio-mark.svg"}
    stray = [p for p in PACKAGE.rglob("*") if p.suffix in (".html", ".css", ".js")
             and "static/swagger-ui" not in p.as_posix()]
    assert stray == []  # only the vendored Swagger UI bundle sits in the package


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_frontend_script_holds_no_sql_signing_or_finance(script):
    source = text(script)
    # SQL keywords are upper case; the prose "select Refresh" is not a statement.
    assert not re.search(r"\b(SELECT\s.*\sFROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)\b",
                         source)
    assert not re.search(r"crypto\.subtle|\bjwt\b|\bhmac\b|secret", source, re.IGNORECASE)
    # Axis ticks use Math.log10/Math.floor; no return, variance or root is computed.
    assert not re.search(r"Math\.(sqrt|pow|exp|log)\b|\bvariance\b|\bstdev\b", source)
    # The only external-looking URL is the SVG namespace, never fetched.
    assert set(re.findall(r"https?://[^\s\"'`]+", source)) <= {"http://www.w3.org/2000/svg"}


def test_role_is_a_label_never_a_permission_rule():
    source = text(FRONTEND / "workspace.js")
    comparisons = re.findall(r"\.role\s*[!=]==?\s*\"(\w+)\"", source)
    assert comparisons == ["outsider"]  # roleLabel's wording only
    # Role appears only in label wording, never as a permission decision.
    assert source.count(".role") == source.count("profile.role") == 1


def test_storage_holds_only_proposal_ids():
    source = text(FRONTEND / "workspace.js")
    assert "localStorage" not in source
    writes = re.findall(r"sessionStorage\.setItem\(([^;]*)\)", source)
    assert writes and all("token" not in w.lower() for w in writes), writes


def test_outbound_network_calls_are_confined_to_provider_adapters():
    banned = re.compile(r"^\s*(import|from)\s+(urllib\.request|urllib3|requests|http\.client|"
                        r"httpx|socket|aiohttp|smtplib|ftplib|xmlrpc)\b|__import__\(",
                        re.MULTILINE)
    offenders = [p for p in PACKAGE.rglob("*.py") if banned.search(text(p))]
    assert set(offenders) == {PACKAGE / "integrations" / "prices.py",
                              PACKAGE / "integrations" / "inspection.py"}


def test_workspace_route_only_serves_files_and_the_bootstrap():
    source = text(PACKAGE / "routes" / "workspace.py")
    assert re.findall(r"@bp\.(\w+)\(\"([^\"]+)\"", source) == [
        ("get", "/"), ("get", "/portfolio"), ("get", "/proposals"),
        ("get", "/workspace/groups/<int:group_id>/proposals/<int:proposal_id>"),
        ("get", "/frontend/<path:name>"), ("get", "/demo/info"),
        ("post", "/demo/session"), ("delete", "/demo/session"), ("get", "/demo/bootstrap")]
    assert "clearfolio.db" not in source and "clearfolio.services.proposals" not in source


def test_ordinary_compose_never_enables_demo_mode():
    assert "DEMO_MODE" not in text(REPO / "compose.yaml")
    assert 'CLEARFOLIO_DEMO_MODE: "1"' in text(REPO / "compose.demo.yaml")
    assert "127.0.0.1:${CLEARFOLIO_DEMO_API_PORT" in text(REPO / "compose.demo.yaml")
    assert "127.0.0.1:${CLEARFOLIO_DEMO_DB_PORT" in text(REPO / "compose.demo.yaml")
