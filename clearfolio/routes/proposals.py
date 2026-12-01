"""HTTP translation for proposal drafting and reading."""

from flask import Blueprint, current_app, g, jsonify, request

from clearfolio.routes.auth import authenticated
from clearfolio.routes.json_body import request_json
from clearfolio.services.errors import InvalidRequest
from clearfolio.validation import (
    validate_commit_request, validate_proposal_request, validate_review_request,
)

bp = Blueprint("proposals", __name__)


@bp.get("/groups/<int:g_id>/proposals")
@authenticated
def list_proposals(g_id):
    service = current_app.extensions["proposal_service"]
    service.authorize_list(g_id, g.subject)
    if set(request.args) - {"author", "awaiting"}:
        raise InvalidRequest()
    for name in ("author", "awaiting"):
        if name in request.args and request.args.getlist(name) != ["me"]:
            raise InvalidRequest()
    return jsonify(service.list(
        g_id, g.subject, author="author" in request.args, awaiting="awaiting" in request.args,
    ))


@bp.post("/groups/<int:g_id>/proposals")
@authenticated
def draft(g_id):
    body = request_json()
    key = request.headers.get("Idempotency-Key")
    validate_proposal_request(body, key)
    proposal = current_app.extensions["proposal_service"].draft(
        g_id, g.subject, body, key=key, method=request.method,
        path=request.path, raw_body=request.get_data(),
    )
    return jsonify(proposal), 201


@bp.get("/groups/<int:g_id>/proposals/<int:p_id>")
@authenticated
def read(g_id, p_id):
    return jsonify(current_app.extensions["proposal_service"].read(g_id, p_id, g.subject))


@bp.get("/groups/<int:g_id>/proposals/<int:p_id>/receipt")
@authenticated
def receipt(g_id, p_id):
    return jsonify(current_app.extensions["proposal_service"].receipt(g_id, p_id, g.subject))


@bp.post("/groups/<int:g_id>/proposals/<int:p_id>/commit")
@authenticated
def commit(g_id, p_id):
    service = current_app.extensions["proposal_service"]
    service.authorize_commit(g_id, g.subject, p_id)
    body = request_json()
    validate_commit_request(body, request.headers.get("Idempotency-Key"))
    result = service.commit(
        g_id, p_id, g.subject,
        {**body, "scenarioId": int(body["scenarioId"]), "expectedVersion": int(body["expectedVersion"])},
        key=request.headers["Idempotency-Key"], method=request.method,
        path=request.path, raw_body=request.get_data(),
    )
    return jsonify(result), 201


@bp.post("/groups/<int:g_id>/proposals/<int:p_id>/reviews")
@authenticated
def review(g_id, p_id):
    service = current_app.extensions["proposal_service"]
    service.authorize_review(g_id, p_id, g.subject)
    body = request_json()
    key = request.headers.get("Idempotency-Key")
    validate_review_request(body, key)
    return jsonify(service.review(g_id, p_id, g.subject, body, key=key,
                                  method=request.method, path=request.path,
                                  raw_body=request.get_data()))


@bp.get("/groups/<int:g_id>/proposals/<int:p_id>/revisions")
@authenticated
def revisions(g_id, p_id):
    return jsonify(current_app.extensions["proposal_service"].revisions(g_id, p_id, g.subject))


@bp.post("/groups/<int:g_id>/proposals/<int:p_id>/revisions")
@authenticated
def revise(g_id, p_id):
    service = current_app.extensions["proposal_service"]
    service.authorize_commit(g_id, g.subject, p_id)
    return jsonify(service.revise(
        g_id, p_id, g.subject, request_json(), key=request.headers.get("Idempotency-Key"),
        method=request.method, path=request.path, raw_body=request.get_data(),
    ))
