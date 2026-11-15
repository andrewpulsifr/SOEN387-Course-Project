"""Composition root: builds the Flask app and wires its parts.

Ch. 5's `app.py` builds one module-level app; here a factory does it so each
test builds an isolated app and configuration comes from the environment.
"""

import os

from flask import Flask

from clearfolio.auth import TokenAuth
from clearfolio.routes import errors, health, portfolio, request_log

DEFAULT_MAX_CONTENT_LENGTH = 64 * 1024  # bytes; larger bodies get 400


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DEBUG=os.environ.get("CLEARFOLIO_DEBUG") == "1",
        MAX_CONTENT_LENGTH=DEFAULT_MAX_CONTENT_LENGTH,
        PROPAGATE_EXCEPTIONS=False,
        DATABASE_URL=os.environ.get("CLEARFOLIO_DATABASE_URL"),
    )
    app.config.update(config or {})
    app.extensions["token_auth"] = TokenAuth.from_environment()

    request_log.register(app)
    errors.register(app)
    app.register_blueprint(health.bp)
    app.register_blueprint(portfolio.bp)
    return app
