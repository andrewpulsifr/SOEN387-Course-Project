"""Translate scenario requests and polls to the synchronous service (ADR-0002)."""

from flask import Blueprint, current_app, g, jsonify, request

from clearfolio.routes.auth import authenticated
from clearfolio.routes.json_body import request_json
from clearfolio.validation import validate_scenario_request

bp = Blueprint("scenarios", __name__)


@bp.post("/groups/<int:g_id>/proposals/<int:p_id>/scenarios")
@authenticated
def request_scenario(g_id, p_id):
    if request.get_data():
        validate_scenario_request(request_json())
    accepted = current_app.extensions["proposal_service"].request_scenario(g_id, p_id, g.subject)
    return jsonify(accepted), 202, {"Location": accepted["statusUrl"]}


@bp.get("/groups/<int:g_id>/scenarios/<int:s_id>")
@authenticated
def read(g_id, s_id):
    return jsonify(current_app.extensions["proposal_service"].read_scenario(g_id, s_id, g.subject))
