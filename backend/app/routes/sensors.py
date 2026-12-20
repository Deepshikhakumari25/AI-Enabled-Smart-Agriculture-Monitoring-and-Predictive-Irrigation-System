from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import DeviceStatus, SensorReading
from app.schemas.responses import SensorLatestOut, SensorReadingOut

router = APIRouter(prefix="/sensors", tags=["sensors"])


@router.get(
    "/latest",
    response_model=list[SensorLatestOut],
    summary="Latest reading per device",
)
def latest_readings(
    device_id: str | None = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
) -> list[SensorLatestOut]:
    if device_id:
        device_ids = [device_id]
    else:
        device_ids = list(
            db.scalars(select(DeviceStatus.device_id).order_by(DeviceStatus.device_id)).all()
        )
    results: list[SensorLatestOut] = []
    for current in device_ids:
        reading = db.scalar(
            select(SensorReading)
            .where(SensorReading.device_id == current)
            .order_by(SensorReading.received_at.desc(), SensorReading.id.desc())
            .limit(1)
        )
        results.append(
            SensorLatestOut(
                device_id=current,
                reading=SensorReadingOut.model_validate(reading) if reading else None,
            )
        )
    return results


@router.get(
    "/history",
    response_model=list[SensorReadingOut],
    summary="Historical readings with filters",
)
def reading_history(
    device_id: str | None = Query(default=None, max_length=64),
    start: datetime | None = Query(default=None, description="ISO-8601 lower bound"),
    end: datetime | None = Query(default=None, description="ISO-8601 upper bound"),
    limit: int = Query(default=200, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[SensorReading]:
    stmt = select(SensorReading).order_by(
        SensorReading.received_at.desc(), SensorReading.id.desc()
    )
    if device_id:
        stmt = stmt.where(SensorReading.device_id == device_id)
    if start:
        stmt = stmt.where(SensorReading.received_at >= start)
    if end:
        stmt = stmt.where(SensorReading.received_at <= end)
    stmt = stmt.limit(limit).offset(offset)
    return list(db.scalars(stmt).all())
