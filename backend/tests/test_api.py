def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["database"] == "ok"
    assert body["mqtt"] in {"disabled", "disconnected", "connected"}
    assert body["version"]


def test_openapi_docs_available(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for required in (
        "/api/v1/sensors/latest",
        "/api/v1/sensors/history",
        "/api/v1/devices",
        "/api/v1/actuators",
        "/api/v1/actuators/control",
        "/api/v1/alerts",
        "/api/v1/analytics/summary",
        "/api/v1/analytics/irrigation-prediction",
        "/api/v1/automation/config",
    ):
        assert required in paths, required


def test_get_automation_config(client):
    response = client.get("/api/v1/automation/config")
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] in {"auto", "manual"}
    assert body["soil_on_threshold"] < body["soil_off_threshold"]


def test_update_automation_config_publishes_to_device(client, fake_mqtt):
    response = client.put(
        "/api/v1/automation/config?device_id=node1",
        json={"soil_on_threshold": 25.0, "soil_off_threshold": 60.0},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["device_sync"] == "sent"
    assert body["config"]["soil_on_threshold"] == 25.0
    assert fake_mqtt.published, "expected a config command on the control topic"
    payload = fake_mqtt.published[-1][1]
    assert payload["type"] == "config"
    assert payload["thresholds"]["soil_on"] == 25.0

    # restore defaults so other tests are independent
    client.put(
        "/api/v1/automation/config",
        json={"soil_on_threshold": 30.0, "soil_off_threshold": 65.0},
    )


def test_update_automation_config_rejects_inverted_thresholds(client):
    response = client.put(
        "/api/v1/automation/config",
        json={"soil_on_threshold": 70.0, "soil_off_threshold": 60.0},
    )
    assert response.status_code == 422


def test_actuator_control_publishes_commands(client, fake_mqtt, device_id):
    response = client.post(
        "/api/v1/actuators/control",
        json={"device_id": device_id, "actuator": "pump", "action": "on", "reason": "test"},
    )
    assert response.status_code == 202
    body = response.json()
    assert body["published"] is True
    assert body["topic"] == f"farm/{device_id}/control"
    types = [payload["type"] for _, payload in fake_mqtt.published]
    assert types == ["mode", "actuator"]
    assert fake_mqtt.published[1][1]["actuator"] == "pump"
    assert fake_mqtt.published[1][1]["action"] == "on"

    states = client.get(f"/api/v1/actuators?device_id={device_id}").json()
    assert any(state["actuator"] == "pump" and state["state"] == "on" for state in states)


def test_actuator_control_validates_payload(client, fake_mqtt, device_id):
    response = client.post(
        "/api/v1/actuators/control",
        json={"device_id": device_id, "actuator": "sprinkler", "action": "on"},
    )
    assert response.status_code == 422
    assert fake_mqtt.published == []


def test_telemetry_visible_through_api(client, publish, telemetry_payload, device_id):
    assert publish("telemetry", telemetry_payload(device_id))

    latest = client.get(f"/api/v1/sensors/latest?device_id={device_id}").json()
    assert latest[0]["reading"]["soil_moisture"] == 45.0

    history = client.get(f"/api/v1/sensors/history?device_id={device_id}").json()
    assert len(history) == 1
    assert history[0]["faults"] == []

    devices = client.get("/api/v1/devices").json()
    assert any(d["device_id"] == device_id and d["online"] for d in devices)

    summary = client.get(f"/api/v1/analytics/summary?device_id={device_id}").json()
    assert summary["reading_count"] >= 1
    assert summary["averages"]["soil_moisture"] is not None


def test_sensor_fault_creates_alert(client, publish, telemetry_payload, device_id):
    publish(
        "telemetry",
        telemetry_payload(device_id, soil_moisture=None, faults=["soil_moisture"]),
    )
    alerts = client.get(f"/api/v1/alerts?device_id={device_id}&resolved=false").json()
    codes = {alert["code"] for alert in alerts}
    assert "SOIL_SENSOR_FAULT" in codes


def test_irrigation_prediction_api(client, db, device_id):
    from datetime import datetime, timedelta, timezone

    from app.models import SensorReading

    now = datetime.now(timezone.utc)
    for index in range(10):
        db.add(
            SensorReading(
                device_id=device_id,
                soil_moisture=60.0 - index,
                received_at=now - timedelta(minutes=10 * (9 - index)),
                faults=[],
            )
        )
    db.commit()

    response = client.get(f"/api/v1/analytics/irrigation-prediction?device_id={device_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["available"] is True
    assert body["data_points"] == 10
    # 1 percentage point per 10 minutes -> 6 %/hour
    assert abs(body["decline_rate_pct_per_hour"] - 6.0) < 0.2
    assert body["hours_until_irrigation"] > 0
    assert body["assumptions"]
