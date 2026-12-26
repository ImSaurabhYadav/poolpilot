
"""Thread-safe admission control for outstanding tasks."""

from threading import Condition
from time import monotonic

from .exceptions import PoolClosed, QueueFull


class AdmissionController:
    """Limits outstanding work, including tasks currently executing."""

    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least 1")

        self._capacity = capacity
        self._in_use = 0
        self._closed = False
        self._condition = Condition()

    def acquire(self, timeout: float | None = None) -> None:
        """Acquire capacity, optionally waiting up to timeout seconds."""
        if timeout is not None and timeout < 0:
            raise ValueError("timeout cannot be negative")

        deadline = None if timeout is None else monotonic() + timeout

        with self._condition:
            while self._in_use >= self._capacity and not self._closed:
                if deadline is None:
                    self._condition.wait()
                    continue

                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise QueueFull("Pool is at max_pending capacity")

                self._condition.wait(timeout=remaining)

            if self._closed:
                raise PoolClosed("Cannot submit to a closed pool")

            self._in_use += 1

    def release(self) -> None:
        """Release one previously acquired capacity slot."""
        with self._condition:
            if self._in_use <= 0:
                raise RuntimeError("Admission capacity released too many times")

            self._in_use -= 1
            self._condition.notify()

    def close(self) -> None:
        """Prevent future acquisitions and wake all waiting submitters."""
        with self._condition:
            self._closed = True
            self._condition.notify_all()
