"""Compose the local demo operator helper independently of the member API."""

from functools import partial
import os

from flask import Flask

from _internal.operator_browser.repository import Scenarios, StorageUnavailable
from _internal.operator_browser.routes import register_routes
from _internal.operator_browser.service import inspect_scenario, recent_scenarios
from clearfolio.integrations.inspection import ProviderInspection


def create_app(database_url=None, provider_url=None, inspection_key=None):
    app = Flask(__name__)
    app.config["TRUSTED_HOSTS"] = ["127.0.0.1"]
    app.config["DEBUG"] = False
    scenarios = Scenarios(database_url or os.environ["CLEARFOLIO_DATABASE_URL"])
    provider = ProviderInspection(
        provider_url or os.environ["CLEARFOLIO_PROVIDER_URL"],
        inspection_key if inspection_key is not None else os.environ["PRICE_PROVIDER_INSPECTION_KEY"],
    )

    @app.errorhandler(StorageUnavailable)
    def database_unavailable(_error):
        return {"error": "DATABASE_UNAVAILABLE"}, 503

    register_routes(app, partial(recent_scenarios, scenarios),
                    partial(inspect_scenario, scenarios, provider))
    return app
