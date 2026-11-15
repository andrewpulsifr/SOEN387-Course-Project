"""Health endpoints (accepted design §6).

Liveness follows Ch. 11's `/healthz`: cheap, local, and deliberately checks
nothing external. Readiness, which checks the database, comes with migrations.
"""

from flask import Blueprint, jsonify

bp = Blueprint("health", __name__)


@bp.get("/health/live")
def live():
    return jsonify({"status": "live"}), 200
