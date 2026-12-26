# Contributing to PoolPilot

Thanks for your interest in contributing to PoolPilot.

## Development environment

PoolPilot supports Python 3.10 and newer. Create a virtual environment from the repository root:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install the package in editable mode with its development tools:

```bash
python -m pip install -e ".[dev]"
```

## Run checks

Run the linter and test suite before submitting a change:

```bash
ruff check .
pytest --cov=poolpilot --cov-report=term-missing
```

## Contribution guidelines

- Keep runtime dependencies at zero unless a dependency is essential and its addition is discussed first.
- Preserve Python 3.10 compatibility unless a version change is explicitly agreed.
- Add or update tests for behaviour changes, especially concurrency, cancellation, admission control, and shutdown.
- Document public API changes and behavioural limitations.
- Keep pull requests focused and explain the problem they solve.

## Pull requests

1. Create a focused branch.
2. Make the change and add tests.
3. Run Ruff and the test suite locally.
4. Open a pull request describing the change, its rationale, and any compatibility implications.
