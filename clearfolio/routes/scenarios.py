"""HTTP admission and polling; analysis runs in the outbox worker (ADR-0009)."""

from flask import Blueprint, current_app, g, jsonify, request

from clearfolio.routes.auth import authenticated
from clearfolio.routes.json_body import request_json
from clearfolio.validation import validate_idempotency_key, validate_scenario_request

bp = Blueprint("scenarios", __name__)


@bp.post("/groups/<int:g_id>/proposals/<int:p_id>/scenarios")
@authenticated
def request_scenario(g_id, p_id):
    body = {}
    if request.get_data():
        body = request_json()
        validate_scenario_request(body)
    key = request.headers.get("Idempotency-Key")
    validate_idempotency_key(key, required=False)
    accepted = current_app.extensions["proposal_service"].request_scenario(
        g_id, p_id, g.subject, key=key, method=request.method, path=request.path,
        raw_body=request.get_data(), request_id=g.request_id,
        expected_revision=body.get("expectedRevision"),
    )
    g.request_id = accepted.headers["X-Request-ID"]
    return jsonify(accepted), 202, {"Location": accepted["statusUrl"]}


@bp.get("/groups/<int:g_id>/scenarios/<int:s_id>")
@authenticated
def read(g_id, s_id):
    return jsonify(current_app.extensions["proposal_service"].read_scenario(g_id, s_id, g.subject))
