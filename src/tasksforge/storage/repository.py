from typing import Protocol, runtime_checkable
from uuid import UUID

from tasksforge.core.job import Job
from tasksforge.core.states import JobState


@runtime_checkable
class JobRepository(Protocol):
    async def add(self, job: Job) -> None: ...

    async def get(self, job_id: UUID) -> Job:
        """Return a copy of the job. Raises JobNotFoundError if missing."""
        ...

    async def save(self, job: Job) -> None:
        """Overwrite an existing job. Raises JobNotFoundError if missing."""
        ...

    async def claim(self, job_id: UUID) -> Job | None:
        """Atomically move QUEUED -> RUNNING.

        Returns the running job, or None if the job is missing or not QUEUED
        (another worker won the race).
        """
        ...

    async def list_by_status(self, *states: JobState) -> list[Job]: ...
