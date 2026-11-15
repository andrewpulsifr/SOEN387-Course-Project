"""Storage failures exposed without leaking the PostgreSQL driver."""


class DatabaseUnavailable(Exception):
    """A database operation could not reach usable storage."""


class TransactionDeadlocked(Exception):
    """SQLSTATE 40P01 aborted the transaction; the whole command may retry."""
