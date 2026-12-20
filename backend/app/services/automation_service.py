import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.automation.engine import (
    ActuatorSnapshot,
    Decision,
    Readings,
    Thresholds,
    evaluate,
)
from app.models import ActuatorEvent, AutomationConfig, AutomationLog, SensorReading

logger = logging.getLogger(__name__)

ACTUATORS = ("pump", "fan", "grow_light")


def get_or_create_config(db: Session) -> AutomationConfig:
    config = db.scalar(select(AutomationConfig).order_by(AutomationConfig.id).limit(1))
    if config is None:
        config = AutomationConfig(updated_at=datetime.now(timezone.utc))
        db.add(config)
        db.flush()
    return config


def latest_actuator_snapshot(db: Session, device_id: str) -> ActuatorSnapshot:
    events = db.scalars(
        select(ActuatorEvent)
        .where(ActuatorEvent.device_id == device_id)
        .order_by(ActuatorEvent.occurred_at.desc(), ActuatorEvent.id.desc())
        .limit(100)
    ).all()
    states: dict[str, bool] = {}
    for event in events:
        if event.actuator in ACTUATORS and event.actuator not in states:
            if event.action in ("on", "off"):
                states[event.actuator] = event.action == "on"
    return ActuatorSnapshot(
        pump=states.get("pump", False),
        fan=states.get("fan", False),
        grow_light=states.get("grow_light", False),
    )


def thresholds_from_config(config: AutomationConfig) -> Thresholds:
    return Thresholds(
        soil_on=config.soil_on_threshold,
        soil_off=config.soil_off_threshold,
        temperature_on=config.temperature_on_threshold,
        temperature_off=config.temperature_off_threshold,
        light_on=config.light_on_threshold,
        light_off=config.light_off_threshold,
    )


def evaluate_reading(
    db: Session, reading: SensorReading, config: AutomationConfig
) -> list[Decision]:
    """Evaluate the rules and record divergent recommendations.

    The ESP32 is authoritative; the backend records what the rules would do so
    the dashboards can show drift between the edge controller and the policy.
    """
    current = latest_actuator_snapshot(db, reading.device_id)
    decisions = evaluate(
        Readings(
            soil_moisture=reading.soil_moisture,
            temperature=reading.temperature,
            light_intensity=reading.light_intensity,
        ),
        thresholds_from_config(config),
        current,
    )
    for decision in decisions:
        db.add(
            AutomationLog(
                device_id=reading.device_id,
                rule=decision.rule,
                actuator=decision.actuator,
                recommended_action=decision.action,
                actual_action="none",
                reason=decision.reason,
                soil_moisture=reading.soil_moisture,
                temperature=reading.temperature,
                light_intensity=reading.light_intensity,
                created_at=datetime.now(timezone.utc),
            )
        )
    if decisions:
        db.flush()
    return decisions
