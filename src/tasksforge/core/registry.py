from collections.abc import Awaitable, Callable
import inspect
from typing import Any

from tasksforge.core.exceptions import DuplicateTaskError, UnknownTaskError
import logging

log = logging.getLogger(__name__)

Handler = Callable[..., Awaitable[Any]]


class TaskRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, Handler] = {}

    def register(self, handler: Handler, name: str | None = None) -> str:
        if not inspect.iscoroutinefunction(handler):
            raise TypeError("handler must be an async function")
        name = name or handler.__name__
        if name in self._handlers:
            raise DuplicateTaskError(f"Task {name!r} is already registered")
        self._handlers[name] = handler
        log.debug("task registered", extra={"task_name": name})
        return name

    def get(self, name: str) -> Handler:
        try:
            return self._handlers[name]
        except KeyError:
            raise UnknownTaskError(f"unknown task {name!r}") from None

    def resolve_name(self, task: str | Handler) -> str:
        if isinstance(task, str):
            self.get(task)
            return task
        for name, handler in self._handlers.items():
            if handler is task:
                return name
        raise UnknownTaskError(f"task {task!r} is not registered")
