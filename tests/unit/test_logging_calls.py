import logging
from uuid import uuid4
from tasksforge.brokers.memory import InMemoryBroker
from tasksforge.core.registry import TaskRegistry


async def handler(): ...


def test_registry_logs_registration_at_debug(caplog):
    with caplog.at_level(logging.DEBUG, logger="tasksforge"):
        TaskRegistry().register(handler)
    record = caplog.records[-1]
    assert record.message == "task registered"
    assert record.task_name == "handler"


async def test_broker_logs_enqueue_and_dequeue(caplog):
    broker = InMemoryBroker()
    jid = uuid4()
    with caplog.at_level(logging.DEBUG, logger="tasksforge"):
        await broker.enqueue(jid)
        await broker.dequeue()
    assert [r.message for r in caplog.records] == ["job enqueued", "job dequeued"]


async def test_closing_broker_logs_at_info(caplog):
    with caplog.at_level(logging.INFO, logger="tasksforge"):
        await InMemoryBroker().close(consumers=2)
    assert caplog.records[-1].levelno == logging.INFO
    assert caplog.records[-1].consumers == 2
