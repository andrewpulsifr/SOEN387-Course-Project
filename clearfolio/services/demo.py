"""Demo credentials prepared once at startup for the fixed seeded subjects (#24).

Ch. 8 auth.py's issue(), held server-side: the API mints one-hour tokens for
exactly the eight seeded subjects when explicit demo mode starts, keeps them
in process memory and never mints for a subject named in a request. Role
labels only describe the seeded personas; every domain request still verifies
the token and reads current database membership (ADR-0004).
"""

from dataclasses import dataclass
import time

from clearfolio.auth import TOKEN_LIFETIME_SECONDS
from clearfolio.db.seed import SEEDED_GROUPS, SUBJECT_ROLES, subject_name


@dataclass(frozen=True)
class DemoCredentials:
    launch_id: str
    expires_at: int
    profiles: tuple

    def bootstrap(self):
        """The JSON body the enabled demo page receives (no-store)."""
        return {
            "launchId": self.launch_id,
            "expiresAt": self.expires_at,
            "profiles": [dict(profile) for profile in self.profiles],
        }


def prepare_demo_credentials(token_auth, launch_id, now=None):
    """Mint the fixed seeded profiles' tokens with one shared issue time."""
    issued = int(time.time()) if now is None else int(now)
    profiles = tuple(
        {
            "subject": subject,
            "groupId": group,
            "role": role or "outsider",
            "token": token_auth.mint(subject, now=issued),
        }
        for group in SEEDED_GROUPS
        for suffix, role in SUBJECT_ROLES
        for subject in (subject_name(group, suffix),)
    )
    return DemoCredentials(launch_id or "", issued + TOKEN_LIFETIME_SECONDS, profiles)
