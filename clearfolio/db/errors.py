"""Storage failures exposed without leaking the PostgreSQL driver."""


class DatabaseUnavailable(Exception):
    """A database operation could not reach usable storage."""
