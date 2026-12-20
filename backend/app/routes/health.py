from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.schemas.responses import HealthOut

router = APIRouter()


@router.get("/health", response_model=HealthOut, tags=["system"], summary="Service health")
def health(request: Request, db: Session = Depends(get_db)) -> HealthOut:
    settings = get_settings()
    database = "ok"
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        database = "error"

    mqtt_service = getattr(request.app.state, "mqtt_service", None)
    if not settings.mqtt_enabled:
        mqtt = "disabled"
    elif mqtt_service is not None and mqtt_service.is_connected:
        mqtt = "connected"
    else:
        mqtt = "disconnected"

    overall = "ok" if database == "ok" and mqtt in ("connected", "disabled") else "degraded"
    return HealthOut(
        status=overall,
        version=settings.app_version,
        database=database,
        mqtt=mqtt,
        timestamp=datetime.now(timezone.utc),
    )
