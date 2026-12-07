from pydantic import ValidationError
import pytest
import time_machine
from datetime import UTC, datetime
from tasksforge.core.exceptions import InvalidTransitionError
from tasksforge.core.job import Job
from tasksforge.core.states import TERMINAL_STATUS, JobState

FROZEN = datetime(2026, 1, 2, tzinfo=UTC)


def running_job() -> Job:
    job = Job(task_name="t")
    job.transitions(JobState.QUEUED)
    job.transitions(JobState.RUNNING)
    return job


@pytest.mark.parametrize("terminal", sorted(TERMINAL_STATUS))
@time_machine.travel(FROZEN, tick=False)
def test_finished_at_set_for_every_terminal_state(terminal):
    job = running_job()
    job.transitions(terminal)
    assert job.status is terminal
    assert job.is_terminal is True
    assert job.finished_at == FROZEN


@pytest.mark.parametrize("terminal", sorted(TERMINAL_STATUS))
def test_terminal_job_cannot_transition_further(terminal):
    job = running_job()
    job.transitions(terminal)
    with pytest.raises(InvalidTransitionError):
        job.transitions(JobState.RUNNING)


def test_finished_at_is_not_set_while_running():
    assert running_job().finished_at is None


def test_new_job_defaults():
    job = Job(task_name="t")
    assert job.status is JobState.PENDING
    assert job.started_at is None and job.finished_at is None
    assert job.is_terminal is False


@time_machine.travel(datetime(2026, 1, 1, tzinfo=UTC), tick=False)
def test_started_at_set_on_running():
    job = Job(task_name="t")
    job.transitions(JobState.QUEUED)
    job.transitions(JobState.RUNNING)
    assert job.started_at == datetime(2026, 1, 1, tzinfo=UTC)


@time_machine.travel(datetime(2026, 1, 1, tzinfo=UTC), tick=False)
@pytest.mark.parametrize("terminal", [JobState.CANCELLED])
def test_finished_at_set_on_terminal(terminal):
    job = Job(task_name="t")
    job.transitions(JobState.QUEUED)
    job.transitions(terminal)
    assert job.is_terminal is True
    assert job.finished_at == datetime(2026, 1, 1, tzinfo=UTC)


def test_illegal_transition_leaves_job_unchanged():
    job = Job(task_name="t")
    with pytest.raises(InvalidTransitionError):
        job.transitions(JobState.RUNNING)
    assert job.status is JobState.PENDING and job.started_at is None


def test_validation_rejects_bad_input():
    with pytest.raises(ValidationError):
        Job(task_name="")
    with pytest.raises(ValidationError):
        Job(task_name="t", retry_count=-1)
