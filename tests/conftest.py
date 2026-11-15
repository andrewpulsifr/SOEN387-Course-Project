"""Shared test setup.

Tests never read `.env`. They set the environment the app expects here, with
test-only values, so `python3 -m pytest` passes on a clean checkout.
"""

import os

TEST_ENV = {
    "CLEARFOLIO_TOKEN_SECRET": "test-only-secret-not-for-use",
    "CLEARFOLIO_TOKEN_ISSUER": "clearfolio-test",
    "CLEARFOLIO_TOKEN_AUDIENCE": "clearfolio-api-test",
    "CLEARFOLIO_DATABASE_URL": "postgresql://clearfolio:clearfolio@127.0.0.1:5432/clearfolio_test",
}
os.environ.update(TEST_ENV)
os.environ.pop("CLEARFOLIO_DEBUG", None)
