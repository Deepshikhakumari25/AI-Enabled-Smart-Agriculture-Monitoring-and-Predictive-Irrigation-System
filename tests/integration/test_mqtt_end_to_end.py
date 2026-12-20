"""End-to-end MQTT integration test.

Starts the lightweight Aedes development broker on a free port (Mosquitto is
the deployment broker), runs the FastAPI app against a temporary SQLite
database with MQTT enabled, and verifies:

  telemetry  -> MQTT -> backend -> database -> REST API
  REST command -> backend -> MQTT control topic
  MQTT actuator ack -> backend -> actuator API

Marked `integration`; no external services are required besides Node.js and
the dev broker dependencies (npm install in scripts/dev-broker).
"""

import json
import os
import socket
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

# Configure the app BEFORE importing it.
_TMP = tempfile.mkdtemp(prefix="agri-integration-")
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{_TMP}/integration.db".replace("\\", "/")
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["SEED_DEFAULT_CONFIG"] = "true"
os.environ["MQTT_HOST"] = "127.0.0.1"
os.environ["MQTT_ENABLED"] = "true"
os.environ["LOG_LEVEL"] = "WARNING"

import paho.mqtt.client as mqtt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BROKER_DIR = ROOT / "scripts" / "dev-broker"
MQTT_PORT = 0  # chosen by the fixture


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.2)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _start_broker(port: int) -> subprocess.Popen:
    process = subprocess.Popen(
        ["node", "broker.js"],
        cwd=str(BROKER_DIR),
        env={**os.environ, "MQTT_PORT": str(port)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )
    deadline = time.time() + 10
    while time.time() < deadline and not _port_open(port):
        time.sleep(0.1)
    return process


@pytest.fixture(scope="module")
def broker():
    global MQTT_PORT
    MQTT_PORT = _free_port()
    os.environ["MQTT_PORT"] = str(MQTT_PORT)
    process = _start_broker(MQTT_PORT)
    if not _port_open(MQTT_PORT):
        process.terminate()
        pytest.skip("development MQTT broker could not start (is Node.js installed?)")
    handle = {"port": MQTT_PORT, "process": process}
    yield handle
    if handle["process"] is not None:
        handle["process"].terminate()
        try:
            handle["process"].wait(timeout=5)
        except subprocess.TimeoutExpired:
            handle["process"].kill()


@pytest.fixture(scope="module")
def client(broker):
    from app.main import app

    with TestClient(app) as test_client:
        deadline = time.time() + 10
        while time.time() < deadline:
            health = test_client.get("/health").json()
            if health["mqtt"] == "connected":
                break
            time.sleep(0.1)
        yield test_client


def _mqtt_client() -> mqtt.Client:
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2, client_id=f"it-{uuid.uuid4().hex[:8]}"
    )
    client.connect("127.0.0.1", MQTT_PORT, 10)
    client.loop_start()
    return client


@pytest.mark.integration
def test_telemetry_reaches_database_and_api(client):
    device = f"it-{uuid.uuid4().hex[:8]}"
    publisher = _mqtt_client()
    payload = {
        "device_id": device,
        "temperature": 24.5,
        "humidity": 61.0,
        "soil_moisture": 44.0,
        "light_intensity": 520,
        "timestamp": "2026-12-20T10:00:00Z",
        "firmware_version": "test",
    }
    info = publisher.publish(
        f"farm/{device}/telemetry", json.dumps(payload), qos=1
    )
    info.wait_for_publish(timeout=5)
    publisher.loop_stop()
    publisher.disconnect()

    deadline = time.time() + 10
    latest = None
    while time.time() < deadline:
        response = client.get(f"/api/v1/sensors/latest?device_id={device}")
        if response.status_code == 200 and response.json():
            entry = response.json()[0]
            if entry["reading"] is not None:
                latest = entry["reading"]
                break
        time.sleep(0.2)
    assert latest is not None, "telemetry did not reach the database within 10 s"
    assert latest["soil_moisture"] == 44.0
    assert latest["temperature"] == 24.5


@pytest.mark.integration
def test_api_command_is_published_on_control_topic(client):
    device = "node1"
    received: list[dict] = []
    subscriber = _mqtt_client()
    subscriber.subscribe(f"farm/{device}/control", qos=1)

    def on_message(_client, _userdata, message):
        received.append(json.loads(message.payload.decode()))

    subscriber.on_message = on_message

    response = client.post(
        "/api/v1/actuators/control",
        json={"device_id": device, "actuator": "fan", "action": "on"},
    )
    assert response.status_code == 202

    deadline = time.time() + 10
    while time.time() < deadline and not any(m.get("type") == "actuator" for m in received):
        time.sleep(0.1)
    subscriber.loop_stop()
    subscriber.disconnect()

    actuator_messages = [m for m in received if m.get("type") == "actuator"]
    assert actuator_messages, f"no actuator command received: {received}"
    assert actuator_messages[0]["actuator"] == "fan"
    assert actuator_messages[0]["action"] == "on"


@pytest.mark.integration
def test_actuator_ack_updates_state_api(client):
    device = f"it-{uuid.uuid4().hex[:8]}"
    command_id = f"cmd-{uuid.uuid4().hex[:8]}"
    publisher = _mqtt_client()
    ack = {
        "device_id": device,
        "command_id": command_id,
        "actuator": "pump",
        "state": "on",
        "status": "ack",
        "timestamp": "2026-12-20T10:05:00Z",
    }
    info = publisher.publish(f"farm/{device}/actuators", json.dumps(ack), qos=1)
    info.wait_for_publish(timeout=5)
    publisher.loop_stop()
    publisher.disconnect()

    deadline = time.time() + 10
    states = []
    while time.time() < deadline:
        states = client.get(f"/api/v1/actuators?device_id={device}").json()
        if states:
            break
        time.sleep(0.2)
    assert states, "actuator ack was not processed"
    assert states[0]["command_id"] == command_id
    assert states[0]["state"] == "on"


@pytest.mark.integration
def test_invalid_mqtt_payload_is_ignored(client):
    device = f"it-{uuid.uuid4().hex[:8]}"
    publisher = _mqtt_client()
    info = publisher.publish(
        f"farm/{device}/telemetry",
        json.dumps({"device_id": device, "soil_moisture": 999}),
        qos=1,
    )
    info.wait_for_publish(timeout=5)
    publisher.loop_stop()
    publisher.disconnect()
    time.sleep(1)
    latest = client.get(f"/api/v1/sensors/latest?device_id={device}").json()
    assert latest == [{"device_id": device, "reading": None}]


def _wait_for_mqtt_state(client, expected: str, timeout: float) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if client.get("/health").json()["mqtt"] == expected:
                return True
        except Exception:  # noqa: BLE001 - server may be busy during reconnection
            pass
        time.sleep(0.25)
    return False


@pytest.mark.integration
def test_backend_reconnects_after_broker_restart(client, broker):
    """Kill the broker, observe the disconnect, restart it and observe recovery."""
    assert _wait_for_mqtt_state(client, "connected", 10)

    broker["process"].terminate()
    broker["process"].wait(timeout=10)
    assert _wait_for_mqtt_state(client, "disconnected", 10), (
        "backend did not report the broker loss"
    )

    broker["process"] = _start_broker(broker["port"])
    assert _wait_for_mqtt_state(client, "connected", 45), (
        "backend did not reconnect within 45 s"
    )
