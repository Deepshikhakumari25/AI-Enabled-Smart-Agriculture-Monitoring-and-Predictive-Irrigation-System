from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies import get_mqtt_service
from app.mqtt.service import MqttService, MqttUnavailable
from app.schemas.automation import (
    AutomationConfigOut,
    AutomationConfigUpdate,
    AutomationConfigUpdateResponse,
)
from app.services import commands
from app.services.automation_service import get_or_create_config

router = APIRouter(prefix="/automation", tags=["automation"])


@router.get("/config", response_model=AutomationConfigOut, summary="Read automation configuration")
def read_config(db: Session = Depends(get_db)) -> AutomationConfigOut:
    config = get_or_create_config(db)
    db.commit()
    db.refresh(config)
    return AutomationConfigOut.model_validate(config)


@router.put(
    "/config",
    response_model=AutomationConfigUpdateResponse,
    summary="Update configuration and synchronize the device",
)
def update_config(
    update: AutomationConfigUpdate,
    device_id: str = Query(default="node1", max_length=64),
    db: Session = Depends(get_db),
    mqtt: MqttService = Depends(get_mqtt_service),
) -> AutomationConfigUpdateResponse:
    config = get_or_create_config(db)
    changes = update.model_dump(exclude_unset=True, exclude_none=True)

    old_mode = config.mode
    old_emergency = config.emergency_stop
    old_thresholds = (
        config.soil_on_threshold,
        config.soil_off_threshold,
        config.temperature_on_threshold,
        config.temperature_off_threshold,
        config.light_on_threshold,
        config.light_off_threshold,
        config.pump_max_runtime_seconds,
        config.pump_cooldown_seconds,
    )

    for key, value in changes.items():
        setattr(config, key, value)

    if config.soil_on_threshold >= config.soil_off_threshold:
        raise HTTPException(422, "soil_on_threshold must be lower than soil_off_threshold")
    if config.temperature_off_threshold >= config.temperature_on_threshold:
        raise HTTPException(
            422, "temperature_off_threshold must be lower than temperature_on_threshold"
        )
    if config.light_on_threshold >= config.light_off_threshold:
        raise HTTPException(422, "light_on_threshold must be lower than light_off_threshold")

    config.updated_at = datetime.now(timezone.utc)
    db.flush()

    payloads: list[dict] = []
    if config.mode != old_mode:
        payloads.append(commands.build_mode_command(config.mode))
    if config.emergency_stop != old_emergency:
        payloads.append(
            commands.build_emergency_command("stop" if config.emergency_stop else "clear")
        )
    new_thresholds = (
        config.soil_on_threshold,
        config.soil_off_threshold,
        config.temperature_on_threshold,
        config.temperature_off_threshold,
        config.light_on_threshold,
        config.light_off_threshold,
        config.pump_max_runtime_seconds,
        config.pump_cooldown_seconds,
    )
    if new_thresholds != old_thresholds:
        payloads.append(commands.build_config_command(config))

    device_sync = "not_required"
    command_ids: list[str] = []
    if payloads:
        try:
            for payload in payloads:
                mqtt.publish_command(device_id, payload)
                command_ids.append(payload["command_id"])
            device_sync = "sent"
        except MqttUnavailable:
            device_sync = "unavailable"

    db.commit()
    db.refresh(config)
    return AutomationConfigUpdateResponse(
        config=AutomationConfigOut.model_validate(config),
        device_sync=device_sync,
        command_ids=command_ids,
    )
