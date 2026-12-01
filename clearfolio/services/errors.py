"""Protocol-free group operation failures, translated at the HTTP edge."""


class NotFound(Exception):
    """A group resource is absent or invisible to this identity."""


class Forbidden(Exception):
    """A current group member lacks the required role."""


class ServiceUnavailable(Exception):
    """Storage cannot currently serve a group operation."""


class InvalidRequest(Exception):
    """The request does not conform to the contract's JSON schema."""


class InvalidTrade(Exception):
    """Schema-valid terms do not describe a supported trade."""


CONFLICT_MESSAGES = {
    "IDEMPOTENCY_KEY_REUSED": "The idempotency key was used for a different request.",
    "PROPOSAL_ALREADY_COMMITTED": "The proposal is already committed.",
    "PROPOSAL_AUTHOR_UNKNOWN": "The proposal author is unknown. Copy its terms to a new draft.",
    "REVISION_REQUIRED": "Read revision history and supply expectedRevision for these edited terms.",
    "STALE_REVISION": "The proposal revision has changed. Read its current terms and revision.",
    "CHANGES_REQUESTED": "Resolve all outstanding change requests before applying.",
    "APPROVAL_REQUIRED": "An independent approver must approve before applying.",
    "STALE_PORTFOLIO": "The portfolio version has changed.",
    "SCENARIO_MISMATCH": "The scenario does not belong to this proposal.",
    "SCENARIO_NOT_READY": "The scenario is not ready.",
    "STALE_SCENARIO": "The scenario analyzed an older portfolio version.",
    "INSUFFICIENT_CASH": "The portfolio has insufficient cash.",
    "INSUFFICIENT_SHARES": "The portfolio has insufficient shares.",
}


class TradeConflict(Exception):
    """An authorized proposal cannot be analyzed or committed in its current state."""

    def __init__(self, code, current_version=None, *, stored_body=None):
        self.code = code
        self.current_version = current_version
        self.body = stored_body if stored_body is not None else {
            "code": code, "message": CONFLICT_MESSAGES[code],
        }
        if stored_body is None and code == "STALE_PORTFOLIO":
            self.body["currentVersion"] = current_version
        super().__init__(code)
