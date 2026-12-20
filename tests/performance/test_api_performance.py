"""Performance checks against a running backend.

Requires a live server (default http://127.0.0.1:8000) and, for the ingestion
test, a reachable MQTT broker. Skipped automatically when the server is down.
Measured values are printed; thresholds are deliberately generous so they do
not pretend to be benchmarks of production hardware.
"""

import json
import os
import statistics
import time
import uuid

import paho.mqtt.client as mqtt
import pytest
import urllib.request

BASE_URL = os.environ.get("AGRI_BASE_URL", "http://127.0.0.1:8000")
MQTT_HOST = os.environ.get("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))

pytestmark = pytest.mark.performance


def _get(path: str) -> tuple[int, float, object]:
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(f"{BASE_URL}{path}", timeout=5) as response:
            body = json.loads(response.read().decode())
            status = response.status
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"backend not reachable at {BASE_URL}: {exc}")
    return status, (time.perf_counter() - started) * 1000.0, body


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    index = max(0, int(round(0.95 * (len(ordered) - 1))))
    return ordered[index]


def test_health_api_latency():
    latencies = []
    for _ in range(50):
        status, duration, _ = _get("/health")
        assert status == 200
        latencies.append(duration)
    print(
        f"\n[perf] /health latency ms: mean={statistics.mean(latencies):.1f} "
        f"p95={_p95(latencies):.1f} max={max(latencies):.1f}"
    )
    assert _p95(latencies) < 500


def test_history_query_latency():
    latencies = []
    for _ in range(50):
        status, duration, _ = _get("/api/v1/sensors/history?limit=200")
        assert status == 200
        latencies.append(duration)
    print(
        f"\n[perf] /sensors/history latency ms: mean={statistics.mean(latencies):.1f} "
        f"p95={_p95(latencies):.1f} max={max(latencies):.1f}"
    )
    assert _p95(latencies) < 1000


def test_mqtt_to_database_ingestion_latency():
    device = f"perf-{uuid.uuid4().hex[:8]}"
    message_count = 20
    publisher = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2, client_id=f"perf-{uuid.uuid4().hex[:8]}"
    )
    try:
        publisher.connect(MQTT_HOST, MQTT_PORT, 10)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"MQTT broker not reachable: {exc}")
    publisher.loop_start()

    started = time.perf_counter()
    for index in range(message_count):
        payload = {
            "device_id": device,
            "temperature": 25.0,
            "humidity": 60.0,
            "soil_moisture": 40.0 + index * 0.1,
            "light_intensity": 500,
            "timestamp": "2026-12-20T10:00:00Z",
        }
        info = publisher.publish(
            f"farm/{device}/telemetry", json.dumps(payload), qos=1
        )
        info.wait_for_publish(timeout=5)

    deadline = time.time() + 20
    stored = 0
    while time.time() < deadline:
        status, _, body = _get(f"/api/v1/sensors/history?device_id={device}&limit=100")
        if status == 200:
            stored = len(body)
            if stored >= message_count:
                break
        time.sleep(0.2)
    elapsed = time.perf_counter() - started
    publisher.loop_stop()
    publisher.disconnect()

    print(
        f"\n[perf] MQTT->DB: {stored}/{message_count} messages persisted in "
        f"{elapsed:.2f}s ({stored / elapsed:.1f} msg/s end-to-end)"
    )
    assert stored == message_count
    # Generous bound for a laptop with SQLite; PostgreSQL will add I/O latency.
    assert elapsed < 15
