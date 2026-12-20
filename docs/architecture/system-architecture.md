# System Architecture

## 1. Overview

The platform is a layered IoT system for agricultural monitoring and
predictive irrigation. The ESP32 node is the real-time controller; the cloud
side provides storage, analytics, dashboards and configuration.

```
Virtual sensors (Wokwi)  ->  ESP32 firmware
                                   |
                               MQTT (Mosquitto)
                                   |
                        FastAPI backend (subscriber)
                          |                    |
                    PostgreSQL          automation engine
                          |
              +-----------+-----------+
              |                       |
        Node-RED Dashboard      Grafana
        (live control)          (analytics)
              |
        MQTT control messages
              |
        ESP32 actuators (pump/fan/grow light)
```

## 2. Components

| Layer | Component | Technology | Port |
| --- | --- | --- | --- |
| Sensing | Virtual agricultural sensors | Wokwi parts (potentiometer = soil, DHT22, photoresistor) | - |
| Edge | ESP32 DevKit V1 firmware | Arduino C++ / PlatformIO | - |
| Messaging | MQTT broker | Eclipse Mosquitto 2 | 1883 |
| Backend | REST API + MQTT ingestion | FastAPI / SQLAlchemy 2 | 8000 |
| Storage | Relational database | PostgreSQL 16 | 5432 |
| Control UI | Live dashboard | Node-RED + FlowFuse Dashboard 2.0 | 1880 |
| Analytics UI | Historical dashboards | Grafana 11 | 3000 |
| Analytics | Baseline prediction | Python / NumPy | - |
| Orchestration | Containers | Docker Compose | - |

## 3. Control Hierarchy

This is the most important design decision. The ESP32 is the final authority
for actuator safety:

1. **Emergency stop** (physical button or MQTT command) - all actuators off.
2. **Pump safety interlocks** (always active): invalid soil reading, low tank
   level, maximum runtime, cooldown.
3. **Manual mode** - dashboard commands, expires 10 minutes after MQTT loss.
4. **Edge automatic mode** - hysteresis rules executed on the ESP32 every
   second, independent of cloud availability.
5. **Backend automation engine** - mirrors the same rules to record
   recommendations, raise alerts and synchronize thresholds. It does not fight
   the edge controller for actuator ownership.

Rationale: a farm link can drop at any time. Irrigation decisions must keep
working locally, and the pump must never run unattended without a runtime cap.

## 4. Backend Structure

```
backend/app/
  main.py             FastAPI app factory, lifespan, MQTT wiring
  config.py           pydantic-settings configuration
  database/           engine, session, bootstrap
  models/             SQLAlchemy 2 ORM models
  schemas/            Pydantic request/response contracts
  routes/             REST endpoints
  services/           ingestion, commands, alerts, analytics, watchdog
  mqtt/               paho-mqtt client wrapper with worker queue
  automation/         pure rule engine
  analytics/          pure baseline predictor
```

The MQTT callback only enqueues messages. A single worker thread persists them
in order through SQLAlchemy sessions, so network callbacks never block on the
database.

## 5. Firmware Structure

```
firmware/src/
  main.cpp            orchestration, serial scenario console, actuators
  sensors.cpp/.h      ADC median filtering, DHT22, validation
  sensor_conversion   pure calibration math (host-testable)
  automation.cpp/.h   pure hysteresis + pump safety (host-testable)
  mqtt_manager.cpp/.h reconnect, LWT, command queue, dedupe, acks
```

Pure logic modules have no Arduino dependency and are covered by native unit
tests (`firmware/test/test_native`).

## 6. Data Model (PostgreSQL)

| Table | Purpose |
| --- | --- |
| sensor_readings | Every telemetry sample (nullable sensor columns) |
| actuator_events | Commands sent and device acknowledgements |
| irrigation_history | Pump sessions with duration and estimated water |
| automation_logs | Rule recommendations for auditing |
| device_status | Online state, last seen, firmware, RSSI |
| alerts | Unresolved/resolved alert records |
| automation_config | Thresholds, mode, emergency stop, flow assumptions |

Schema is managed exclusively by Alembic (`backend/alembic`).

## 7. Deployment Topology

Docker Compose services: `mosquitto`, `postgres`, `backend`, and the optional
`dashboards` profile with `nodered` and `grafana`. The firmware/Wokwi runs
outside containers and connects to the broker over the network.

## 8. Security Notes

- MQTT credentials come from environment variables; the broker supports
  password authentication and is anonymous only in development.
- Grafana reads through a dedicated read-only PostgreSQL role.
- `.env` and `firmware/include/secrets.h` are git-ignored.
- The demo API has no user authentication: put it behind a reverse proxy with
  auth before exposing it to a network.
- MQTT is plain TCP in this setup. Production should add TLS.

## 9. Scalability

- MQTT wildcards (`farm/+/telemetry`) already accept multiple devices.
- The database is indexed on device and time columns.
- Multi-zone support is designed in `extensions/multi-zone-irrigation`.
- The MQTT dispatch queue and stateless API allow horizontal scaling, although
  one backend instance is expected for a single farm.
