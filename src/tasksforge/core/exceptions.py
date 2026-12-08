class TasksforgeError(Exception):
    """Base class for all Taskforge errors."""


class InvalidTransitionError(TasksforgeError):
    pass


class DuplicateTaskError(TasksforgeError):
    pass


class UnknownTaskError(TasksforgeError):
    pass


class JobNotFoundError(TasksforgeError):
    pass


class EngineNotRunningError(TasksforgeError):
    pass
