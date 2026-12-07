class TaskforgeError(Exception):
    """Base class for all Taskforge errors."""


class InvalidTransitionError(TaskforgeError):
    pass


class DuplicateTaskError(TaskforgeError):
    pass


class UnknownTaskError(TaskforgeError):
    pass


class JobNotFoundError(TaskforgeError):
    pass


class EngineNotRunningError(TaskforgeError):
    pass
