"""HTTP interfaces for the loopback-only operator helper."""

from flask import current_app


def register_routes(app, recent, inspect):
    @app.get("/")
    def index():
        return current_app.send_static_file("index.html")

    @app.get("/api/scenarios")
    def list_scenarios():
        return {"scenarios": recent()}

    @app.get("/api/scenarios/<scenario_id>")
    def scenario_details(scenario_id):
        detail = inspect(scenario_id)
        if detail is None:
            return {"error": "NOT_FOUND"}, 404
        return detail

    @app.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response
