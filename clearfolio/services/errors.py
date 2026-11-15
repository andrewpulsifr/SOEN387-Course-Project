"""Protocol-free group operation failures, translated at the HTTP edge."""


class NotFound(Exception):
    """A group resource is absent or invisible to this identity."""


class ServiceUnavailable(Exception):
    """Storage cannot currently serve a group operation."""


class InvalidRequest(Exception):
    """The request does not conform to the contract's JSON schema."""


class InvalidTrade(Exception):
    """Schema-valid terms do not describe a supported trade."""


class TradeConflict(Exception):
    """An authorized proposal cannot be analyzed in its current state."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)
