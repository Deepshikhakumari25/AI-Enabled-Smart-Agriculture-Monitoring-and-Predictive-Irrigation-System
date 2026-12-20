from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Alert
from app.schemas.responses import AlertOut

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut], summary="Alert list, newest first")
def list_alerts(
    device_id: str | None = Query(default=None, max_length=64),
    resolved: bool | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[Alert]:
    stmt = select(Alert).order_by(Alert.created_at.desc(), Alert.id.desc())
    if device_id:
        stmt = stmt.where(Alert.device_id == device_id)
    if resolved is not None:
        stmt = stmt.where(Alert.resolved.is_(resolved))
    stmt = stmt.limit(limit).offset(offset)
    return list(db.scalars(stmt).all())
