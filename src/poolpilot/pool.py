"""Thread-backed task pool."""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from itertools import count
from threading import Lock
from typing import TypeVar

from .admission import AdmissionController
from .exceptions import PoolClosed
from .handles import TaskHandle, _TaskRecord
from .states import TaskState

T = TypeVar("T")


class TaskPool:
    """Execute synchronous callables in a bounded thread pool.

    `max_pending` is the maximum number of outstanding tasks, counting both
    queued and running work. `submit` blocks while admission capacity is full.
    """

    def __init__(self, workers: int = 4, max_pending: int = 100) -> None:
        if workers < 1:
            raise ValueError("workers must be at least 1")
        if max_pending < 1:
            raise ValueError("max_pending must be at least 1")

        self._executor = ThreadPoolExecutor(max_workers=workers)
        self._admission = AdmissionController(max_pending)
        self._ids = count(1)
        self._lock = Lock()
        self._closed = False

    def submit(
        self,
        fn: Callable[..., T],
        /,
        *args: object,
        timeout: float | None = None,
        **kwargs: object,
    ) -> TaskHandle[T]:
        """Submit work, waiting up to `timeout` for admission capacity.

        The timeout applies to waiting for capacity, not to task execution.
        """
        with self._lock:
            if self._closed:
                raise PoolClosed("Cannot submit to a closed pool")

        self._admission.acquire(timeout=timeout)

        # Keep the closed check and executor submission atomic with respect
        # to shutdown starting.
        with self._lock:
            if self._closed:
                self._admission.release()
                raise PoolClosed("Cannot submit to a closed pool")

            record = _TaskRecord(next(self._ids))
            try:
                future: Future[T] = self._executor.submit(
                    self._run, record, fn, args, kwargs
                )
            except BaseException:
                self._admission.release()
                raise

        future.add_done_callback(
            lambda completed: self._on_done(record, completed)
        )
        return TaskHandle(future, record)

    def submit_nowait(
        self,
        fn: Callable[..., T],
        /,
        *args: object,
        **kwargs: object,
    ) -> TaskHandle[T]:
        """Submit immediately or raise QueueFull if the pool is at capacity."""
        return self.submit(fn, *args, timeout=0, **kwargs)

    @staticmethod
    def _run(
        record: _TaskRecord,
        fn: Callable[..., T],
        args: tuple[object, ...],
        kwargs: dict[str, object],
    ) -> T:
        record.transition(TaskState.RUNNING)
        try:
            result = fn(*args, **kwargs)
        except BaseException:
            record.transition(TaskState.FAILED)
            raise
        else:
            record.transition(TaskState.SUCCEEDED)
            return result

    def _on_done(self, record: _TaskRecord, future: Future[object]) -> None:
        # Normal completion is finalized in _run before Future waiters wake.
        # A cancelled Future never enters _run, so its state is finalized here.
        try:
            if future.cancelled():
                record.transition(TaskState.CANCELLED)
            elif not record.state.terminal:
                # Defensive fallback for an unexpected executor-level failure.
                if future.exception() is not None:
                    record.transition(TaskState.FAILED)
                else:
                    record.transition(TaskState.SUCCEEDED)
        finally:
            if record.claim_admission_release():
                self._admission.release()

    def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
        """Stop accepting work and shut down the worker threads.

        Repeated calls are safe. A later call with `wait=True` still waits for
        workers even if an earlier call used `wait=False`.
        """
        with self._lock:
            self._closed = True

        self._admission.close()
        self._executor.shutdown(wait=wait, cancel_futures=cancel_futures)

    def __enter__(self) -> "TaskPool":  # noqa
        with self._lock:
            if self._closed:
                raise PoolClosed("Cannot enter a closed pool")
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.shutdown(wait=True)