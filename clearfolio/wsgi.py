"""Server entrypoint: apply the migrations, then build the app to serve.

Gunicorn calls `build_app()` once per worker. Workers start together, so the
migrator's advisory lock makes the first one apply each pending step and the
others find nothing to do. `create_app()` itself stays free of database work
so HTTP tests can build an app without PostgreSQL.
"""

import os

from clearfolio.app import create_app
from clearfolio.db.migrate import migrate


def build_app():
    migrate(os.environ["CLEARFOLIO_DATABASE_URL"])
    return create_app()
