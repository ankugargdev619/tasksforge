import asyncio
from uuid import UUID
import logging

log = logging.getLogger(__name__)


class InMemoryBroker:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[UUID | None] = asyncio.Queue()
        self._closed = False

    async def enqueue(self, job_id: UUID) -> None:
        if self._closed:
            log.warning("enqueue rejected, broker closed", extra={"job_id": job_id})
            raise RuntimeError("broker is closed")
        await self._queue.put(job_id)
        log.debug(
            "job enqueued", extra={"job_id": job_id, "queue_size": self._queue.qsize()}
        )

    async def dequeue(self) -> UUID | None:
        job_id = await self._queue.get()
        log.debug("job dequeued", extra={"job_id": job_id})
        return job_id

    async def close(self, consumers: int) -> None:
        self._closed = True
        for _ in range(consumers):
            await self._queue.put(None)
        log.info("broker closed", extra={"consumers": consumers})
