from threading import Event, Thread
from time import monotonic

import pytest

from poolpilot import PoolClosed, QueueFull
from poolpilot.admission import AdmissionController


def test_admission_capacity_and_release() -> None:
    admission = AdmissionController(1)
    admission.acquire()
    with pytest.raises(QueueFull):
        admission.acquire(timeout=0)
    admission.release()
    admission.acquire(timeout=0)
    admission.release()


def test_capacity_must_be_positive() -> None:
    with pytest.raises(ValueError):
        AdmissionController(0)


def test_zero_timeout_fails_immediately_when_full() -> None:
    admission = AdmissionController(capacity=1)
    admission.acquire()

    try:
        with pytest.raises(QueueFull):
            admission.acquire(timeout=0)
    finally:
        admission.release()


def test_positive_timeout_raises_queue_full() -> None:
    admission = AdmissionController(capacity=1)
    admission.acquire()

    try:
        start = monotonic()

        with pytest.raises(QueueFull):
            admission.acquire(timeout=0.1)

        elapsed = monotonic() - start
        assert elapsed >= 0.08
        assert elapsed < 1.0
    finally:
        admission.release()


def test_close_wakes_multiple_waiting_threads() -> None:
    admission = AdmissionController(capacity=1)
    admission.acquire()

    waiter_count = 3
    started = [Event() for _ in range(waiter_count)]
    finished = [Event() for _ in range(waiter_count)]
    errors: list[PoolClosed] = []

    def waiter(index: int) -> None:
        started[index].set()
        try:
            admission.acquire()
        except PoolClosed as exc:
            errors.append(exc)
        finally:
            finished[index].set()

    threads = [
        Thread(target=waiter, args=(index,))
        for index in range(waiter_count)
    ]

    try:
        for thread in threads:
            thread.start()

        assert all(event.wait(timeout=1) for event in started)

        admission.close()

        assert all(event.wait(timeout=1) for event in finished)

        assert len(errors) == waiter_count

        for thread in threads:
            thread.join(timeout=1)
            assert not thread.is_alive()
    finally:
        admission.release()


def test_release_after_close_is_allowed() -> None:
    admission = AdmissionController(capacity=1)
    admission.acquire()

    admission.close()
    admission.release()

    with pytest.raises(PoolClosed):
        admission.acquire()


def test_acquire_after_close_raises_pool_closed() -> None:
    admission = AdmissionController(capacity=2)
    admission.close()

    with pytest.raises(PoolClosed):
        admission.acquire()
