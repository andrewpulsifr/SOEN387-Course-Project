"""Server entrypoint: migrate, seed, then build the app to serve.

Gunicorn calls `build_app()` once per worker. Workers start together, so the
migrator's advisory lock makes the first one apply each pending step and the
others find nothing to do. The seed also serializes workers and runs in one
transaction, refusing partial initialization. `create_app()` stays free of database work
so HTTP tests can build an app without PostgreSQL.
"""

import os

from clearfolio.app import create_app
from clearfolio.db.migrate import migrate
from clearfolio.db.seed import seed


def build_app():
    conninfo = os.environ["CLEARFOLIO_DATABASE_URL"]
    migrate(conninfo)
    seed(conninfo)
    return create_app()
