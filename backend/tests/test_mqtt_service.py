import json

import pytest

from app.config import Settings
from app.mqtt.service import MqttService, MqttUnavailable


class FakeMessage:
    def __init__(self, topic: str, payload: bytes) -> None:
        self.topic = topic
        self.payload = payload


def test_publish_without_connection_returns_false():
    service = MqttService(Settings(mqtt_enabled=False))
    assert service.is_connected is False
    assert service.publish("farm/node1/control", {"x": 1}) is False


def test_publish_command_raises_when_unavailable():
    service = MqttService(Settings(mqtt_enabled=False))
    with pytest.raises(MqttUnavailable):
        service.publish_command("node1", {"command_id": "abc"})


def test_valid_json_message_is_queued():
    service = MqttService(Settings(mqtt_enabled=False))
    service._on_message(
        None, None, FakeMessage("farm/node1/telemetry", json.dumps({"device_id": "node1"}).encode())
    )
    assert service._queue.qsize() == 1
    topic, payload = service._queue.get_nowait()
    assert topic == "farm/node1/telemetry"
    assert payload == {"device_id": "node1"}


def test_non_json_message_is_discarded():
    service = MqttService(Settings(mqtt_enabled=False))
    service._on_message(None, None, FakeMessage("farm/node1/telemetry", b"not-json"))
    assert service._queue.qsize() == 0


def test_non_object_json_is_discarded():
    service = MqttService(Settings(mqtt_enabled=False))
    service._on_message(None, None, FakeMessage("farm/node1/telemetry", b"[1, 2, 3]"))
    assert service._queue.qsize() == 0
