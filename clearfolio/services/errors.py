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


class TradeConflict(Exception):
    """An authorized proposal cannot be analyzed or committed in its current state."""

    def __init__(self, code, current_version=None):
        self.code = code
        self.current_version = current_version
        super().__init__(code)
