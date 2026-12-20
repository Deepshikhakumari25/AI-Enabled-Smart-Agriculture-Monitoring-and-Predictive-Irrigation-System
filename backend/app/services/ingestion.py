import logging
from datetime import datetime, timezone

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    ActuatorEvent,
    DeviceStatus,
    IrrigationHistory,
    SensorReading,
)
from app.schemas.telemetry import (
    ActuatorAckPayload,
    DeviceAlertPayload,
    DeviceStatusPayload,
    TelemetryPayload,
)
from app.services import alerts, automation_service
from app.utils.time import ensure_utc

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def upsert_device(
    db: Session,
    device_id: str,
    online: bool = True,
    ip_address: str | None = None,
    rssi: int | None = None,
    firmware_version: str | None = None,
) -> DeviceStatus:
    device = db.get(DeviceStatus, device_id)
    if device is None:
        device = DeviceStatus(
            device_id=device_id,
            online=online,
            last_seen=_now() if online else None,
            ip_address=ip_address,
            rssi=rssi,
            firmware_version=firmware_version,
            updated_at=_now(),
        )
        db.add(device)
    else:
        device.online = online
        if online:
            device.last_seen = _now()
        if ip_address is not None:
            device.ip_address = ip_address
        if rssi is not None:
            device.rssi = rssi
        if firmware_version is not None:
            device.firmware_version = firmware_version
        device.updated_at = _now()
    db.flush()
    return device


def handle_mqtt_message(topic: str, payload: dict, db: Session) -> bool:
    """Validate and persist one MQTT message. Returns True when handled."""
    settings = get_settings()
    parts = topic.split("/")
    if len(parts) != 3 or parts[0] != settings.mqtt_topic_prefix:
        logger.warning("ignoring MQTT message on unexpected topic %s", topic)
        return False
    suffix = parts[2]
    try:
        if suffix == "telemetry":
            handle_telemetry(db, payload)
        elif suffix == "status":
            handle_status(db, payload)
        elif suffix == "actuators":
            handle_actuator_ack(db, payload)
        elif suffix == "alerts":
            handle_device_alert(db, payload)
        else:
            logger.warning("ignoring unknown MQTT topic suffix %s", suffix)
            return False
    except ValidationError as exc:
        logger.warning("invalid MQTT payload on %s: %s", topic, exc)
        return False
    return True


def handle_telemetry(db: Session, payload: dict) -> SensorReading:
    data = TelemetryPayload.model_validate(payload)
    upsert_device(
        db,
        data.device_id,
        online=True,
        firmware_version=data.firmware_version,
    )
    reading = SensorReading(
        device_id=data.device_id,
        temperature=data.temperature,
        humidity=data.humidity,
        soil_moisture=data.soil_moisture,
        light_intensity=data.light_intensity,
        tank_level=data.tank_level,
        faults=data.faults,
        device_timestamp=data.timestamp,
        received_at=_now(),
    )
    db.add(reading)
    db.flush()

    config = automation_service.get_or_create_config(db)
    _apply_telemetry_alerts(db, data, config)
    if config.mode == "auto" and not config.emergency_stop:
        automation_service.evaluate_reading(db, reading, config)
    return reading


def _apply_telemetry_alerts(db: Session, data: TelemetryPayload, config) -> None:
    faults = set(data.faults)
    device_id = data.device_id

    if data.soil_moisture is None or "soil_moisture" in faults:
        alerts.create_alert(
            db, device_id, "critical", "SOIL_SENSOR_FAULT", "Soil moisture reading invalid or missing"
        )
    else:
        alerts.resolve_alerts(db, device_id, "SOIL_SENSOR_FAULT")

    if (
        data.temperature is None
        or data.humidity is None
        or "temperature" in faults
        or "humidity" in faults
    ):
        alerts.create_alert(
            db, device_id, "warning", "DHT22_FAULT", "Temperature/humidity reading invalid or missing"
        )
    else:
        alerts.resolve_alerts(db, device_id, "DHT22_FAULT")

    if data.light_intensity is None or "light_intensity" in faults:
        alerts.create_alert(db, device_id, "warning", "LDR_FAULT", "Light sensor reading invalid")
    else:
        alerts.resolve_alerts(db, device_id, "LDR_FAULT")

    if data.soil_moisture is not None and data.soil_moisture < 15:
        alerts.create_alert(
            db, device_id, "critical", "SOIL_MOISTURE_CRITICAL", "Soil moisture below 15%"
        )
    else:
        alerts.resolve_alerts(db, device_id, "SOIL_MOISTURE_CRITICAL")

    if data.temperature is not None and data.temperature > 35:
        alerts.create_alert(
            db, device_id, "warning", "TEMPERATURE_HIGH", "Temperature above 35 C"
        )
    else:
        alerts.resolve_alerts(db, device_id, "TEMPERATURE_HIGH")

    if data.tank_level is not None:
        if data.tank_level < config.tank_min_level_percent:
            alerts.create_alert(
                db, device_id, "critical", "TANK_LEVEL_LOW", "Water tank level below minimum"
            )
        else:
            alerts.resolve_alerts(db, device_id, "TANK_LEVEL_LOW")


def handle_status(db: Session, payload: dict) -> DeviceStatus:
    data = DeviceStatusPayload.model_validate(payload)
    device = upsert_device(
        db,
        data.device_id,
        online=data.online,
        ip_address=data.ip_address,
        rssi=data.rssi,
        firmware_version=data.firmware_version,
    )
    if data.online:
        alerts.resolve_alerts(db, data.device_id, "DEVICE_OFFLINE")
    else:
        alerts.create_alert(
            db,
            data.device_id,
            "warning",
            "DEVICE_OFFLINE",
            "Device reported offline (last will or shutdown)",
        )
    return device


def handle_actuator_ack(db: Session, payload: dict) -> ActuatorEvent:
    data = ActuatorAckPayload.model_validate(payload)
    if data.command_id:
        duplicate = db.scalar(
            select(ActuatorEvent).where(
                ActuatorEvent.command_id == data.command_id,
                ActuatorEvent.actuator == data.actuator,
                ActuatorEvent.action == data.state,
                ActuatorEvent.status == data.status,
            )
        )
        if duplicate is not None:
            logger.debug("duplicate actuator ack ignored: %s", data.command_id)
            return duplicate

    upsert_device(db, data.device_id, online=True)
    event = ActuatorEvent(
        device_id=data.device_id,
        actuator=data.actuator,
        action=data.state,
        source="device_ack",
        status=data.status,
        command_id=data.command_id,
        reason=data.reason,
        occurred_at=data.timestamp or _now(),
    )
    db.add(event)
    db.flush()

    if data.status == "rejected":
        alerts.create_alert(
            db,
            data.device_id,
            "warning",
            "COMMAND_REJECTED",
            f"Device rejected {data.actuator} command: {data.reason or 'no reason given'}",
        )
    else:
        alerts.resolve_alerts(db, data.device_id, "COMMAND_REJECTED")

    _track_irrigation(db, event)
    return event


def _track_irrigation(db: Session, event: ActuatorEvent) -> None:
    if (
        event.actuator != "pump"
        or event.action not in ("on", "off")
        or event.status != "ack"
    ):
        return
    open_record = db.scalar(
        select(IrrigationHistory)
        .where(
            IrrigationHistory.device_id == event.device_id,
            IrrigationHistory.ended_at.is_(None),
        )
        .order_by(IrrigationHistory.id.desc())
    )
    if event.action == "on":
        if open_record is None:
            db.add(
                IrrigationHistory(
                    device_id=event.device_id,
                    started_at=ensure_utc(event.occurred_at) or _now(),
                    trigger=event.source,
                    created_at=_now(),
                )
            )
            db.flush()
        return

    if open_record is not None:
        ended = ensure_utc(event.occurred_at) or _now()
        started = ensure_utc(open_record.started_at) or ended
        duration = max(0.0, (ended - started).total_seconds())
        config = automation_service.get_or_create_config(db)
        open_record.ended_at = ended
        open_record.duration_seconds = duration
        open_record.estimated_water_liters = round(config.pump_flow_lpm / 60.0 * duration, 3)
        db.flush()


def handle_device_alert(db: Session, payload: dict) -> None:
    data = DeviceAlertPayload.model_validate(payload)
    upsert_device(db, data.device_id, online=True)
    alerts.create_alert(db, data.device_id, data.severity, data.code, data.message)


def mark_offline_devices(threshold_seconds: int) -> int:
    """Mark stale devices offline. Returns the number of devices changed."""
    from app.database.session import session_scope

    marked = 0
    with session_scope() as db:
        now = _now()
        devices = db.scalars(select(DeviceStatus).where(DeviceStatus.online.is_(True))).all()
        for device in devices:
            last_seen = ensure_utc(device.last_seen)
            if last_seen is None or (now - last_seen).total_seconds() > threshold_seconds:
                device.online = False
                device.updated_at = now
                alerts.create_alert(
                    db,
                    device.device_id,
                    "warning",
                    "DEVICE_OFFLINE",
                    f"No telemetry received for more than {threshold_seconds} seconds",
                )
                marked += 1
    return marked
