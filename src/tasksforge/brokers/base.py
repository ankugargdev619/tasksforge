from typing import Protocol, runtime_checkable
from uuid import UUID


@runtime_checkable
class Broker(Protocol):
    async def enqueue(self, job_id: UUID) -> None: ...

    async def dequeue(self) -> UUID | None:
        """Return the next job id, or None when the consumer should stop."""
        ...

    async def close(self, consumers: int) -> None: ...
