from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.models import ActuatorEvent, IrrigationHistory, SensorReading


def _pump_ack(device: str, state: str, when: datetime, command_id: str) -> dict:
    return {
        "device_id": device,
        "command_id": command_id,
        "actuator": "pump",
        "state": state,
        "status": "ack",
        "timestamp": when.isoformat(),
    }


def test_invalid_telemetry_is_rejected(db, publish, telemetry_payload, device_id):
    assert publish("telemetry", telemetry_payload(device_id, soil_moisture=120.0)) is False
    count = db.scalar(
        select(func.count()).select_from(SensorReading).where(SensorReading.device_id == device_id)
    )
    assert count == 0


def test_invalid_device_id_is_rejected(publish, telemetry_payload):
    payload = telemetry_payload("node1")
    payload["device_id"] = "bad/device"
    assert publish("telemetry", payload) is False


def test_unknown_topic_is_rejected(db):
    from app.services.ingestion import handle_mqtt_message

    assert handle_mqtt_message("farm/node1/unknown", {"device_id": "node1"}, db) is False


def test_duplicate_actuator_ack_is_stored_once(db, publish, device_id):
    now = datetime.now(timezone.utc)
    ack = _pump_ack(device_id, "on", now, "cmd-dedupe-1")
    publish("actuators", ack)
    publish("actuators", ack)
    count = db.scalar(
        select(func.count())
        .select_from(ActuatorEvent)
        .where(ActuatorEvent.command_id == "cmd-dedupe-1")
    )
    assert count == 1


def test_irrigation_history_from_pump_acks(db, publish, device_id):
    start = datetime.now(timezone.utc) - timedelta(seconds=90)
    end = start + timedelta(seconds=60)
    publish("actuators", _pump_ack(device_id, "on", start, "cmd-irr-1"))
    publish("actuators", _pump_ack(device_id, "off", end, "cmd-irr-2"))

    history = db.scalar(
        select(IrrigationHistory)
        .where(IrrigationHistory.device_id == device_id)
        .order_by(IrrigationHistory.id.desc())
    )
    assert history is not None
    assert history.ended_at is not None
    assert abs(history.duration_seconds - 60.0) < 1.0
    # default flow rate is 4 L/min -> 4 L in one minute
    assert abs(history.estimated_water_liters - 4.0) < 0.1


def test_status_offline_creates_and_resolves_alert(db, publish, device_id):
    from app.models import Alert

    publish("status", {"device_id": device_id, "online": False})
    offline = db.scalar(
        select(Alert).where(
            Alert.device_id == device_id, Alert.code == "DEVICE_OFFLINE", Alert.resolved.is_(False)
        )
    )
    assert offline is not None

    publish("status", {"device_id": device_id, "online": True, "ip_address": "192.0.2.10"})
    db.expire_all()
    resolved = db.scalar(
        select(Alert).where(
            Alert.device_id == device_id, Alert.code == "DEVICE_OFFLINE", Alert.resolved.is_(True)
        )
    )
    assert resolved is not None


def test_device_alert_message_creates_alert(db, publish, device_id):
    from app.models import Alert

    publish(
        "alerts",
        {
            "device_id": device_id,
            "severity": "critical",
            "code": "PUMP_MAX_RUNTIME",
            "message": "Pump exceeded maximum runtime",
        },
    )
    alert = db.scalar(
        select(Alert).where(Alert.device_id == device_id, Alert.code == "PUMP_MAX_RUNTIME")
    )
    assert alert is not None
    assert alert.severity == "critical"


def test_rejected_command_creates_alert(db, publish, device_id):
    from app.models import Alert

    publish(
        "actuators",
        {
            "device_id": device_id,
            "command_id": "cmd-rejected-1",
            "actuator": "pump",
            "state": "on",
            "status": "rejected",
            "reason": "device is in automatic mode",
        },
    )
    alert = db.scalar(
        select(Alert).where(Alert.device_id == device_id, Alert.code == "COMMAND_REJECTED")
    )
    assert alert is not None


def test_offline_watchdog_marks_stale_device(db, device_id):
    from datetime import datetime, timedelta, timezone

    from app.models import Alert, DeviceStatus
    from app.services.ingestion import mark_offline_devices, upsert_device

    device = upsert_device(db, device_id, online=True)
    device.last_seen = datetime.now(timezone.utc) - timedelta(minutes=10)
    db.commit()

    marked = mark_offline_devices(threshold_seconds=60)
    assert marked >= 1

    db.expire_all()
    refreshed = db.get(DeviceStatus, device_id)
    assert refreshed is not None
    assert refreshed.online is False
    alert = db.scalar(
        select(Alert).where(
            Alert.device_id == device_id,
            Alert.code == "DEVICE_OFFLINE",
            Alert.resolved.is_(False),
        )
    )
    assert alert is not None
