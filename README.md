# PoolPilot

A lightweight concurrent task execution engine for Python applications.

PoolPilot is being developed as a small, explicit layer over Python's execution
primitives. The initial milestone provides a thread-backed pool with bounded
outstanding work and task handles.

## Current status

Early development. The initial implementation is intentionally narrow:
- Thread-based execution
- Bounded outstanding tasks (`max_pending`)
- Blocking submission with an optional timeout
- Non-blocking submission via `submit_nowait`
- Task state and result/exception access through `TaskHandle`

Process and asyncio backends, retries, richer shutdown policies, and metrics are
planned but are not part of this initial implementation.

## Quick start

```python
from poolpilot import TaskPool

def square(value: int) -> int:
    return value * value

with TaskPool(workers=4, max_pending=20) as pool:
    handles = [pool.submit(square, number) for number in range(10)]
    results = [handle.result() for handle in handles]

print(results)
```

`max_pending` limits all outstanding tasks, including tasks currently running.
When capacity is exhausted, `submit` waits for capacity. Use `timeout` to bound
that wait, or `submit_nowait` to fail immediately with `QueueFull`.

## Development

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest
```

## License

MIT
