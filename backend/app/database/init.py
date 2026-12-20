from datetime import datetime, timezone

from sqlalchemy import select

from app.database.session import Base, SessionLocal, engine
from app.models import AutomationConfig
from app.config import get_settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def init_database() -> None:
    """Create tables (development only) and seed the automation config.

    In production PostgreSQL schema is managed by Alembic
    (`alembic upgrade head`); auto-create is disabled by default.
    """
    settings = get_settings()
    if settings.auto_create_tables:
        # Importing app.models registers every mapper on Base.metadata.
        import app.models  # noqa: F401

        Base.metadata.create_all(bind=engine)

    if settings.seed_default_config:
        with SessionLocal() as db:
            existing = db.scalar(select(AutomationConfig).limit(1))
            if existing is None:
                db.add(AutomationConfig(updated_at=utcnow()))
                db.commit()
