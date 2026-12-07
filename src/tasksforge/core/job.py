from datetime import UTC, datetime
from uuid import UUID, uuid4

from typing import Any
from pydantic import BaseModel, Field
from tasksforge.core.states import TERMINAL_STATUS, JobState, validate_transitions


def _now() -> datetime:
    return datetime.now(UTC)


class Job(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    task_name: str = Field(min_length=1)
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = Field(default_factory=dict)
    status: JobState = JobState.PENDING
    created_at: datetime = Field(default_factory=_now)
    started_at: datetime | None = None
    finished_at: datetime | None = None
    result: Any = None
    error: str | None = None
    retry_count: int = Field(default=0, ge=0)
    max_retries: int = Field(default=0, ge=0)

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL_STATUS

    def transitions(self, new: JobState) -> None:
        validate_transitions(self.status, new)
        self.status = new
        if new is JobState.RUNNING:
            self.started_at = _now()
        elif new in TERMINAL_STATUS:
            self.finished_at = _now()
