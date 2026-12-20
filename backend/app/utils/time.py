from datetime import datetime, timezone


def ensure_utc(value: datetime | None) -> datetime | None:
    """SQLite drops timezone info; normalize everything to aware UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def isoformat_z(value: datetime) -> str:
    normalized = ensure_utc(value) or value
    return normalized.isoformat().replace("+00:00", "Z")
