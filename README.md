# PoolPilot

**A lightweight concurrent task execution engine for Python.**

PoolPilot provides a simple, bounded interface for executing synchronous Python tasks concurrently using the Python standard library.

It is designed for applications that need controlled task submission, predictable execution limits, and straightforward task lifecycle management without introducing an external message broker or runtime dependencies.

## Features

- **Thread-based execution:** Execute synchronous Python callables concurrently.
- **Bounded task submission:** Control the maximum number of outstanding tasks using `max_pending`.
- **Blocking submission:** Wait for capacity when the pool is full, with an optional timeout.
- **Non-blocking submission:** Use `submit_nowait()` to reject tasks immediately when capacity is unavailable.
- **Task handles:** Retrieve results, inspect exceptions, check execution state, and attempt cancellation.
- **Lifecycle management:** Gracefully shut down the pool and optionally cancel queued tasks.
- **Zero runtime dependencies:** Built entirely on the Python standard library.

## Installation

PoolPilot requires Python 3.10 or newer.

```bash
pip install poolpilot
```

## Quick Start

```python
from poolpilot import TaskPool


def square(number: int) -> int:
    return number * number


with TaskPool(workers=4, max_pending=20) as pool:
    handles = [
        pool.submit(square, number)
        for number in range(10)
    ]

    results = [handle.result() for handle in handles]

print(results)
```

Output:

```text
[0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
```

## How It Works

PoolPilot uses a thread pool to execute synchronous callables.

Two configuration parameters control execution:

| Parameter | Description |
|---|---|
| `workers` | Maximum number of worker threads. |
| `max_pending` | Maximum number of outstanding tasks, including queued and running tasks. |

For example:

```python
pool = TaskPool(workers=4, max_pending=20)
```

This allows up to four tasks to execute simultaneously, while no more than twenty tasks can be outstanding.

## Task Submission

### Blocking Submission

`submit()` waits until capacity becomes available.

```python
handle = pool.submit(square, 10)
result = handle.result()
```

An optional timeout limits how long submission waits for capacity. It does not limit task execution time.

```python
from poolpilot import QueueFull

try:
    handle = pool.submit(square, 10, timeout=2)
except QueueFull:
    print("Pool capacity is currently exhausted")
```

### Non-blocking Submission

Use `submit_nowait()` when you do not want the calling thread to wait for capacity.

```python
try:
    handle = pool.submit_nowait(square, 10)
except QueueFull:
    print("Task was not accepted because the pool is full")
```

## Task Handles

Every accepted task returns a `TaskHandle`.

```python
handle = pool.submit(square, 10)

print(handle.id)
print(handle.state)
print(handle.done())

result = handle.result()
print(result)
```

A task handle provides:

| Property / Method | Description |
|---|---|
| `id` | Unique task identifier within the pool. |
| `state` | Current task lifecycle state. |
| `result(timeout=None)` | Retrieve the result or raise the task exception. |
| `exception(timeout=None)` | Retrieve the task exception. |
| `done()` | Check whether execution has completed. |
| `cancel()` | Attempt to cancel a task that has not started. |

### Task States

Tasks move through the following lifecycle:

- `PENDING`
- `RUNNING`
- `SUCCEEDED`
- `FAILED`
- `CANCELLED`

Terminal states are `SUCCEEDED`, `FAILED`, and `CANCELLED`.

## Exception Handling

Exceptions raised by submitted functions are propagated when retrieving the result.

```python
def divide(a: int, b: int) -> float:
    return a / b


with TaskPool() as pool:
    handle = pool.submit(divide, 10, 0)

    try:
        print(handle.result())
    except ZeroDivisionError:
        print("Task execution failed")
```

The task state becomes `FAILED` when its callable raises an exception.

## Cancellation and Shutdown

PoolPilot supports cancellation of tasks that have not started executing.

```python
handle = pool.submit(square, 10)

if handle.cancel():
    print("Task cancelled")
```

Running Python threads cannot be forcibly stopped safely. Calling `cancel()` on an already running task therefore does not terminate its execution.

Pools can be shut down explicitly:

```python
pool.shutdown()
```

Queued tasks can optionally be cancelled during shutdown:

```python
pool.shutdown(wait=True, cancel_futures=True)
```

Using a context manager is recommended for ordinary application code:

```python
with TaskPool(workers=4, max_pending=20) as pool:
    handle = pool.submit(square, 5)
    print(handle.result())
```

## Current Status

PoolPilot is in early development.

**Available in version 0.1.0:**

- Thread-backed task execution
- Bounded admission control
- Task handles and lifecycle states
- Result and exception handling
- Task cancellation
- Shutdown management

**Planned:**

- Process-based execution
- Asyncio-based execution
- Retry policies
- Execution statistics and metrics
- Additional task scheduling and execution policies

These planned capabilities are not part of the current release.

## Design Philosophy

PoolPilot aims to provide:

- A lightweight abstraction over Python's execution primitives.
- Explicit concurrency and admission-control behaviour.
- Minimal dependencies and infrastructure requirements.
- Clear task lifecycle and shutdown semantics.

The project prioritizes predictable behaviour and a small public API over unnecessary abstraction.

## License

PoolPilot is released under the MIT License.
