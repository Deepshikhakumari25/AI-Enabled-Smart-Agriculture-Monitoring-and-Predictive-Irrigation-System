# AI-Enabled IoT Smart Agriculture Monitoring & Predictive Irrigation System

An end-to-end IoT platform that monitors soil and climate conditions, automates
irrigation with safety interlocks, and estimates future irrigation needs from
sensor trends.

Designed around virtual ESP32 hardware using Wokwi project files. The firmware
compiles successfully, and backend/MQTT development-broker integration has been
tested. Wokwi simulation and PostgreSQL, Node-RED and Grafana runtime
verification remain pending.

> **Virtual hardware notice:** no physical ESP32, sensors, relays, pump or solar
> system is required or claimed. The Wokwi project is designed to run the real
> firmware against simulated peripherals. Physical deployment documents are
> conceptual.

**Author:** Deepshikha Pankaj - B.Tech, Artificial Intelligence & Data Science
**GitHub:** [Deepshikhakumari25](https://github.com/Deepshikhakumari25)

---

## 1. Project overview

Small farms often irrigate on a fixed schedule. Soil moisture, temperature and
light change continuously, so fixed schedules waste water and can stress crops.
Commercial monitoring platforms are often expensive and cloud-dependent, and a
lost connection can leave a pump running.

This project is a modular, open-source alternative:

- An **ESP32 node** reads soil moisture, temperature, humidity and light, drives
  a pump, fan and grow light, and runs irrigation rules locally.
- **MQTT** carries telemetry and commands between the device, the backend and the
  dashboards.
- A **FastAPI backend** validates messages, persists them through SQLAlchemy
  into **PostgreSQL** (the test suite uses SQLite), raises alerts and serves a
  documented REST API.
- **Node-RED** and **Grafana** dashboard configurations are provided for live
  monitoring/manual controls and historical analytics; their runtimes are
  pending verification.
- A lightweight **predictive baseline** estimates the soil-moisture decline rate
  and the irrigation time that may be needed.

## 2. Project objectives

- Smart soil monitoring (soil moisture, temperature, humidity, light).
- Automated irrigation with hysteresis and hard safety limits.
- Environmental monitoring and alerting.
- Reliable MQTT communication with acknowledgements and reconnection.
- A predictive irrigation baseline with explicit assumptions.
- Water-use estimation from flow rate and pump runtime.
- Remote monitoring and manual control through dashboards.

## 3. Architecture

```mermaid
flowchart TD
    subgraph HW["Virtual hardware - Wokwi simulation (not a physical deployment)"]
        S["Soil moisture / DHT22 / LDR"] --> ESP["ESP32 DevKit V1 + firmware"]
        ESP --> R["Pump / fan / grow-light relay indicators"]
    end
    ESP -->|MQTT telemetry, status, alerts| MQ["MQTT broker<br/>Mosquitto (deployment)<br/>Aedes (dev tests)"]
    MQ -->|subscribe farm/+/+| API["FastAPI backend"]
    API --> DB[("PostgreSQL")]
    API -->|control commands| MQ
    MQ -->|farm/node1/control| ESP
    DB --> NR["Node-RED Dashboard 2.0<br/>live monitoring + controls"]
    DB --> G["Grafana<br/>historical analytics"]
    API --> AUTO["Automation mirror + alerts"]
    API --> AN["Baseline irrigation analytics"]
    AUTO --> DB
    AN --> DB
```

Control hierarchy (safety first):

1. Emergency stop (physical button or MQTT command)
2. Pump safety interlocks (invalid soil, tank low, max runtime, cooldown)
3. Manual mode (expires 10 minutes after MQTT loss)
4. Edge automatic rules on the ESP32
5. Backend automation mirror (logs recommendations, syncs thresholds)

**Simulation vs. physical deployment:** the ESP32, sensors and relay channels are
Wokwi virtual parts. The broker, backend, database and dashboards are real
software components; their runtime verification status is listed under
Limitations. No physical field installation exists.

More: [system architecture](docs/architecture/system-architecture.md),
[data flow](docs/architecture/data-flow.md).

## 4. Technology stack

| Layer | Technology |
| --- | --- |
| Microcontroller | ESP32 DevKit V1 |
| Firmware language | Arduino C++ |
| Build system | PlatformIO |
| Hardware simulation | Wokwi |
| Messaging | MQTT (Mosquitto configuration) |
| Development broker | Aedes (Node.js, tests/local only) |
| Backend language | Python 3 |
| API framework | FastAPI + Pydantic |
| Database | PostgreSQL |
| ORM / migrations | SQLAlchemy 2 + Alembic |
| Live dashboard | Node-RED + FlowFuse Dashboard 2.0 |
| Analytics dashboard | Grafana |
| ML tooling | scikit-learn (optional synthetic demo) |
| Orchestration | Docker Compose |
| Testing | Pytest, FastAPI TestClient, PlatformIO/Unity |

## 5. Features

Implemented:

- ESP32 firmware with DHT22, soil moisture and LDR acquisition, median filtering
  and validity checks.
- Local irrigation automation with hysteresis for pump, fan and grow light.
- Pump safety: maximum runtime, cooldown, invalid-reading failsafe, tank
  interlock (logic ready, sensor extension not wired).
- Emergency stop (button and MQTT) and manual mode with timeout.
- MQTT with QoS 1, last will/offline status, command deduplication,
  acknowledgements and reconnect with exponential backoff.
- FastAPI ingestion worker, REST API, alerts and automation audit log.
- PostgreSQL schema with Alembic migrations.
- Irrigation session tracking with estimated water volume.
- Baseline irrigation prediction and analytics summary.
- Node-RED dashboard flow and 8 Grafana dashboard definitions (provisioning
  configuration included; runtimes pending verification).
- Docker Compose stack for Mosquitto, PostgreSQL, backend, Node-RED and Grafana.
- Automated backend, MQTT integration and performance tests; firmware logic
  unit tests are written but require a host C++ compiler to execute.

## 6. Automation thresholds

| Parameter | ON condition | OFF condition |
| --- | --- | --- |
| Soil moisture | Below 30 % | Above 65 % |
| Temperature | Above 32 °C | Below 28 °C |
| Light | Below 300 lux | Above 500 lux |

The gap between ON and OFF is a **hysteresis dead band**: the pump starts below
30 % and keeps running until 65 %, preventing rapid switching. Invalid readings
always deactivate an actuator.

Safety interlocks (always active, even in manual mode):

- Pump maximum runtime (300 s) then cooldown (120 s).
- Invalid soil reading forces the pump off.
- Tank level below the minimum blocks the pump (when tank monitoring is enabled).
- Emergency stop forces all actuators off.

Details: [automation rules](docs/automation/automation-rules.md).

## 7. MQTT topics

| Topic | Direction | QoS | Retained | Purpose |
| --- | --- | --- | --- | --- |
| `farm/node1/telemetry` | device -> backend | 1 | no | Sensor readings every 5 s |
| `farm/node1/status` | device -> backend | 1 | yes | Online state; last will publishes offline |
| `farm/node1/control` | dashboard/backend -> device | 1 | no | Commands (mode, actuator, config, emergency) |
| `farm/node1/actuators` | device -> backend | 1 | no | Command acknowledgements |
| `farm/node1/alerts` | device -> backend | 1 | no | Fault and safety alerts |

Telemetry example:

```json
{
  "device_id": "node1",
  "temperature": 29.5,
  "humidity": 65.0,
  "soil_moisture": 42.0,
  "light_intensity": 450,
  "timestamp": "2026-12-20T10:00:00Z",
  "firmware_version": "1.0.0",
  "faults": []
}
```

Full payloads: [MQTT topic reference](docs/mqtt/mqtt-topic-reference.md).

## 8. API documentation

Interactive OpenAPI documentation is served at `http://localhost:8000/docs`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Database and MQTT health |
| GET | `/api/v1/sensors/latest` | Latest reading per device |
| GET | `/api/v1/sensors/history` | Filtered history (device, time, paging) |
| GET | `/api/v1/devices` | Devices and online state |
| GET | `/api/v1/actuators` | Latest actuator states |
| POST | `/api/v1/actuators/control` | Validated actuator command over MQTT |
| GET | `/api/v1/alerts` | Alerts with resolved filter |
| GET | `/api/v1/analytics/summary` | Aggregated statistics |
| GET | `/api/v1/analytics/irrigation-prediction` | Baseline irrigation estimate |
| GET | `/api/v1/automation/config` | Read thresholds and mode |
| PUT | `/api/v1/automation/config` | Update and synchronize the device |

Local startup:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

## 9. Installation and execution (Windows PowerShell)

### Prerequisites

- Python 3.11+ (`py --version`)
- Node.js 20+ (dev broker, Node-RED)
- Docker Desktop (optional: Mosquitto, PostgreSQL, Node-RED, Grafana)
- PlatformIO and the Wokwi extension for the virtual ESP32

### 9.1 Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

### 9.2 Firmware build

```powershell
Copy-Item firmware\include\secrets.h.example firmware\include\secrets.h
# edit WiFi / MQTT settings in secrets.h (git-ignored)
.\.venv\Scripts\python.exe -m pip install platformio
Set-Location firmware
..\.venv\Scripts\pio.exe run -e esp32dev
```

Open `firmware/diagram.json` in VS Code with the Wokwi extension to simulate.
Wokwi cannot reach your PC's `localhost`; use the Wokwi IoT Gateway, a public
broker, or the simulator bridge below. See
[Wokwi simulation](docs/deployment/wokwi-simulation.md).

### 9.3 MQTT development broker

The deployment broker is Mosquitto (`docker-compose.yml`). For local tests
without Docker, a lightweight Aedes broker is included:

```powershell
npm install --prefix scripts/dev-broker
node scripts\dev-broker\broker.js
# broker on 127.0.0.1:1883
```

### 9.4 Database setup

Production (PostgreSQL through Docker):

```powershell
Copy-Item .env.example .env
docker compose up -d postgres
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
```

Quick local demo (SQLite - development convenience only, not PostgreSQL):

```powershell
$env:DATABASE_URL="sqlite+pysqlite:///./demo.db"
$env:AUTO_CREATE_TABLES="true"
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Feed the backend with the clearly-labelled simulator bridge:

```powershell
.\.venv\Scripts\python.exe scripts\simulator_bridge.py --host 127.0.0.1
```

### 9.5 Node-RED import

```powershell
docker compose --profile dashboards up -d nodered
```

Open http://localhost:1880, Menu -> Import, select
`frontend/nodered/flows.json`, confirm the MQTT broker host (`mosquitto` in
Docker, `localhost` locally), deploy, then open http://localhost:1880/farm.

### 9.6 Grafana provisioning

```powershell
docker compose --profile dashboards up -d grafana
```

Once the Docker stack is running, Grafana at http://localhost:3000 provisions
the PostgreSQL datasource and the 8 dashboards from
`frontend/grafana/dashboards/`.

### 9.7 Full Docker Compose stack

```powershell
Copy-Item .env.example .env
docker compose --profile dashboards up -d --build
```

> Docker deployment was **not verified** on the development machine (the Docker
> daemon was unavailable). The Compose configuration is provided but untested
> here.

## 10. Testing results

Recorded results from the Part 1.5 verification run (development environment,
Windows 11, Python 3.14, Node.js 26, PlatformIO 6.2.0):

| Suite | Command | Result |
| --- | --- | --- |
| Backend unit/API | `pytest` in `backend/` | **47 passed** |
| MQTT integration | `pytest tests/integration` | **5 passed** (incl. broker-restart reconnect) |
| Performance | `pytest tests/performance -q -s` | **3 passed** |
| ESP32 firmware build | `pio run -e esp32dev` | **SUCCESS** (RAM 14.5 %, Flash 61.7 %) |

Measured performance across recorded runs in that environment:
`/health` p95 25-28 ms, `/sensors/history` p95 18-32 ms,
MQTT -> database 36-72 msg/s end-to-end (varies with machine load).

These are recorded results from one development machine, not production
benchmarks. The MQTT integration tests use the Aedes development broker;
Mosquitto runtime behaviour was not verified. Raw logs are in
`screenshots/Testing/` and [the final test report](docs/testing/final-test-report.md).

## 11. Limitations

- **No physical hardware deployment.** The project targets simulated ESP32
  hardware; no real soil, pump or field measurements exist.
- **Wokwi simulation was not executed** in the development environment (no
  Wokwi CLI/account token). The firmware compiles and the project files are
  ready.
- **PostgreSQL runtime was not verified** (not installed; Docker unavailable).
  The Alembic migration was validated by offline PostgreSQL DDL generation.
- **Docker stack was not executed** (Docker daemon unavailable).
- **Node-RED dashboard runtime was not verified** (Dashboard 2.0 nodes did not
  register in the available environment).
- **Grafana runtime was not verified** (requires Docker + PostgreSQL).
- **MQTT integration tests used Aedes, not Mosquitto.** Mosquitto executable is
  blocked by this machine's Application Control policy.
- **Native firmware unit tests were not executed** (no host C++ compiler).
- **Predictive irrigation is a baseline**, not a validated agronomic model. It
  uses a robust soil-moisture trend with stated assumptions and no confidence
  score.
- **Water consumption is estimated** from an assumed flow rate and pump runtime;
  there is no flow meter.
- **No measured water savings or field accuracy results.**
- **TLS and API authentication are not implemented** - future security work.
- Single-zone deployment; threshold changes are not persisted in ESP32 NVS.

## 12. Future scope

- Multi-zone irrigation with per-zone valves and configuration.
- LoRaWAN for long-range field connectivity.
- Solar power with a proper MPPT controller and battery protection.
- Soil pH and EC sensing (with the caveat that they do not measure NPK).
- Ultrasonic tank-level monitoring.
- TinyML crop-health and anomaly monitoring.
- Weather-aware irrigation (rain forecast, evapotranspiration).
- Production-grade authentication, TLS and OTA firmware updates.

Design notes: [roadmap](docs/future-expansion/roadmap.md) and
[extensions/](extensions/).

## 13. Author

**Deepshikha Pankaj**
B.Tech - Artificial Intelligence & Data Science

GitHub: [https://github.com/Deepshikhakumari25](https://github.com/Deepshikhakumari25)

Guidance: Umesh Sir.

## Repository

https://github.com/Deepshikhakumari25/AI-Enabled-Smart-Agriculture-Monitoring-and-Predictive-Irrigation-System

## License

MIT - see [LICENSE](LICENSE).
