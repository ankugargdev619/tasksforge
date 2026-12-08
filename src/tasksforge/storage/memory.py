import logging
from uuid import UUID

from tasksforge.core.exceptions import JobNotFoundError
from tasksforge.core.job import Job
from tasksforge.core.states import JobState


log = logging.getLogger(__name__)


class InMemoryJobRepository:
    def __init__(self) -> None:
        self._jobs: dict[UUID, Job] = {}

    async def add(self, job: Job) -> None:
        self._jobs[job.id] = job.model_copy(deep=True)
        log.debug("job added", extra={"job_id": job.id})

    async def get(self, job_id: UUID) -> Job:
        try:
            return self._jobs[job_id].model_copy(deep=True)
        except KeyError:
            raise JobNotFoundError(f"job {job_id} not found") from None

    async def save(self, job: Job) -> None:
        if job.id not in self._jobs:
            raise JobNotFoundError(f"job {job.id} not found")
        self._jobs[job.id] = job.model_copy(deep=True)
        log.debug("job saved", extra={"job_id": job.id, "status": job.status})

    async def claim(self, job_id: UUID) -> Job | None:
        job = self._jobs.get(job_id)
        if job is None or job.status is not JobState.QUEUED:
            log.debug("claim lost", extra={"job_id": job_id})
            return None
        # No await between the check above and the write below, so on a
        # single event loop this is atomic, which is the equivalent of
        # UPDATE ... WHERE status = 'queued'
        job.transitions(JobState.RUNNING)
        log.debug("job claimed", extra={"job_id": job_id})
        return job.model_copy(deep=True)

    async def list_by_status(self, *states: JobState) -> list[Job]:
        return [
            j.model_copy(deep=True) for j in self._jobs.values() if j.status in states
        ]
