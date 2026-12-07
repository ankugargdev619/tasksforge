import json
import logging

import pytest

from tasksforge.logging import (
    ContextFilter,
    JsonFormatter,
    bind_job,
    configure_logging,
    unbind_job,
)


def make_record(msg="hello", **extra):
    record = logging.LogRecord("tasksforge.x", logging.INFO, __file__, 1, msg, (), None)
    for k, v in extra.items():
        setattr(record, k, v)
    return record


def test_filter_attaches_bound_fields():
    token = bind_job(job_id="abc", task_name="t")
    record = make_record()
    assert ContextFilter().filter(record) is True
    assert record.job_id == "abc" and record.task_name == "t"
    unbind_job(token)


def test_unbind_restores_previous_context():
    token = bind_job(job_id="abc")
    unbind_job(token)
    record = make_record()
    ContextFilter().filter(record)
    assert not hasattr(record, "job_id")


def test_json_formatter_outputs_valid_json_with_extras():
    out = json.loads(JsonFormatter().format(make_record(attempt=2)))
    assert out["message"] == "hello"
    assert out["level"] == "INFO"
    assert out["attempt"] == "2"


def test_json_formatter_includes_exceptions():
    try:
        raise ValueError("boom")
    except ValueError:
        import sys

        record = make_record()
        record.exc_info = sys.exc_info()
    assert "ValueError: boom" in json.loads(JsonFormatter().format(record))["exception"]


@pytest.fixture
def clean_tasksforge_logger():
    logger = logging.getLogger("tasksforge")
    saved_handlers, saved_level = logger.handlers[:], logger.level
    yield
    logger.handlers, logger.level = saved_handlers, saved_level


def test_configure_logging_is_idempotent():
    configure_logging()
    configure_logging()
    handlers = [
        h
        for h in logging.getLogger("tasksforge").handlers
        if not isinstance(h, logging.NullHandler)
    ]
    assert len(handlers) == 1
