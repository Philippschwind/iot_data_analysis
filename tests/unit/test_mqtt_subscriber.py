
import json
from unittest.mock import Mock

import pytest

from backend.mqtt_subscriber import MQTTSubscriber


pytestmark = pytest.mark.unit


@pytest.fixture
def handler():
    return Mock()


@pytest.fixture
def subscriber(handler):
    return MQTTSubscriber(
        host="localhost",
        message_handler=handler,
    )


def test_valid_message(
    subscriber, handler, sensor_data
):
    message = Mock()
    message.topic = "devices/raspberry01"
    message.payload = json.dumps(sensor_data).encode("utf-8")

    subscriber._on_message(None, None, message)

    handler.assert_called_once_with(sensor_data)


@pytest.mark.parametrize(
    "payload",
    [
        b"invalid-json",
        b"\xff",
        b"[1, 2, 3]",
        b"null",
        b"123",
    ],
)
def test_invalid_message(
    subscriber, handler, payload
):
    message = Mock()
    message.topic = "devices/raspberry01"
    message.payload = payload

    subscriber._on_message(None, None, message)

    handler.assert_not_called()


def test_handler_exception(
    subscriber, handler, sensor_data, caplog
):
    handler.side_effect = RuntimeError(
        "Database unavailable"
    )

    message = Mock()
    message.topic = "devices/raspberry01"
    message.payload = json.dumps(sensor_data).encode("utf-8")

    subscriber._on_message(None, None, message)

    assert "Message processing failed" in caplog.text
