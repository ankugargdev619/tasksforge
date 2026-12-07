import logging
from uuid import uuid4

import pytest

from tasksforge.brokers.base import Broker
from tasksforge.brokers.memory import InMemoryBroker


async def test_enqueue_after_close_raises_and_warns(caplog):
    broker = InMemoryBroker()
    await broker.close(consumers=1)
    with caplog.at_level(logging.WARNING, logger="tasksforge"):
        with pytest.raises(RuntimeError, match="closed"):
            await broker.enqueue(uuid4())
    assert caplog.records[-1].levelno == logging.WARNING


def test_in_memory_broker_satisfies_broker_protocol():
    assert isinstance(InMemoryBroker(), Broker)


def test_object_without_methods_is_not_a_broker():
    assert not isinstance(object(), Broker)
