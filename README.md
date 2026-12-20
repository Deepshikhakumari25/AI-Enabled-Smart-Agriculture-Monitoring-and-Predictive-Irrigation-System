# AI-Enabled IoT Smart Agriculture Monitoring & Predictive Irrigation System

An end-to-end IoT platform for agricultural monitoring, automated irrigation
and predictive analytics - built and demonstrated with **virtual hardware
(Wokwi ESP32)** instead of physical sensors.

> **Virtual hardware notice:** this project runs on simulated hardware. No
> physical ESP32, sensors, relays, pumps or solar panels are required or
> claimed. All physical-deployment documents are conceptual.

Intended repository:
[Deepshikhakumari25/AI-Enabled-Smart-Agriculture-Monitoring-and-Predictive-Irrigation-System](https://github.com/Deepshikhakumari25/AI-Enabled-Smart-Agriculture-Monitoring-and-Predictive-Irrigation-System)
(not published yet - Part 2).

---

## Problem statement

Small farms often irrigate on fixed schedules. Soil moisture, temperature and
light change quickly, so fixed schedules waste water and can stress crops.
Commercial IoT platforms are expensive and cloud-dependent, and a lost
connection can leave a pump running unattended.

This project builds a free, open-source, edge-first monitoring and irrigation
system that keeps working when the cloud does not.

## Objectives

- Monitor soil moisture, temperature, humidity and light in real time.
- Transfer data over MQTT and persist it in PostgreSQL.
- Automate irrigation with hysteresis and hard safety limits.
- Provide live control (Node-RED) and historical analytics (Grafana).
- Estimate irrigation need from soil-moisture trends.
- Detect sensor faults and fail safely.
- Demonstrate everything on virtual hardware, reproducibly.

## Features

- **Edge automation** with hysteresis, maximum pump runtime, cooldown,
  emergency stop and manual override.
- **Safe-by-default irrigation**: invalid soil readings, low tank level or
  MQTT loss can never leave the pump running indefinitely.
- **MQTT messaging** with QoS 1, last will, acknowledgements, duplicate
  command protection and reconnection with backoff.
- **FastAPI backend** with Pydantic validation, structured logging, Alembic
  migrations and 11 REST operations.
- **PostgreSQL** schema for readings, actuator events, irrigation sessions,
  automation logs, device status and alerts.
- **Node-RED Dashboard 2.0** flow for gauges, controls, thresholds and alerts.
- **Grafana** provisioning with 8 SQL dashboards.
- **Predictive irrigation baseline** (robust soil-moisture decline rate).
- **Wokwi** ESP32 project with scenario injection over the serial console.
- **Automated tests** for backend, MQTT integration, performance and firmware
  logic.

## Technology stack

| Layer | Technology |
| --- | --- |
| Firmware | C++ / Arduino framework, PlatformIO |
| Virtual hardware | Wokwi ESP32 DevKit V1 |
| Messaging | Eclipse Mosquitto (MQTT 3.1.1) |
| Backend | Python, FastAPI, SQLAlchemy 2, Pydantic 2, paho-mqtt |
| Database | PostgreSQL 16, Alembic migrations |
| Live dashboard | Node-RED 4 + FlowFuse Dashboard 2.0 |
| Analytics dashboard | Grafana 11 (PostgreSQL datasource) |
| Analytics | NumPy, Pandas, scikit-learn (optional demo) |
| Infrastructure | Docker Compose |

## Architecture

```
Virtual sensors (Wokwi)
        |
      ESP32  ── local failsafe automation ── actuators (pump/fan/light)
        |
      MQTT (Mosquitto)
        |
    FastAPI backend
     |          |
PostgreSQL   automation mirror + alerts
     |          |
 Node-RED    Grafana
 (control)   (analytics)
```

Detailed diagrams and the control hierarchy are in
[`docs/architecture/system-architecture.md`](docs/architecture/system-architecture.md)
and [`docs/architecture/data-flow.md`](docs/architecture/data-flow.md).

### Control hierarchy (safety first)

1. Emergency stop (physical button or MQTT command)
2. Pump safety interlocks (invalid soil, tank low, max runtime, cooldown)
3. Manual mode (expires 10 min after MQTT loss)
4. Edge automatic rules (always available)
5. Backend automation mirror (logs recommendations, syncs thresholds)

## Virtual hardware (Wokwi)

| Function | Wokwi part | ESP32 pin |
| --- | --- | --- |
| Soil moisture | potentiometer | GPIO34 (input-only) |
| Temperature/humidity | DHT22 | GPIO4 |
| Light | photoresistor module | GPIO35 (input-only) |
| Pump relay indicator | LED + 1k | GPIO25 |
| Fan relay indicator | LED + 1k | GPIO26 |
| Grow light relay indicator | LED + 1k | GPIO27 |
| Emergency stop | push button | GPIO32 |

Files: `firmware/diagram.json`, `firmware/wokwi.toml`,
`firmware/platformio.ini`.

Scenario demo commands on the serial monitor:

```
sim scenario dry
sim scenario wet
sim scenario hot
sim scenario dark
sim scenario sensor-fault
sim clear
```

Wokwi's public simulator cannot reach `localhost` of your PC. Use the Wokwi
IoT Gateway, a public broker, or the clearly-labelled simulator bridge. See
[`docs/deployment/wokwi-simulation.md`](docs/deployment/wokwi-simulation.md).

## Repository structure

```
firmware/          ESP32 firmware, Wokwi circuit, native logic tests
backend/           FastAPI app, SQLAlchemy models, Alembic, pytest suite
frontend/
  nodered/         Dashboard 2.0 flow (importable JSON)
  grafana/         8 provisioned dashboards
analytics/         offline ML demo, data/notebooks placeholders
infrastructure/    Mosquitto, PostgreSQL init, Grafana provisioning, Node-RED image
extensions/        designed future interfaces (pH, EC, tank, LoRa, ESP-NOW, TinyML, multi-zone)
tests/             MQTT integration + performance tests
scripts/           simulator bridge, demo data, dev broker, dashboard generator
docs/              architecture, deployment, MQTT, automation, analytics, testing
screenshots/       honest status of captures
assets/diagrams/   Mermaid sources
docker-compose.yml
.env.example
```

## Quick start (Windows PowerShell)

### Prerequisites

- Python 3.11+ (`py --version`)
- Node.js 20+ (optional: dev broker, Node-RED)
- Docker Desktop (optional: Mosquitto, PostgreSQL, Node-RED, Grafana)
- PlatformIO and Wokwi extension for the virtual ESP32

### 1. Configure

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

### 2. Full stack with Docker

```powershell
docker compose --profile dashboards up -d --build
```

- API docs: http://localhost:8000/docs
- Node-RED: http://localhost:1880 (import `frontend/nodered/flows.json`)
- Grafana: http://localhost:3000 (dashboards auto-provisioned)

See [`docs/deployment/docker-deployment.md`](docs/deployment/docker-deployment.md).

### 3. Local development without Docker

Start the lightweight dev MQTT broker:

```powershell
npm install --prefix scripts/dev-broker
node scripts\dev-broker\broker.js
```

Then start the backend (SQLite for a quick demo; PostgreSQL is the production
database):

```powershell
$env:DATABASE_URL="sqlite+pysqlite:///./demo.db"
$env:AUTO_CREATE_TABLES="true"
$env:MQTT_HOST="127.0.0.1"
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Feed it with the simulator bridge (clearly labelled synthetic data):

```powershell
.\.venv\Scripts\python.exe scripts\simulator_bridge.py --host 127.0.0.1
```

Or seed historical demo data:

```powershell
$env:DATABASE_URL="sqlite+pysqlite:///./demo.db"
$env:AUTO_CREATE_TABLES="true"
.\.venv\Scripts\python.exe scripts\seed_demo_data.py
```

### 4. Firmware

```powershell
Copy-Item firmware\include\secrets.h.example firmware\include\secrets.h
# edit WiFi and MQTT settings
Set-Location firmware
..\.venv\Scripts\pio.exe run -e esp32dev
```

Then open `firmware/diagram.json` in VS Code with the Wokwi extension.

## MQTT topics

| Topic | Direction | Purpose |
| --- | --- | --- |
| `farm/node1/telemetry` | device -> backend | sensor JSON |
| `farm/node1/status` | device -> backend | online state + last will |
| `farm/node1/control` | dashboard/backend -> device | commands |
| `farm/node1/actuators` | device -> backend | command acknowledgements |
| `farm/node1/alerts` | device -> backend | fault and safety alerts |

Full payload reference:
[`docs/mqtt/mqtt-topic-reference.md`](docs/mqtt/mqtt-topic-reference.md).

## API documentation

Interactive OpenAPI docs at `/docs`. Endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | DB and MQTT health |
| GET | `/api/v1/sensors/latest` | Latest reading per device |
| GET | `/api/v1/sensors/history` | Filtered history (device, time, paging) |
| GET | `/api/v1/devices` | Devices and online state |
| GET | `/api/v1/actuators` | Latest actuator states |
| POST | `/api/v1/actuators/control` | Send a validated MQTT command |
| GET | `/api/v1/alerts` | Alerts (resolved filter) |
| GET | `/api/v1/analytics/summary` | Aggregated statistics |
| GET | `/api/v1/analytics/irrigation-prediction` | Baseline irrigation estimate |
| GET | `/api/v1/automation/config` | Read thresholds and mode |
| PUT | `/api/v1/automation/config` | Update + sync the device |

Example:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/analytics/summary?hours=24"
```

## Dashboards

- **Node-RED** (`frontend/nodered/flows.json`): live gauges, auto/manual mode,
  pump/fan/grow-light switches, emergency stop, threshold sliders, alerts,
  history chart.
- **Grafana** (`frontend/grafana/dashboards/`): Agriculture Overview, Soil
  Moisture Trend, Temperature and Humidity, Pump State Timeline, Irrigation
  History, Estimated Water Usage, Device Health, Alerts and Events.

Water usage panels are labelled **estimated**: there is no flow meter; the
value is configured flow rate x pump runtime.

## Testing

Executed on the development machine (fresh Part 1.5 verification run):

| Suite | Result |
| --- | --- |
| Backend unit/API (`backend/tests`) | **47 passed** |
| MQTT integration (`tests/integration`) | **5 passed** (includes broker-restart reconnect) |
| Performance (`tests/performance`) | **3 passed** |
| ESP32 firmware build | **SUCCESS** (RAM 14.5 %, Flash 61.7 %) |

Measured performance (latest recorded run): `/health` p95 24.7 ms,
`/sensors/history` p95 31.6 ms, MQTT -> DB 71.8 msg/s end-to-end.

MQTT integration tests use the Aedes development broker. Eclipse Mosquitto is
the deployment broker; its executable is blocked by this machine's
Application Control policy, so Mosquitto runtime behaviour is **not** claimed.

Not executed here, with reasons documented in the
[final test report](docs/testing/final-test-report.md): Wokwi cloud simulation
(no account/token), Docker stack (daemon unavailable), Grafana/Node-RED
runtime (no stack / environment terminated node processes), firmware native
unit tests (no host C++ compiler), PostgreSQL runtime (not installed).

## Verification status

| Capability | Classification |
| --- | --- |
| ESP32 firmware build | Implemented and tested (compiles) |
| Edge automation (hysteresis, pump safety, e-stop, cooldown, tank interlock) | Implemented; ESP32 build passes; native unit tests written but not executed (no host compiler) |
| MQTT telemetry, commands, acks, dedupe, reconnect | Implemented and tested with the Aedes dev broker |
| FastAPI REST API and persistence | Implemented and tested (SQLite for tests) |
| PostgreSQL schema / Alembic migration | Implemented; DDL validated offline; runtime not verified |
| Wokwi virtual hardware | Project complete; **simulation not executed** (no Wokwi CLI/account token) |
| Node-RED dashboard | Implemented; static validation only; runtime not verified |
| Grafana dashboards | Implemented; JSON/SQL statically validated; runtime not verified |
| Baseline irrigation prediction | Implemented and tested (transparent baseline, not agronomic validation) |
| Random Forest demo | Implemented; not executed; synthetic data only |
| pH, EC, tank, LoRa, ESP-NOW, TinyML, multi-zone | Future scope (interface documents) |

## Limitations

- Virtual hardware only: no physical measurements, no real soil, no crop data.
- Wokwi simulation was not executed in the build environment; firmware
  compiles and the Wokwi project is complete.
- The predictive endpoint is a transparent baseline, not a validated
  agronomic model. The Random Forest demo uses synthetic data only.
- Water usage is estimated from an assumed flow rate.
- No TLS or user authentication: deploy behind a reverse proxy before
  exposing the API.
- Single-zone deployment; multi-zone is designed, not implemented.
- SQLite was used for local tests; PostgreSQL-specific runtime behavior was
  validated only through offline migration DDL generation.
- Threshold changes are not persisted in ESP32 NVS across reboots.

## Future scope

pH/EC sensing, ultrasonic tank level, LoRa, ESP-NOW, TinyML, crop-health
classification, multi-zone irrigation, solar power and OTA updates. See
[`docs/future-expansion/roadmap.md`](docs/future-expansion/roadmap.md) and
[`extensions/`](extensions/).

## Screenshots

See [`screenshots/README.md`](screenshots/README.md). No screenshots were
fabricated: text test logs are stored in `screenshots/Testing/`; Wokwi,
Node-RED and Grafana images are pending because those UIs did not run here.

## Documentation

- [System architecture](docs/architecture/system-architecture.md)
- [Data flow](docs/architecture/data-flow.md)
- [MQTT topics](docs/mqtt/mqtt-topic-reference.md)
- [Automation rules](docs/automation/automation-rules.md)
- [Wokwi simulation](docs/deployment/wokwi-simulation.md)
- [Docker deployment](docs/deployment/docker-deployment.md)
- [Enclosure design](docs/deployment/enclosure-design.md)
- [Sensor placement](docs/deployment/sensor-placement.md)
- [Power management](docs/deployment/power-management.md)
- [Field deployment guide](docs/deployment/field-deployment-guide.md)
- [Validation plan](docs/testing/validation-plan.md)
- [Final test report](docs/testing/final-test-report.md)
- [Analytics](docs/analytics/analytics.md)
- [Roadmap](docs/future-expansion/roadmap.md)

## License

MIT - see [LICENSE](LICENSE).
