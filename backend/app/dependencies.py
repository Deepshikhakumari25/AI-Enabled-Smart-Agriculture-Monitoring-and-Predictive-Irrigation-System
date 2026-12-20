from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.mqtt.service import MqttService


def get_mqtt_service(request: Request) -> MqttService:
    service = getattr(request.app.state, "mqtt_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="MQTT service is not initialized")
    return service


__all__ = ["get_db", "get_mqtt_service", "Session"]
