"""Swagger UI served from the contract file (ticket #19).

Ch. 2 §2.8: the published contract drives the client workflow. The page loads
the same OpenAPI file the tests validate against; the bearer scheme in that file
is what appears in Swagger UI's Authorize dialog. All UI assets are vendored
under `static/swagger-ui` (Swagger UI 5.29.0, Apache-2.0) so the demo needs no
network. Version 5 is required: 4.x cannot render an OpenAPI 3.1 contract.
Authorization stays in page memory (`persistAuthorization: false`), so the
bearer token is never written to browser storage; a reload asks for it again.
"""

from pathlib import Path

from flask import Blueprint, Response, send_file, send_from_directory

bp = Blueprint("docs", __name__)

PACKAGE_DIR = Path(__file__).resolve().parent.parent
ASSET_DIR = PACKAGE_DIR / "static" / "swagger-ui"
CONTRACT_PATH = PACKAGE_DIR.parent / "contracts" / "clearfolio-openapi.yaml"

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>ClearFolio API</title>
  <link rel="icon" type="image/png" href="/docs/assets/favicon-32x32.png">
  <link rel="stylesheet" href="/docs/assets/swagger-ui.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="/docs/assets/swagger-ui-bundle.js"></script>
  <script>
    window.ui = SwaggerUIBundle({
      url: "/openapi.yaml",
      dom_id: "#swagger-ui",
      validatorUrl: null,
      persistAuthorization: false
    });
  </script>
</body>
</html>
"""


@bp.get("/docs")
def swagger_ui():
    return Response(PAGE, mimetype="text/html")


@bp.get("/openapi.yaml")
def openapi():
    return send_file(CONTRACT_PATH, mimetype="application/yaml", max_age=0)


@bp.get("/docs/assets/<path:name>")
def asset(name):
    return send_from_directory(ASSET_DIR, name)
