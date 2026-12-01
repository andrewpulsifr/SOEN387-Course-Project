"""Composition root: builds the Flask app and wires its parts.

Ch. 5's `app.py` builds one module-level app; here a factory does it so each
test builds an isolated app and configuration comes from the environment.
"""

import os

from flask import Flask

from clearfolio.auth import TokenAuth
from clearfolio.db.proposals import PostgresProposalRepository
from clearfolio.fixture import DEFAULT_FIXTURE_NAME, select_fixture
from clearfolio.routes import (
    docs, errors, health, portfolio, proposals, request_log, scenarios, workspace,
)
from clearfolio.services.demo import DemoSessions
from clearfolio.services.proposals import ProposalService

DEFAULT_MAX_CONTENT_LENGTH = 64 * 1024  # bytes; larger bodies get 400


def create_app(config=None, *, proposal_repository_factory=PostgresProposalRepository):
    """Wire persistence explicitly; deployment config never selects test adapters."""
    app = Flask(__name__)
    app.config.update(
        DEBUG=os.environ.get("CLEARFOLIO_DEBUG") == "1",
        MAX_CONTENT_LENGTH=DEFAULT_MAX_CONTENT_LENGTH,
        PROPAGATE_EXCEPTIONS=False,
        DATABASE_URL=os.environ.get("CLEARFOLIO_DATABASE_URL"),
        # One immutable packaged fixture per process; unsupported names fail here.
        PRICE_FIXTURE=os.environ.get("CLEARFOLIO_PRICE_FIXTURE", DEFAULT_FIXTURE_NAME),
        # Explicit, default-off local demo; only "1" enables it.
        DEMO_MODE=os.environ.get("CLEARFOLIO_DEMO_MODE") == "1",
        DEMO_LAUNCH_ID=os.environ.get("CLEARFOLIO_DEMO_LAUNCH_ID", ""),
        DEMO_SESSION_SECRET=os.environ.get("CLEARFOLIO_DEMO_SESSION_SECRET", ""),
        DEMO_PASSCODES=os.environ.get("CLEARFOLIO_DEMO_PASSCODES", ""),
        DEMO_SESSION_SECONDS=os.environ.get("CLEARFOLIO_DEMO_SESSION_SECONDS", "3600"),
    )
    app.config.update(config or {})
    app.extensions["token_auth"] = TokenAuth.from_environment()
    if app.config["DEMO_MODE"]:
        app.extensions["demo_sessions"] = DemoSessions(app.extensions["token_auth"], app.config)
    app.extensions["price_fixture"] = select_fixture(app.config["PRICE_FIXTURE"])
    app.extensions["proposal_service"] = ProposalService(
        proposal_repository_factory(app.config["DATABASE_URL"]),
        app.extensions["price_fixture"],
    )

    request_log.register(app)
    errors.register(app)
    app.register_blueprint(docs.bp)
    app.register_blueprint(health.bp)
    app.register_blueprint(portfolio.bp)
    app.register_blueprint(proposals.bp)
    app.register_blueprint(scenarios.bp)
    app.register_blueprint(workspace.bp)
    return app
