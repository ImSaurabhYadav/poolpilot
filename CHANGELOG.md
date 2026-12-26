# Changelog

All notable changes to PoolPilot are documented here.

## 0.1.0 - Initial release

- Add a thread-backed task execution pool.
- Add bounded admission control for queued and running tasks.
- Add blocking submission with an optional capacity-wait timeout.
- Add non-blocking submission with `submit_nowait()`.
- Add task handles, lifecycle states, result retrieval, and exception propagation.
- Add cancellation for tasks that have not started.
- Add pool shutdown, including optional cancellation of queued tasks.
- Keep runtime dependencies at zero.
