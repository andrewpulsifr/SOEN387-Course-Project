"""Readiness policy: database access plus both migrations, apart from liveness.

Course: chapter11/app.py:29-50, with dependency checks moved out of the route
to retain the project's three layers (accepted design section 6).
"""

from clearfolio.db.health import migrations_applied


def is_ready(conninfo):
    return bool(conninfo) and migrations_applied(conninfo)
