from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.telemetry import (
    ActuatorAckPayload,
    DeviceAlertPayload,
    DeviceStatusPayload,
    TelemetryPayload,
)


def test_valid_telemetry_payload():
    payload = TelemetryPayload.model_validate(
        {
            "device_id": "node1",
            "temperature": 29.5,
            "humidity": 65.0,
            "soil_moisture": 42.0,
            "light_intensity": 450,
            "timestamp": "2026-12-20T10:00:00Z",
        }
    )
    assert payload.soil_moisture == 42.0
    assert payload.timestamp == datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def test_naive_timestamp_becomes_utc():
    payload = TelemetryPayload.model_validate(
        {"device_id": "node1", "timestamp": "2026-12-20T10:00:00"}
    )
    assert payload.timestamp is not None
    assert payload.timestamp.tzinfo == timezone.utc


@pytest.mark.parametrize(
    "field,value",
    [
        ("soil_moisture", 120.0),
        ("soil_moisture", -1.0),
        ("humidity", 120.0),
        ("light_intensity", -5),
        ("temperature", 200.0),
    ],
)
def test_out_of_range_values_rejected(field, value):
    with pytest.raises(ValidationError):
        TelemetryPayload.model_validate({"device_id": "node1", field: value})


def test_invalid_device_id_rejected():
    with pytest.raises(ValidationError):
        TelemetryPayload.model_validate({"device_id": "bad device id"})


def test_faults_and_null_sensor_values_accepted():
    payload = TelemetryPayload.model_validate(
        {"device_id": "node1", "soil_moisture": None, "faults": ["soil_moisture"]}
    )
    assert payload.soil_moisture is None
    assert payload.faults == ["soil_moisture"]


def test_status_payload():
    payload = DeviceStatusPayload.model_validate(
        {"device_id": "node1", "online": True, "rssi": -60, "ip_address": "192.0.2.5"}
    )
    assert payload.online is True
    with pytest.raises(ValidationError):
        DeviceStatusPayload.model_validate({"device_id": "node1", "rssi": 10})


def test_actuator_ack_status_literal():
    ack = ActuatorAckPayload.model_validate(
        {
            "device_id": "node1",
            "command_id": "abc",
            "actuator": "pump",
            "state": "on",
            "status": "ack",
        }
    )
    assert ack.status == "ack"
    with pytest.raises(ValidationError):
        ActuatorAckPayload.model_validate(
            {
                "device_id": "node1",
                "command_id": "abc",
                "actuator": "pump",
                "state": "on",
                "status": "whatever",
            }
        )


def test_alert_payload_severity():
    with pytest.raises(ValidationError):
        DeviceAlertPayload.model_validate(
            {"device_id": "node1", "severity": "emergency", "code": "X", "message": "m"}
        )
