"""Public exception types."""


class QueueFull(TimeoutError):
    """Raised when no admission capacity is available."""


class PoolClosed(RuntimeError):
    """Raised when submitting work to a pool that is shutting down or closed."""
