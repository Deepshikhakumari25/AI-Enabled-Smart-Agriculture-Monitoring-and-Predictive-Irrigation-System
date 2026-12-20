# Final Test Report

Last verification run: 2026-12-20 (Part 1.5 readiness pass)
Platform: Windows 11, Python 3.14 virtual environment, Node.js 26, PlatformIO 6.2.0

> **Part 2 note:** a fresh publication-readiness run was executed afterwards.
> Results: 47 backend tests, 5 MQTT integration tests and 3 performance tests
> passed, and the ESP32 firmware build succeeded; GitHub Actions passed all
> four CI jobs. Raw logs are `screenshots/Testing/part2-*.txt`; the full
> publication record is `docs/finalization/final-release-report.md`.

Every result below comes from a command executed in this pass. Raw output and
exit codes are stored in `screenshots/Testing/`.

## 1. Executed and passing

| # | Suite | Command | Result | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Backend unit/API tests | `pytest` in `backend/` | **47 passed**, 0 failed (0.38 s) | `backend-pytest.txt` |
| 2 | MQTT integration tests | `pytest tests/integration` | **5 passed**, 0 failed (8.64 s) | `integration-pytest.txt` |
| 3 | Performance tests | `pytest tests/performance -q -s` against a live backend | **3 passed**, 0 failed (2.68 s) | `performance-pytest.txt` |
| 4 | ESP32 firmware build | `pio run -e esp32dev` | **SUCCESS** | `firmware-build.txt` |

Firmware memory usage (clean build after the verification fixes):

```
RAM:   14.5% (used 47444 bytes from 327680 bytes)
Flash: 61.7% (used 808929 bytes from 1310720 bytes)
```

Backend coverage: API validation, persistence, MQTT payload validation,
device status, alerts, automation hysteresis, analytics prediction, command
publishing, duplicate-ack protection, irrigation accounting and the offline
device watchdog.

Integration coverage over a real MQTT protocol connection:
telemetry -> database -> API, REST command -> MQTT control topic,
actuator ack -> API, invalid payload rejection, and **broker restart ->
disconnect detection -> automatic reconnection**.

Performance (fresh run): `/health` mean 14.3 ms / p95 24.7 ms;
`/sensors/history` mean 16.9 ms / p95 31.6 ms; MQTT -> DB 71.8 msg/s
end-to-end.

## 2. Broker identification

| Test | Broker |
| --- | --- |
| MQTT integration tests (5) | **Aedes 0.51** development broker (Node.js), spawned by the test on a random port |
| Mosquitto runtime | **Not verified** - the official Mosquitto Windows binary is blocked by the machine's Application Control policy (tried in temp, workspace and user-profile package directories) |

The Mosquitto configuration and Docker Compose service are provided and
reviewed, but no Mosquitto runtime claim is made.

## 3. Static validation (no runtime)

| Asset | Check | Result | Evidence |
| --- | --- | --- | --- |
| Wokwi diagram | JSON, parts, pin map vs `config.h`, serial monitor, `wokwi.toml` artifacts | all pins OK, serial wired, firmware.bin/elf exist | `wokwi-readiness.txt` |
| Node-RED flow | 57 nodes, unique IDs, wire targets, config refs, node types, MQTT topics | 0 problems | `nodered-flow-validation.txt` |
| Grafana | 8 dashboards, provisioning YAML, datasource UID, 27 SQL queries vs ORM schema | 0 problems | `grafana-validation.txt` |
| PostgreSQL migration | Alembic offline PostgreSQL DDL generation | 8 tables (incl. alembic_version), 12 indexes, exit 0 | `postgres-migration.txt` |

## 4. Not executed (documented limitations)

| Item | Exact reason |
| --- | --- |
| Wokwi simulation | `wokwi-cli` not installed and `WOKWI_CLI_TOKEN` not set; no Wokwi account/VS Code extension in this environment |
| Docker Compose stack | Docker daemon not reachable (`dockerDesktopLinuxEngine` pipe missing) |
| Grafana runtime | Requires the Docker stack (Grafana + PostgreSQL) |
| Node-RED runtime | Node-RED 5.0.12 + Dashboard 2.0 1.41 installed; Dashboard `ui_*` nodes did not register and the Node process was terminated by the shared environment within seconds. No browser screenshot possible. |
| PostgreSQL runtime | `psql`/`pg_ctl`/`postgres` not installed; Docker unavailable |
| Firmware native unit tests | No host C++ compiler (gcc/g++/clang/cl absent). `pio test -e native` reports 0 test cases (a skip, not a pass); the native build fails with `'g++' is not recognized`. Evidence in `firmware-native-tests.txt`. |
| Random Forest demo | scikit-learn's native extension is blocked by the Application Control policy |
| Physical sensor accuracy | No physical hardware |
| Battery runtime | No battery/solar hardware; estimation formulas only |

## 5. Screenshot inventory

Only text evidence exists: the eleven `.txt` logs in `screenshots/Testing/`.
No image screenshots were produced, because Wokwi, Node-RED and Grafana did
not run in this environment. Nothing was fabricated.

## 6. Conclusion

The software platform and firmware build are verified, including MQTT
reconnection against a real broker implementation. Virtual-hardware
simulation, Mosquitto, PostgreSQL and the dashboard runtimes remain
unverified here, each with an exact blocking reason and reproduction
instructions in `docs/finalization/part-1.5-readiness-report.md`.
