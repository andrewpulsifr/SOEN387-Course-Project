"""Protocol-free group operation failures, translated at the HTTP edge."""


class NotFound(Exception):
    """A group resource is absent or invisible to this identity."""


class ServiceUnavailable(Exception):
    """Storage cannot currently serve a group operation."""
