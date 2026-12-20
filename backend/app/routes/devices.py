from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import DeviceStatus
from app.schemas.responses import DeviceOut

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=list[DeviceOut], summary="Registered devices and status")
def list_devices(db: Session = Depends(get_db)) -> list[DeviceStatus]:
    return list(db.scalars(select(DeviceStatus).order_by(DeviceStatus.device_id)).all())
