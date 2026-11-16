"""Thin serving of the separate workspace client and the demo bootstrap (#24).

Ch. 5 §5.3: the interface layer only translates. The workspace's HTML, CSS
and JavaScript live in top-level `frontend/` and are sent as files; no
markup or application script is kept here. The demo bootstrap hands the
startup-prepared credentials to the enabled demo page only: it is no-store
and 404 unless demo mode is on. Host loopback is enforced by the demo
Compose file publishing the port on 127.0.0.1 only; the Host-name check here
is a second guard against DNS rebinding, not an access control (a local
client can set any Host header).
"""

from pathlib import Path
from urllib.parse import urlsplit

from flask import Blueprint, current_app, jsonify, request, send_from_directory

from clearfolio.routes.errors import error_response

bp = Blueprint("workspace", __name__)

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


@bp.get("/")
def serve_page():
    return send_from_directory(FRONTEND_DIR, "index.html", max_age=0)


@bp.get("/frontend/<path:name>")
def serve_asset(name):
    return send_from_directory(FRONTEND_DIR, name, max_age=0)


def _loopback_host():
    try:
        return urlsplit("//" + request.host).hostname in LOOPBACK_HOSTS
    except ValueError:
        return False


@bp.get("/demo/bootstrap")
def demo_bootstrap():
    credentials = current_app.extensions.get("demo_credentials")
    if credentials is None or not _loopback_host():
        return error_response("NOT_FOUND")
    response = jsonify(credentials.bootstrap())
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return response
