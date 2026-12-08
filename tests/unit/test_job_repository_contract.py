from uuid import uuid4
import pytest
from tasksforge.core.exceptions import JobNotFoundError
from tasksforge.core.job import Job
from tasksforge.core.states import JobState
from tasksforge.storage.memory import InMemoryJobRepository
from tasksforge.storage.repository import JobRepository


@pytest.fixture(params=[InMemoryJobRepository], ids=["memory"])
def repo(request) -> JobRepository:
    return request.param()


def queued_job(**kwargs) -> Job:
    job = Job(task_name="t", **kwargs)
    job.transitions(JobState.QUEUED)
    return job


def test_in_memory_repo_satisfies_protocol():
    assert isinstance(InMemoryJobRepository(), JobRepository)


async def test_add_and_then_get_round_trips(repo):
    job = queued_job(args=(1, "a"), kwargs={"k": [1, 2]})
    await repo.add(job)
    assert await repo.get(job.id) == job


async def test_get_unknown_raises(repo):
    with pytest.raises(JobNotFoundError):
        await repo.get(uuid4())


async def test_get_returns_a_copy(repo):
    job = queued_job()
    await repo.add(job)
    fetched = await repo.get(job.id)
    fetched.transitions(JobState.RUNNING)
    assert (await repo.get(job.id)).status is JobState.QUEUED


async def test_add_stores_a_copy(repo):
    job = queued_job()
    await repo.add(job)
    job.transitions(JobState.RUNNING)
    assert (await repo.get(job.id)).status is JobState.QUEUED


async def test_save_overwrites(repo):
    job = queued_job()
    await repo.add(job)
    job.transitions(JobState.RUNNING)
    job.transitions(JobState.SUCCEEDED)
    job.result = {"ok": True}
    await repo.save(job)
    assert await repo.get(job.id) == job


async def test_save_unknown_raises(repo):
    with pytest.raises(JobNotFoundError):
        await repo.save(queued_job())


async def test_claim_moves_queued_to_running(repo):
    job = queued_job()
    await repo.add(job)
    claimed = await repo.claim(job.id)
    assert claimed is not None
    assert claimed.status is JobState.RUNNING
    assert claimed.started_at is not None
    assert (await repo.get(job.id)).status is JobState.RUNNING


async def test_second_claim_loses(repo):
    job = queued_job()
    await repo.add(job)
    assert await repo.claim(job.id) is not None
    assert await repo.claim(job.id) is None


async def test_claim_unknown_returns_none(repo):
    assert await repo.claim(uuid4()) is None


async def test_claim_non_queued_returns_none(repo):
    job = Job(task_name="t")
    await repo.add(job)
    assert await repo.claim(job.id) is None


async def test_list_by_status_filters(repo):
    a, b, c = queued_job(), queued_job(), Job(task_name="t")
    for j in (a, b, c):
        await repo.add(j)
    await repo.claim(b.id)

    assert {j.id for j in await repo.list_by_status(JobState.QUEUED)} == {a.id}
    assert {
        j.id for j in await repo.list_by_status(JobState.QUEUED, JobState.RUNNING)
    } == {a.id, b.id}
    assert await repo.list_by_status(JobState.FAILED) == []
