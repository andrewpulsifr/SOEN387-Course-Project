"""Health endpoints (accepted design §6).

Liveness follows Ch. 11's `/healthz`: cheap, local, and deliberately checks
nothing external. Readiness calls the service to check the database and migrations.
"""

from flask import Blueprint, current_app, jsonify

from clearfolio.routes.errors import error_response
from clearfolio.services.health import is_ready

bp = Blueprint("health", __name__)


@bp.get("/health/live")
def live():
    return jsonify({"status": "live"}), 200


@bp.get("/health/ready")
def ready():
    if not is_ready(current_app.config["DATABASE_URL"]):
        return error_response("NOT_READY")
    return jsonify({"status": "ready"}), 200
