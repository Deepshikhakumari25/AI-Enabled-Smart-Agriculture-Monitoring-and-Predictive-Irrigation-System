from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies import get_mqtt_service
from app.models import ActuatorEvent
from app.mqtt.service import MqttService, MqttUnavailable
from app.schemas.control import ActuatorControlRequest, CommandResponse
from app.schemas.responses import ActuatorStateOut
from app.services import commands
from app.services.automation_service import ACTUATORS
from app.utils.time import ensure_utc

router = APIRouter(prefix="/actuators", tags=["actuators"])


@router.get("", response_model=list[ActuatorStateOut], summary="Latest actuator states")
def list_actuators(
    device_id: str | None = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
) -> list[ActuatorStateOut]:
    stmt = select(ActuatorEvent).order_by(
        ActuatorEvent.occurred_at.desc(), ActuatorEvent.id.desc()
    )
    if device_id:
        stmt = stmt.where(ActuatorEvent.device_id == device_id)
    events = db.scalars(stmt.limit(500)).all()

    seen: set[tuple[str, str]] = set()
    results: list[ActuatorStateOut] = []
    for event in events:
        if event.actuator not in ACTUATORS or event.action not in ("on", "off"):
            continue
        key = (event.device_id, event.actuator)
        if key in seen:
            continue
        seen.add(key)
        results.append(
            ActuatorStateOut(
                device_id=event.device_id,
                actuator=event.actuator,
                state=event.action,
                status=event.status,
                source=event.source,
                command_id=event.command_id,
                occurred_at=ensure_utc(event.occurred_at),
            )
        )
    return results


@router.post(
    "/control",
    response_model=CommandResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Send a validated actuator command over MQTT",
)
def control_actuator(
    request: ActuatorControlRequest,
    db: Session = Depends(get_db),
    mqtt: MqttService = Depends(get_mqtt_service),
) -> CommandResponse:
    try:
        response = commands.control_actuator(db, mqtt, request)
    except MqttUnavailable as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail="MQTT broker unavailable") from exc
    db.commit()
    return response
