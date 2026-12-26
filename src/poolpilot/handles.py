"""User-facing handle and internal task record."""

from concurrent.futures import Future
from threading import Lock
from typing import ClassVar, Generic, TypeVar

from .states import TaskState

T = TypeVar("T")


class _TaskRecord:
    """Thread-safe state shared by a pool worker and its task handle."""

    _ALLOWED_TRANSITIONS: ClassVar[dict[TaskState, frozenset[TaskState]]] = {
        TaskState.PENDING: frozenset({TaskState.RUNNING, TaskState.CANCELLED}),
        TaskState.RUNNING: frozenset({TaskState.SUCCEEDED, TaskState.FAILED}),
        TaskState.SUCCEEDED: frozenset(),
        TaskState.FAILED: frozenset(),
        TaskState.CANCELLED: frozenset(),
    }

    def __init__(self, task_id: int) -> None:
        self.task_id = task_id
        self._state = TaskState.PENDING
        self._lock = Lock()
        self._admission_released = False

    @property
    def state(self) -> TaskState:
        with self._lock:
            return self._state

    def transition(self, new_state: TaskState) -> None:
        """Move to a permitted state or raise for an invalid transition."""
        with self._lock:
            allowed = self._ALLOWED_TRANSITIONS[self._state]
            if new_state not in allowed:
                raise RuntimeError(
                    f"Invalid task state transition: "
                    f"{self._state.value} -> {new_state.value}"
                )
            self._state = new_state

    def claim_admission_release(self) -> bool:
        """Return True once, ensuring this task releases capacity only once."""
        with self._lock:
            if self._admission_released:
                return False
            self._admission_released = True
            return True


class TaskHandle(Generic[T]):
    """A stable reference to a submitted task and its eventual outcome."""

    def __init__(self, future: Future[T], record: _TaskRecord) -> None:
        self._future = future
        self._record = record

    @property
    def id(self) -> int:
        return self._record.task_id

    @property
    def state(self) -> TaskState:
        return self._record.state

    def result(self, timeout: float | None = None) -> T:
        """Return the task result, or raise its exception."""
        return self._future.result(timeout=timeout)

    def exception(self, timeout: float | None = None) -> BaseException | None:
        """Return the task exception, if it failed."""
        return self._future.exception(timeout=timeout)

    def done(self) -> bool:
        return self._future.done()

    def cancel(self) -> bool:
        """Attempt to cancel the task if it has not started running."""
        return self._future.cancel()
