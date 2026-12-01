"""Demo-only credential checking and bounded sessions (ADR-0011).

HTTP adapters handle cookies; this service handles fixed seeded identities.
Domain authorization remains database-backed on each bearer call.
"""

import hmac
import json
import time

import jwt

from clearfolio.auth import InvalidToken, TOKEN_LIFETIME_SECONDS
from clearfolio.db.seed import SEEDED_GROUPS, SUBJECT_ROLES, subject_name
from clearfolio.services.errors import InvalidRequest


class DemoSessions:
    def __init__(self, token_auth, config):
        self.token_auth = token_auth
        self.secret = config["DEMO_SESSION_SECRET"]
        if len(self.secret.encode()) < 32 or self.secret == token_auth.secret:
            raise ValueError("A separate DEMO_SESSION_SECRET of at least 32 bytes is required.")
        try:
            self.passcodes = json.loads(config["DEMO_PASSCODES"])
        except (ValueError, TypeError):
            raise ValueError("DEMO_PASSCODES must be a seeded username-to-passcode JSON object.") from None
        self.accounts = {
            subject_name(group, suffix): {"groupId": group, "role": role or "outsider"}
            for group in SEEDED_GROUPS for suffix, role in SUBJECT_ROLES
        }
        if (not isinstance(self.passcodes, dict) or not self.passcodes
                or any(name not in self.accounts or not isinstance(code, str)
                       or not 1 <= len(code) <= 256 for name, code in self.passcodes.items())):
            raise ValueError("DEMO_PASSCODES must configure only seeded accounts with nonempty passcodes.")
        self.seconds = int(config["DEMO_SESSION_SECONDS"])
        if not 1 <= self.seconds <= TOKEN_LIFETIME_SECONDS:
            raise ValueError("DEMO_SESSION_SECONDS must be between 1 and 3600.")

    def sign_in(self, body):
        if (not isinstance(body, dict) or set(body) != {"username", "passcode"}
                or not isinstance(body["username"], str) or not 1 <= len(body["username"]) <= 80
                or not isinstance(body["passcode"], str) or not 1 <= len(body["passcode"]) <= 256):
            raise InvalidRequest()
        expected = self.passcodes.get(body["username"])
        matches = hmac.compare_digest((expected or "").encode(), body["passcode"].encode())
        if expected is None or not matches:
            raise InvalidToken()
        now = int(time.time())
        return jwt.encode({"sub": body["username"], "iat": now, "exp": now + self.seconds,
                           "iss": "clearfolio-demo-session", "aud": "demo-bootstrap"},
                          self.secret, algorithm="HS256")

    def bootstrap(self, cookie):
        try:
            claims = jwt.decode(cookie or "", self.secret, algorithms=["HS256"],
                issuer="clearfolio-demo-session", audience="demo-bootstrap",
                options={"require": ["sub", "iat", "exp", "iss", "aud"]})
            subject = claims["sub"]
            if subject not in self.passcodes:
                raise InvalidToken()
        except (jwt.InvalidTokenError, TypeError):
            raise InvalidToken() from None
        return {"subject": subject, **self.accounts[subject], "expiresAt": claims["exp"],
                "token": self.token_auth.mint(subject, now=claims["iat"],
                    lifetime=claims["exp"] - claims["iat"])}
