"""HTTP translation for portfolio reads; policy lives in the service."""

from flask import Blueprint, current_app, g, jsonify

from clearfolio.routes.auth import authenticated
from clearfolio.services.portfolio import read_history, read_portfolio

bp = Blueprint("portfolio", __name__)


@bp.get("/groups/<int:g_id>/portfolio")
@authenticated
def read(g_id):
    return jsonify(read_portfolio(current_app.config["DATABASE_URL"], g_id, g.subject))


@bp.get("/groups/<int:g_id>/portfolio/history")
@authenticated
def history(g_id):
    return jsonify(read_history(current_app.config["DATABASE_URL"], g_id, g.subject,
                                current_app.extensions["price_fixture"]))
