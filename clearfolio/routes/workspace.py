"""Serve workspace files and translate the demo session HTTP boundary.

The service checks configured credentials; these routes handle cookies and
the demo/Host/Origin guards. Compose publishes the demo on host loopback.
The Host check also rejects DNS rebinding; it is not network access control.
"""

from pathlib import Path
from urllib.parse import urlsplit

from flask import Blueprint, current_app, jsonify, request, send_from_directory

from clearfolio.routes.errors import error_response
from clearfolio.auth import InvalidToken

bp = Blueprint("workspace", __name__)

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


@bp.get("/")
@bp.get("/portfolio")
@bp.get("/proposals")
@bp.get("/workspace/groups/<int:group_id>/proposals/<int:proposal_id>")
def serve_page(group_id=None, proposal_id=None):
    return send_from_directory(FRONTEND_DIR, "index.html", max_age=0)


@bp.get("/frontend/<path:name>")
def serve_asset(name):
    return send_from_directory(FRONTEND_DIR, name, max_age=0)


def _loopback_host():
    try:
        return urlsplit("//" + request.host).hostname in LOOPBACK_HOSTS
    except ValueError:
        return False


@bp.before_request
def demo_guard():
    if not request.path.startswith("/demo/"):
        return None
    if "demo_sessions" not in current_app.extensions or not _loopback_host():
        return error_response("NOT_FOUND")
    origin = request.headers.get("Origin")
    if origin and origin != request.host_url.rstrip("/"):
        return error_response("FORBIDDEN")


@bp.after_request
def demo_no_store(response):
    if not request.path.startswith("/demo/"):
        return response
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return response


@bp.get("/demo/info")
def demo_info():
    return jsonify(launchId=current_app.config["DEMO_LAUNCH_ID"])


@bp.post("/demo/session")
def sign_in():
    sessions = current_app.extensions["demo_sessions"]
    try:
        cookie = sessions.sign_in(request.get_json())
    except InvalidToken:
        return error_response("UNAUTHORIZED")
    response = current_app.make_response(("", 204))
    response.set_cookie("clearfolio_demo", cookie, httponly=True, samesite="Strict",
                        path="/demo", max_age=sessions.seconds)
    return response


@bp.delete("/demo/session")
def sign_out():
    response = current_app.make_response(("", 204))
    response.delete_cookie("clearfolio_demo", path="/demo", httponly=True, samesite="Strict")
    return response


@bp.get("/demo/bootstrap")
def demo_bootstrap():
    try:
        return jsonify(current_app.extensions["demo_sessions"].bootstrap(
            request.cookies.get("clearfolio_demo")))
    except InvalidToken:
        return error_response("UNAUTHORIZED")
