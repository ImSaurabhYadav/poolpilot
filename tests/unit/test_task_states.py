"""Tests for task lifecycle transitions."""

import pytest

from poolpilot.handles import _TaskRecord
from poolpilot.states import TaskState


def test_valid_task_state_transitions() -> None:
    record = _TaskRecord(1)

    record.transition(TaskState.RUNNING)
    assert record.state is TaskState.RUNNING

    record.transition(TaskState.SUCCEEDED)
    assert record.state is TaskState.SUCCEEDED


@pytest.mark.parametrize(
    ("initial", "next_state"),
    [
        (TaskState.PENDING, TaskState.SUCCEEDED),
        (TaskState.PENDING, TaskState.FAILED),
        (TaskState.RUNNING, TaskState.PENDING),
        (TaskState.SUCCEEDED, TaskState.RUNNING),
        (TaskState.FAILED, TaskState.RUNNING),
        (TaskState.CANCELLED, TaskState.RUNNING),
    ],
)
def test_invalid_task_state_transitions_are_rejected(
    initial: TaskState,
    next_state: TaskState,
) -> None:
    record = _TaskRecord(1)

    if initial is TaskState.RUNNING:
        record.transition(TaskState.RUNNING)
    elif initial in {TaskState.SUCCEEDED, TaskState.FAILED}:
        record.transition(TaskState.RUNNING)
        record.transition(initial)
    elif initial is TaskState.CANCELLED:
        record.transition(TaskState.CANCELLED)

    with pytest.raises(RuntimeError, match="Invalid task state transition"):
        record.transition(next_state)


def test_admission_release_can_only_be_claimed_once() -> None:
    record = _TaskRecord(1)

    assert record.claim_admission_release() is True
    assert record.claim_admission_release() is False
