"""Pure token and development CLI boundaries (Ch. 8, ADR-0004)."""

import json
import subprocess
import sys
import time

import pytest
import jwt

from clearfolio.auth import InvalidToken, TokenAuth


def claims():
    now = int(time.time())
    auth = TokenAuth.from_environment()
    return {"sub": "g1-member", "iss": auth.issuer, "aud": auth.audience,
            "iat": now, "exp": now + 3600}


def rejected_token(case):
    auth = TokenAuth.from_environment()
    body = claims()
    secret, algorithm = auth.secret, "HS256"
    if case == "garbage":
        return "not-a-jwt"
    if case == "forged":
        secret = "another-secret-with-at-least-32-bytes"
    elif case == "none":
        secret, algorithm = None, "none"
    elif case == "expired":
        body["iat"], body["exp"] = 1, 2
    elif case == "audience":
        body["aud"] = "another-service"
    elif case == "issuer":
        body["iss"] = "another-issuer"
    elif case.startswith("missing-"):
        del body[case.removeprefix("missing-")]
    elif case == "tampered":
        token = auth.mint("g1-outsider")
        header, _, signature = token.split(".")
        import base64
        payload = base64.urlsafe_b64encode(json.dumps(body).encode()).rstrip(b"=").decode()
        return f"{header}.{payload}.{signature}"
    return jwt.encode(body, secret, algorithm=algorithm)


REJECTED_CASES = ["garbage", "forged", "none", "expired", "audience", "issuer", "tampered",
                  *[f"missing-{c}" for c in ("sub", "iss", "aud", "iat", "exp")]]


@pytest.mark.dod4
@pytest.mark.parametrize("case", REJECTED_CASES)
def test_verification_rejects_untrusted_tokens(case):
    with pytest.raises(InvalidToken):
        TokenAuth.from_environment().verify(rejected_token(case))


@pytest.mark.parametrize("secret", [None, "x" * 31])
def test_app_construction_requires_at_least_32_secret_bytes(monkeypatch, secret):
    from clearfolio.app import create_app

    if secret is None:
        monkeypatch.delenv("CLEARFOLIO_TOKEN_SECRET", raising=False)
    else:
        monkeypatch.setenv("CLEARFOLIO_TOKEN_SECRET", secret)
    with pytest.raises(ValueError, match="CLEARFOLIO_TOKEN_SECRET.*32 bytes"):
        create_app()


def test_auth_has_no_http_or_database_imports():
    result = subprocess.run(
        [sys.executable, "-c", "import sys; import clearfolio.auth; "
         "assert not any(m == 'flask' or m.startswith(('flask.', 'clearfolio.routes', "
         "'clearfolio.db', 'psycopg')) for m in sys.modules)"],
        text=True, capture_output=True,
    )
    assert result.returncode == 0, result.stderr


def test_development_cli_mints_a_one_hour_verified_identity():
    from clearfolio.auth import TokenAuth

    before = int(time.time())
    result = subprocess.run(
        [sys.executable, "-m", "clearfolio.auth", "g1-member"],
        text=True, capture_output=True, check=True,
    )
    token = result.stdout.strip()
    auth = TokenAuth.from_environment()
    assert auth.verify(token) == "g1-member"
    # Read only to assert lifetime; identity above went through verification.
    import base64
    claims = json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "=="))
    assert before <= claims["iat"] <= int(time.time())
    assert claims["exp"] - claims["iat"] == 3600
    assert result.stderr == ""
