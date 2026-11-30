"""Provider composition and HTTP translation; state transitions live in service."""

import hmac
import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from price_provider.service import MeteredPrices


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        API_KEY=os.environ.get("PRICE_PROVIDER_API_KEY", ""),
        INSPECTION_KEY=os.environ.get("PRICE_PROVIDER_INSPECTION_KEY", ""),
        PLAN_UNITS=os.environ.get("PRICE_PROVIDER_PLAN_UNITS", "100"),
        HOLD_SECONDS=os.environ.get("PRICE_PROVIDER_HOLD_SECONDS", "300"),
        FIXTURE=os.environ.get("PRICE_PROVIDER_FIXTURE", "prices-v1"),
        MAX_CONTENT_LENGTH=4096,
    )
    app.config.update(config or {})
    credentials = [app.config[key] for key in ("API_KEY", "INSPECTION_KEY")]
    if any(not isinstance(key, str) or not key.strip() for key in credentials) or len(set(credentials)) != 2:
        raise ValueError("Provider credentials must be nonempty and distinct")
    for name in ("PLAN_UNITS", "HOLD_SECONDS"):
        value = str(app.config[name])
        if not value.isascii() or not value.isdigit() or int(value) <= 0:
            raise ValueError(name + " must be a positive integer")
        app.config[name] = int(value)
    service = MeteredPrices(fixture=app.config["FIXTURE"], plan_units=app.config["PLAN_UNITS"],
                            hold_seconds=app.config["HOLD_SECONDS"])

    def authorized(header, setting):
        return hmac.compare_digest(request.headers.get(header, "").encode(),
                                   app.config[setting].encode())

    def reply(result):
        status, body = result
        return jsonify(body), status

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    def command(operation):
        if not authorized("X-Api-Key", "API_KEY"):
            return jsonify(error="UNAUTHORIZED"), 401
        body = request.get_json(silent=True)
        return reply(service.execute(operation, request.headers.get("Idempotency-Key"), body))

    @app.post("/snapshots")
    def snapshot():
        return command("snapshot")

    @app.post("/captures")
    def capture():
        return command("capture")

    @app.post("/voids")
    def void():
        return command("void")

    @app.get("/holds/<key>")
    def inspect(key):
        if not authorized("X-Inspection-Key", "INSPECTION_KEY"):
            return jsonify(error="UNAUTHORIZED"), 401
        return reply(service.inspect(key))

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error="INVALID_REQUEST" if error.code in {400, 413, 415} else "NOT_FOUND"), error.code

    return app
