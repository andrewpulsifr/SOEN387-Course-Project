"""Protocol-free HS256 identities and a development-only mint CLI.

Ch. 8 auth.py's pinned verification, adapted by ADR-0004 to a shared secret.
Group membership is deliberately absent here: services load it from storage.
"""

import argparse
from dataclasses import dataclass
import os
import time

import jwt

TOKEN_LIFETIME_SECONDS = 3600


class InvalidToken(ValueError):
    """The caller has not supplied a verifiable identity."""


@dataclass(frozen=True)
class TokenAuth:
    secret: str
    issuer: str
    audience: str

    @classmethod
    def from_environment(cls):
        secret = os.environ.get("CLEARFOLIO_TOKEN_SECRET", "")
        if len(secret.encode("utf-8")) < 32:
            raise ValueError("CLEARFOLIO_TOKEN_SECRET must contain at least 32 bytes.")
        settings = []
        for name in ("CLEARFOLIO_TOKEN_ISSUER", "CLEARFOLIO_TOKEN_AUDIENCE"):
            value = os.environ.get(name)
            if not value:
                raise ValueError(f"{name} must be set.")
            settings.append(value)
        return cls(secret, *settings)

    def mint(self, subject, now=None, lifetime=TOKEN_LIFETIME_SECONDS):
        """Development CLI and verified demo sessions only (ADR-0011)."""
        if not isinstance(subject, str) or not subject:
            raise ValueError("Subject must be a nonempty string.")
        now = int(time.time()) if now is None else int(now)
        return jwt.encode(
            {"sub": subject, "iss": self.issuer, "aud": self.audience,
             "iat": now, "exp": now + lifetime},
            self.secret, algorithm="HS256",
        )

    def verify(self, token):
        """Yield only the subject, or a failure independent of HTTP and SQL."""
        try:
            claims = jwt.decode(
                token, self.secret, algorithms=["HS256"],
                issuer=self.issuer, audience=self.audience,
                options={"require": ["sub", "iss", "aud", "iat", "exp"]},
            )
            if not claims["sub"]:
                raise InvalidToken("Invalid identity token.")
            return claims["sub"]
        except jwt.InvalidTokenError:
            raise InvalidToken("Invalid identity token.") from None


def main():
    parser = argparse.ArgumentParser(description="Development only: mint a one-hour identity token.")
    parser.add_argument("subject")
    args = parser.parse_args()
    try:
        print(TokenAuth.from_environment().mint(args.subject))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
