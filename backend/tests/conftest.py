import os
import tempfile
import uuid

# Configure a throw-away SQLite database BEFORE importing the application.
_TEST_DIR = tempfile.mkdtemp(prefix="agri-tests-")
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{_TEST_DIR}/test.db".replace("\\", "/")
os.environ["MQTT_ENABLED"] = "false"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["SEED_DEFAULT_CONFIG"] = "true"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database.session import SessionLocal, get_db  # noqa: E402
from app.dependencies import get_mqtt_service  # noqa: E402
from app.main import app  # noqa: E402
from app.services.ingestion import handle_mqtt_message  # noqa: E402


class FakeMqttService:
    """Test double that records commands instead of touching a broker."""

    def __init__(self) -> None:
        self.published: list[tuple[str, dict]] = []
        self.is_connected = True

    def publish_command(self, device_id: str, payload: dict) -> str:
        self.published.append((device_id, payload))
        return f"farm/{device_id}/control"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def fake_mqtt(client):
    fake = FakeMqttService()
    app.dependency_overrides[get_mqtt_service] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_mqtt_service, None)


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def device_id() -> str:
    return f"dev-{uuid.uuid4().hex[:10]}"


@pytest.fixture()
def publish(db):
    def _publish(topic_suffix: str, payload: dict, device: str | None = None) -> bool:
        topic = f"farm/{device or payload.get('device_id', 'node1')}/{topic_suffix}"
        handled = handle_mqtt_message(topic, payload, db)
        db.commit()
        return handled

    return _publish


@pytest.fixture()
def telemetry_payload():
    def _payload(device: str, **overrides) -> dict:
        payload = {
            "device_id": device,
            "temperature": 25.0,
            "humidity": 60.0,
            "soil_moisture": 45.0,
            "light_intensity": 600.0,
            "timestamp": "2026-12-20T10:00:00Z",
            "firmware_version": "1.0.0",
        }
        payload.update(overrides)
        return payload

    return _payload
