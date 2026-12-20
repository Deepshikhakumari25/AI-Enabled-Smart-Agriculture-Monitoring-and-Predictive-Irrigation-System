import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.mqtt.service import MqttService
from app.models import ActuatorEvent, AutomationConfig
from app.schemas.control import ActuatorControlRequest, CommandResponse


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def new_command_id() -> str:
    return uuid.uuid4().hex


def build_mode_command(mode: str) -> dict:
    return {
        "command_id": new_command_id(),
        "type": "mode",
        "mode": mode,
        "source": "dashboard",
        "timestamp": _now_iso(),
    }


def build_actuator_command(actuator: str, action: str, reason: str | None = None) -> dict:
    payload = {
        "command_id": new_command_id(),
        "type": "actuator",
        "actuator": actuator,
        "action": action,
        "source": "manual",
        "timestamp": _now_iso(),
    }
    if reason:
        payload["reason"] = reason[:200]
    return payload


def build_config_command(config: AutomationConfig) -> dict:
    return {
        "command_id": new_command_id(),
        "type": "config",
        "source": "config",
        "timestamp": _now_iso(),
        "thresholds": {
            "soil_on": config.soil_on_threshold,
            "soil_off": config.soil_off_threshold,
            "temperature_on": config.temperature_on_threshold,
            "temperature_off": config.temperature_off_threshold,
            "light_on": config.light_on_threshold,
            "light_off": config.light_off_threshold,
            "pump_max_runtime_s": config.pump_max_runtime_seconds,
            "pump_cooldown_s": config.pump_cooldown_seconds,
        },
    }


def build_emergency_command(action: str) -> dict:
    return {
        "command_id": new_command_id(),
        "type": "emergency",
        "action": action,  # stop | clear
        "source": "dashboard",
        "timestamp": _now_iso(),
    }


def control_actuator(
    db: Session, mqtt: MqttService, request: ActuatorControlRequest
) -> CommandResponse:
    published_topic = ""
    if request.switch_to_manual:
        mode_payload = build_mode_command("manual")
        published_topic = mqtt.publish_command(request.device_id, mode_payload)

    payload = build_actuator_command(request.actuator, request.action, request.reason)
    published_topic = mqtt.publish_command(request.device_id, payload)

    db.add(
        ActuatorEvent(
            device_id=request.device_id,
            actuator=request.actuator,
            action=request.action,
            source="manual",
            status="sent",
            command_id=payload["command_id"],
            reason=request.reason,
            occurred_at=datetime.now(timezone.utc),
        )
    )
    db.flush()
    return CommandResponse(
        command_id=payload["command_id"],
        published=True,
        topic=published_topic,
        detail="command published; actuator state is confirmed asynchronously by the device ack",
    )
