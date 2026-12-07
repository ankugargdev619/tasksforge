import pytest
from tasksforge.core.exceptions import DuplicateTaskError, UnknownTaskError
from tasksforge.core.registry import TaskRegistry


async def send_email(): ...
async def other(): ...
def not_async(): ...


def test_sync_function_rejected():
    with pytest.raises(TypeError, match="async"):
        TaskRegistry().register(not_async)


def test_duplicate_name_rejected():
    r = TaskRegistry()
    r.register(send_email)
    with pytest.raises(DuplicateTaskError, match="already"):
        r.register(send_email)


def test_get_returns_registered_handler():
    r = TaskRegistry()
    r.register(send_email)
    assert r.get("send_email") is send_email


def test_get_unknown_raises():
    with pytest.raises(UnknownTaskError, match="unknown"):
        TaskRegistry().get("nope")


def test_resolve_name_with_string():
    r = TaskRegistry()
    r.register(send_email)
    assert r.resolve_name("send_email") == "send_email"


def test_resolve_name_with_function():
    r = TaskRegistry()
    r.register(send_email, name="mail")
    assert r.resolve_name(send_email) == "mail"


def test_resolve_name_unregistered_function_raises():
    with pytest.raises(UnknownTaskError, match="not registered"):
        TaskRegistry().resolve_name(send_email)


def test_resolve_name_unknown_string_raises():
    with pytest.raises(UnknownTaskError):
        TaskRegistry().resolve_name("nope")


def test_resolve_name_skips_non_matching_handlers():
    r = TaskRegistry()
    r.register(other)
    r.register(send_email)
    assert r.resolve_name(send_email) == "send_email"


def test_resolve_name_unregistered_function_with_others_registered():
    r = TaskRegistry()
    r.register(other)
    with pytest.raises(UnknownTaskError, match="not registered"):
        r.resolve_name(send_email)
