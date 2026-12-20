from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Alert


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def create_alert(
    db: Session, device_id: str, severity: str, code: str, message: str
) -> Alert | None:
    """Create an alert unless an unresolved alert with the same code exists."""
    existing = db.scalar(
        select(Alert).where(
            Alert.device_id == device_id, Alert.code == code, Alert.resolved.is_(False)
        )
    )
    if existing is not None:
        return None
    alert = Alert(
        device_id=device_id,
        severity=severity,
        code=code,
        message=message,
        resolved=False,
        created_at=utcnow(),
    )
    db.add(alert)
    db.flush()
    return alert


def resolve_alerts(db: Session, device_id: str, code: str) -> int:
    open_alerts = db.scalars(
        select(Alert).where(
            Alert.device_id == device_id, Alert.code == code, Alert.resolved.is_(False)
        )
    ).all()
    for alert in open_alerts:
        alert.resolved = True
        alert.resolved_at = utcnow()
    if open_alerts:
        db.flush()
    return len(open_alerts)
