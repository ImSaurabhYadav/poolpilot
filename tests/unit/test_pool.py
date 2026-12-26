from threading import Event, Thread

import pytest

from poolpilot import PoolClosed, QueueFull, TaskPool, TaskState


def test_submit_returns_result() -> None:
    with TaskPool(workers=2, max_pending=4) as pool:
        handle = pool.submit(lambda x: x * 2, 21)
        assert handle.result(timeout=2) == 42
        assert handle.state is TaskState.SUCCEEDED


def test_exception_is_propagated_and_state_is_failed() -> None:
    def fail() -> None:
        raise ValueError("boom")

    with TaskPool() as pool:
        handle = pool.submit(fail)
        with pytest.raises(ValueError, match="boom"):
            handle.result(timeout=2)
        assert handle.state is TaskState.FAILED


def test_nowait_raises_when_capacity_is_full() -> None:
    started = Event()
    release = Event()

    def blocked() -> None:
        started.set()
        release.wait(timeout=2)

    pool = TaskPool(workers=1, max_pending=1)
    try:
        first = pool.submit(blocked)
        assert started.wait(timeout=1)
        with pytest.raises(QueueFull):
            pool.submit_nowait(lambda: None)
        release.set()
        first.result(timeout=2)
    finally:
        release.set()
        pool.shutdown()


def test_submit_after_shutdown_raises() -> None:
    pool = TaskPool()
    pool.shutdown()
    with pytest.raises(PoolClosed):
        pool.submit(lambda: None)


def test_cancelled_queued_task_releases_capacity() -> None:
    started = Event()
    release = Event()

    def blocked() -> None:
        started.set()
        release.wait(timeout=2)

    pool = TaskPool(workers=1, max_pending=2)
    try:
        running = pool.submit(blocked)
        assert started.wait(timeout=1)
        queued = pool.submit(lambda: "queued")
        assert queued.cancel()
        assert queued.state is TaskState.CANCELLED
        replacement = pool.submit_nowait(lambda: "replacement")
        release.set()
        assert running.result(timeout=2) is None
        assert replacement.result(timeout=2) == "replacement"
    finally:
        release.set()
        pool.shutdown()


def test_running_task_cannot_be_cancelled() -> None:
    started = Event()
    release = Event()

    def blocked() -> str:
        started.set()
        release.wait(timeout=3)
        return "completed"

    pool = TaskPool(workers=1, max_pending=2)
    try:
        handle = pool.submit(blocked)
        assert started.wait(timeout=1)

        assert handle.cancel() is False
        assert handle.state is TaskState.RUNNING

        release.set()
        assert handle.result(timeout=2) == "completed"
        assert handle.state is TaskState.SUCCEEDED
    finally:
        release.set()
        pool.shutdown()


def test_repeated_shutdown_waits_for_running_tasks() -> None:
    started = Event()
    release = Event()

    def blocked() -> None:
        started.set()
        release.wait(timeout=3)

    pool = TaskPool(workers=1)
    handle = pool.submit(blocked)

    try:
        assert started.wait(timeout=1)

        pool.shutdown(wait=False)

        release.set()
        pool.shutdown(wait=True)

        assert handle.done()
        assert handle.state is TaskState.SUCCEEDED
    finally:
        release.set()
        pool.shutdown()


def test_shutdown_can_cancel_queued_tasks() -> None:
    started = Event()
    release = Event()

    def blocked() -> None:
        started.set()
        release.wait(timeout=3)

    pool = TaskPool(workers=1, max_pending=2)

    try:
        running = pool.submit(blocked)
        assert started.wait(timeout=1)

        queued = pool.submit(lambda: "queued")

        pool.shutdown(wait=False, cancel_futures=True)

        assert queued.done()
        assert queued.state is TaskState.CANCELLED

        release.set()
        pool.shutdown(wait=True)

        assert running.state is TaskState.SUCCEEDED
    finally:
        release.set()
        pool.shutdown()


def test_shutdown_wakes_submitter_waiting_for_capacity() -> None:
    started = Event()
    release = Event()
    submit_finished = Event()
    errors: list[PoolClosed] = []

    def blocked() -> None:
        started.set()
        release.wait(timeout=3)

    pool = TaskPool(workers=1, max_pending=1)

    def waiting_submitter() -> None:
        try:
            pool.submit(lambda: "should not run")
        except PoolClosed as exc:
            errors.append(exc)
        finally:
            submit_finished.set()

    try:
        pool.submit(blocked)
        assert started.wait(timeout=1)

        submitter = Thread(target=waiting_submitter)
        submitter.start()

        pool.shutdown(wait=False)

        assert submit_finished.wait(timeout=1)
        submitter.join(timeout=1)

        assert not submitter.is_alive()
        assert len(errors) == 1
        assert isinstance(errors[0], PoolClosed)

    finally:
        release.set()
        pool.shutdown(wait=True)
