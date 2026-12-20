# Validation Plan

## 1. Scope

This plan covers the software platform and the virtual hardware demonstration.
It does not cover field crop yields or physical installation.

## 2. Test levels

| Level | Tool | Location | Requires |
| --- | --- | --- | --- |
| Firmware logic unit tests | PlatformIO + Unity | `firmware/test/test_native` | Host C++ compiler |
| Backend unit/API tests | pytest + FastAPI TestClient | `backend/tests` | Python only (SQLite) |
| MQTT integration | pytest + paho + Aedes dev broker | `tests/integration` | Node.js |
| Performance | pytest against a live backend | `tests/performance` | Running backend + broker |
| Wokwi simulation | Wokwi | manual | Wokwi account |
| Container stack | Docker Compose | manual | Docker daemon |

## 3. Traceability

| Requirement | Verification |
| --- | --- |
| Sensor calibration and validation | `test_logic.cpp`, `test_mqtt_payloads.py` |
| Hysteresis prevents oscillation | `test_automation_engine.py`, `test_logic.cpp` |
| Pump max runtime / cooldown | `test_logic.cpp` (overrun, wrap-around, cooldown) |
| Invalid soil fails safe | `test_logic.cpp`, `test_automation_engine.py` |
| Manual mode not overridden | `test_logic.cpp` |
| Telemetry -> DB -> API | `test_mqtt_end_to_end.py`, `test_api.py` |
| Command -> MQTT | `test_mqtt_end_to_end.py`, `test_api.py` |
| Ack -> actuator state | `test_mqtt_end_to_end.py`, `test_ingestion.py` |
| Duplicate command protection | `test_ingestion.py` (ack dedupe), firmware ring buffer |
| Alerts | `test_api.py`, `test_ingestion.py` |
| Analytics | `test_analytics_predictor.py`, API summary test |
| API latency / throughput | `test_api_performance.py` |

## 4. Acceptance criteria

- All backend tests pass with zero failures.
- Integration tests pass against a real MQTT broker.
- Firmware compiles for `esp32dev`; native logic tests pass when a host
  compiler is available.
- No fabricated readings, screenshots or metrics anywhere in the repository.
- Every unimplemented/unverified feature is documented as a limitation.

## 5. Execution commands

```powershell
# Backend
cd backend
..\.venv\Scripts\python.exe -m pytest -q

# Firmware build
cd firmware
..\.venv\Scripts\pio.exe run -e esp32dev

# Firmware native logic tests (needs g++ on PATH)
..\.venv\Scripts\pio.exe test -e native

# Integration (root, needs npm install in scripts/dev-broker)
.\.venv\Scripts\python.exe -m pytest tests -q

# Performance (live backend on :8000 and broker on :1883)
.\.venv\Scripts\python.exe -m pytest tests\performance -q -s
```

## 6. Out of scope

- Crop-yield validation.
- Physical sensor accuracy (no hardware).
- Long-term reliability and pump endurance.
- Battery runtime measurement.
- Wokwi cloud execution when no Wokwi license is available.
