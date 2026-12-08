import contextvars
import json
from datetime import UTC, datetime
import logging
from typing import Any

_job_context: contextvars.ContextVar[dict] = contextvars.ContextVar(
    "tasksforge_job_context", default={}
)


def bind_job(**fields: Any) -> contextvars.Token[dict]:
    """Attach fields (job_id, task_name...) to every log record in this async context."""
    return _job_context.set({**_job_context.get(), **fields})


def unbind_job(token: contextvars.Token[dict]) -> None:
    _job_context.reset(token)


class ContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        for key, value in _job_context.get().items():
            setattr(record, key, value)
        return True


_STANDARD = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        payload.update(
            {k: str(v) for k, v in record.__dict__.items() if k not in _STANDARD}
        )
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging(level: int | str = "INFO", json_output: bool = True) -> None:
    handler = logging.StreamHandler()
    handler.addFilter(ContextFilter())
    handler.setFormatter(
        JsonFormatter()
        if json_output
        else logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )

    root = logging.getLogger("tasksforge")
    root.handlers = [h for h in root.handlers if isinstance(h, logging.NullHandler)]
    root.addHandler(handler)
    root.setLevel(level)
