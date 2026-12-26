
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from poolpilot import PoolClosed, QueueFull, TaskPool


def test_concurrent_producers_submit_tasks():
    """Multiple producer threads can safely submit tasks."""

    def calculate(value: int) -> int:
        return value * value

    def producer(pool: TaskPool, start: int) -> list:
        return [
            pool.submit(calculate, number)
            for number in range(start, start + 50)
        ]

    with TaskPool(workers=8, max_pending=500) as pool:
        with ThreadPoolExecutor(max_workers=8) as producers:
            batches = list(
                producers.map(
                    lambda start: producer(pool, start),
                    range(0, 400, 50),
                )
            )

        handles = [handle for batch in batches for handle in batch]

        assert len(handles) == 400
        assert len({handle.id for handle in handles}) == 400

        results = [handle.result(timeout=5) for handle in handles]

        assert results == [number * number for number in range(400)]


def test_admission_capacity_under_contention():
    """Concurrent producers must never exceed max_pending."""

    started = Event()
    release = Event()

    def blocking_task() -> str:
        started.set()
        release.wait(timeout=5)
        return "completed"

    pool = TaskPool(workers=1, max_pending=3)

    try:
        def try_submit(_index: int):
            try:
                return pool.submit_nowait(blocking_task)
            except QueueFull:
                return None

        with ThreadPoolExecutor(max_workers=12) as producers:
            outcomes = list(producers.map(try_submit, range(12)))

        accepted = [item for item in outcomes if item is not None]
        rejected = [item for item in outcomes if item is None]

        assert started.wait(timeout=2)
        assert len(accepted) == 3
        assert len(rejected) == 9

        release.set()

        for handle in accepted:
            assert handle.result(timeout=5) == "completed"

    finally:
        release.set()
        pool.shutdown()


def test_shutdown_rejects_new_submissions():
    """A pool must reject new work after shutdown starts."""

    started = Event()
    release = Event()

    def blocking_task() -> str:
        started.set()
        release.wait(timeout=5)
        return "completed"

    pool = TaskPool(workers=1, max_pending=1)

    try:
        handle = pool.submit(blocking_task)
        assert started.wait(timeout=2)

        pool.shutdown(wait=False)

        try:
            pool.submit_nowait(lambda: "new task")
            assert False, "Expected PoolClosed"
        except PoolClosed:
            pass

        release.set()
        assert handle.result(timeout=5) == "completed"

    finally:
        release.set()
        pool.shutdown()
