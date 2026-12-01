"""Shared test setup.

Tests never read `.env`. They set the environment the app expects here, with
test-only values, so `python3 -m pytest` passes on a clean checkout.
"""

import os
import json
import secrets

TEST_ENV = {
    "CLEARFOLIO_TOKEN_SECRET": "test-only-secret-not-for-use-at-least-32-bytes",
    "CLEARFOLIO_TOKEN_ISSUER": "clearfolio-test",
    "CLEARFOLIO_TOKEN_AUDIENCE": "clearfolio-api-test",
    "CLEARFOLIO_DEMO_SESSION_SECRET": secrets.token_urlsafe(48),
    "CLEARFOLIO_DEMO_PASSCODES": json.dumps({
        f"g{g}-{suffix}": secrets.token_urlsafe(24)
        for g in (1, 2) for suffix in ("member", "approver1", "approver2", "outsider")}),
    "CLEARFOLIO_DATABASE_URL": os.environ.get(
        "CLEARFOLIO_TEST_DATABASE_URL",
        "postgresql://clearfolio:clearfolio@127.0.0.1:5432/clearfolio_test",
    ),
}
os.environ.update(TEST_ENV)
os.environ.pop("CLEARFOLIO_DEBUG", None)
# Tests choose a fixture explicitly; a shell value must not change the default.
os.environ.pop("CLEARFOLIO_PRICE_FIXTURE", None)

# Database fixtures (ticket #5); imported after the environment is set.
from dbfixtures import (  # noqa: E402,F401
    db_template, db_template_name, empty_database, fresh_db,
)
