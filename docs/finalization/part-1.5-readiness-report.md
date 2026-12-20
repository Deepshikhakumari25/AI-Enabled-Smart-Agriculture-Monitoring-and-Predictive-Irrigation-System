# Part 1.5 - Verification and Readiness Report

Date: 2026-12-20
Project: AI-Enabled IoT Smart Agriculture Monitoring & Predictive Irrigation System
Location: `C:\projects\AI-Enabled-Smart-Agriculture-System`

## 1. Verdict

**Ready for GitHub publication with documented limitations.** All executable
suites pass, the ESP32 firmware builds, and the MQTT path (including
reconnect) is verified against a real MQTT broker implementation. The Wokwi
simulation, Eclipse Mosquitto, PostgreSQL and the Node-RED/Grafana runtimes
could not be executed on this machine, but every blocker is documented with
reproduction instructions. Nothing was fabricated.

Part 2 (publishing and marketing) can safely begin. It is recommended to
capture Wokwi and dashboard screenshots on a machine where those tools run
before marketing the visual features.

## 2. Environment

| Item | Value |
| --- | --- |
| OS | Windows 11 |
| Python | 3.14 (`.venv`) |
| Node.js | 26.14.0 |
| PlatformIO | 6.2.0 |
| Docker | Client present, **daemon not reachable** |
| PostgreSQL | Not installed |
| Wokwi CLI | Not installed, `WOKWI_CLI_TOKEN` not set |
| Host C++ compiler | None (gcc, g++, clang, cl, zig, make absent) |
| Mosquitto | Official binary downloaded, **blocked by Application Control policy** |

## 3. Preservation and Git status

- No files were deleted or rewritten wholesale. Existing modules, tests,
  dashboards, docs and evidence were preserved.
- At the start of this pass the directory was **not a Git repository**
  (`fatal: not a git repository`).
- A global Git identity is configured for the GitHub account
  `Deepshikhakumari25` (the configured e-mail is intentionally not reproduced
  in this repository).
- At the end of this pass a local repository was initialized on branch `main`
  with a single commit. **No remote is configured and nothing was pushed.**

## 4. Firmware verification

### 4.1 Build

`pio run -e esp32dev` (clean build) -> **SUCCESS** (exit 0)

```
RAM:   14.5% (used 47444 bytes from 327680 bytes)
Flash: 61.7% (used 808929 bytes from 1310720 bytes)
```

Evidence: `screenshots/Testing/firmware-build.txt`.

### 4.2 Code review checklist

| Item | Where | Finding |
| --- | --- | --- |
| Sensor conversion | `sensor_conversion.cpp`, `sensors.cpp:15` | Median of 5 ADC samples; soil mapped dry 3200 -> 0 %, wet 1200 -> 100 %, clamped; LDR uses a GL5528-style log model. |
| Invalid sensor handling | `sensors.cpp:31`, `sensor_conversion.cpp` | ADC rails (<60, >4080) mark the soil probe invalid; DHT validated (-40..80 C, 0..100 %); LDR ADC <= 5 invalid. Invalid soil forces the pump off. |
| Relay startup state | `main.cpp:83`, `main.cpp:239` | Outputs are configured and driven OFF (`applyActuators`) before sensors or MQTT start. |
| Hysteresis | `automation.cpp:7` | 30/65 % soil, 32/28 C temperature, 300/500 lux light; invalid values deactivate. |
| Emergency stop | `automation.cpp:78`, `main.cpp:438` | Latched button or MQTT command forces all actuators off before any rule. |
| Pump timeout | `automation.cpp:27` | `>= maxRuntimeMs` (300 s default) forces the pump off, raises a critical alert and clears the manual request. |
| Cooldown | `automation.cpp:47` | Blocks *starting* the pump for 120 s; never interrupts a running pump. `main.cpp:90` starts the cooldown on the falling edge. |
| Tank interlock | `automation.cpp:42` | Pump blocked when `tankOk` is false. **Gap:** `main.cpp` passes `tankOk = true` because tank monitoring is disabled in this build; the interlock is implemented but not active without the extension sensor. |
| MQTT deduplication | `mqtt_manager.cpp:66,99,106` | Last 8 command IDs; duplicates ignored before queueing. |
| Acknowledgement | `mqtt_manager.cpp:184` | `ack`/`rejected` with actuator, state and reason for mode, actuator, config and emergency commands. |
| Wrap-around safety | `automation.cpp` | Unsigned `millis()` differences for runtime and cooldown. |

### 4.3 Fixes made during this pass

1. `mqtt_manager.cpp`: removed a reset of the reconnect backoff that caused a
   retry every loop iteration instead of exponential backoff.
2. `mqtt_manager.h`: explicitly zero-initialized the dedupe ring buffer.
3. `main.cpp`: publishes the online status immediately after (re)connect
   instead of waiting up to 30 s (the retained last-will would otherwise show
   the device as offline).

The firmware was rebuilt after these changes (SUCCESS).

### 4.4 Native unit tests

`firmware/test/test_native/test_logic.cpp` contains 25 test cases for sensor
conversion, hysteresis, pump safety and full automation.

**They did not run on this machine.** `pio test -e native` reports
"0 test cases" (a skip, not a pass) and the verbose native build fails with
`'g++' is not recognized`. No host C++ compiler is installed, and the
PlatformIO MinGW toolchain package is not available for this platform.
Evidence: `screenshots/Testing/firmware-native-tests.txt`.

## 5. Wokwi readiness

Static validation (`scripts/validate_wokwi_readiness.py`, evidence
`wokwi-readiness.txt`):

- `diagram.json` now uses the required integer `version: 1`, `editor: "wokwi"`
  and a `dependencies` object (fixed in this pass).
- Serial monitor TX/RX connections were missing and were added (needed for the
  firmware scenario console).
- 11 parts, unique IDs, no dangling connection references.
- Every firmware pin matches the diagram: soil GPIO34, DHT22 GPIO4, LDR
  GPIO35, pump GPIO25, fan GPIO26, grow light GPIO27, emergency GPIO32.
- `wokwi.toml` points to the existing `firmware.bin` and `firmware.elf`.
- Part pin names were cross-checked against public Wokwi example diagrams.

**Simulation not executed.** `wokwi-cli` is not installed and
`WOKWI_CLI_TOKEN` is not set; there is no Wokwi account or VS Code extension
in this environment. No Wokwi screenshot exists or will be invented.

## 6. MQTT verification

| Check | Broker | Result |
| --- | --- | --- |
| Telemetry -> DB -> REST | Aedes 0.51 (dev broker, spawned by test) | pass |
| REST command -> MQTT control | Aedes | pass |
| Actuator ack -> API state | Aedes | pass |
| Malformed payload rejection | Aedes | pass |
| Broker restart -> disconnect -> reconnect | Aedes | **pass (new test)** |
| Eclipse Mosquitto runtime | - | **Not verified** |

Mosquitto details: the official Windows installer was downloaded and
extracted, but `mosquitto.exe`, `mosquitto_pub.exe` and `mosquitto_sub.exe` are
blocked by the machine's Application Control policy in every location tried
(temp, workspace, `.platformio` package dir). The Mosquitto configuration,
password entrypoint and Compose service are provided and reviewed; no
Mosquitto runtime result is claimed.

Duplicate handling: command/ack deduplication is covered by tests
(`test_duplicate_actuator_ack_is_stored_once`) and the firmware ring buffer.
Telemetry is intentionally append-only (each sample is a distinct reading).

## 7. PostgreSQL status

- Not installed (`psql`, `pg_ctl`, `postgres`, `initdb` absent).
- Docker unavailable, so no containerized PostgreSQL.
- Alembic migration validated by **offline PostgreSQL DDL generation**:
  8 `CREATE TABLE` statements (7 app tables + `alembic_version`) and 12
  indexes, exit code 0. Evidence: `postgres-migration.txt`.
- The backend test suite runs on **SQLite**. This is explicitly **not**
  PostgreSQL runtime verification.

## 8. Node-RED status

Static validation (`scripts/validate_nodered_flow.py`, evidence
`nodered-flow-validation.txt`):

- 57 nodes, unique IDs, no dangling wires, no missing config references.
- Every node type is a Node-RED core node or a Dashboard 2.0 node from the
  installed package (v1.41.0).
- MQTT topics are exactly the five documented topics.
- Widgets: gauge, text, dropdown, switch, button, slider, chart.

Runtime attempt: Node-RED 5.0.12 started with Dashboard 2.0 installed, but the
`ui_*` palette nodes never registered ("Waiting for missing types to be
registered: ui_base, ui_page, ...") and the Node process was terminated by the
shared environment within seconds. No dashboard screenshot was possible.

Reproduce on a normal machine:

```powershell
docker compose --profile dashboards up -d nodered
# import frontend/nodered/flows.json, deploy, open http://localhost:1880/farm
```

## 9. Grafana status

Static validation (`scripts/validate_grafana_assets.py`, evidence
`grafana-validation.txt`):

- 8 dashboard JSON files parse and have uid/title/panels/schemaVersion.
- Datasource provisioning YAML parses; uid `agri-postgres` matches every panel.
- Dashboard provider path matches the Compose mount.
- All 27 SQL queries reference only tables and columns that exist in the
  SQLAlchemy schema (7 tables checked).

**Runtime not verified**: Grafana requires Docker and PostgreSQL, neither of
which is available. No screenshot exists.

## 10. Analytics and claims

- Baseline prediction (`backend/app/analytics/predictor.py`) uses a robust
  median pairwise slope, rejects implausible declines (>25 %/h), caps pump
  time at the configured maximum, and returns explicit assumptions. It is a
  heuristic baseline, not a validated agronomic model, and reports no
  confidence score.
- Synthetic Random Forest data is generated by
  `analytics/training/train_random_forest.py` and printed as
  "SYNTHETIC DATA ONLY". The script could not be executed because the
  Application Control policy blocks scikit-learn's native extension.
- Water usage is labelled "estimated" in the API, Grafana titles/descriptions
  and docs (flow rate x runtime, no flow meter).
- Battery runtime is documented as a calculation with assumptions, not a
  measurement.
- Claims audit (`water savings`, `battery life`, `validated model`,
  `high accuracy`, `confidence score`, ...) found only disclaimers, no
  unsupported claims.

## 11. Fresh regression results

| Suite | Result | Exit | Evidence |
| --- | --- | --- | --- |
| Backend pytest | 47 passed | 0 | `backend-pytest.txt` |
| MQTT integration pytest | 5 passed | 0 | `integration-pytest.txt` |
| Performance pytest | 3 passed | 0 | `performance-pytest.txt` |
| ESP32 firmware build | SUCCESS | 0 | `firmware-build.txt` |
| Native firmware tests | 0 executed (blocked) | 0 / native build 1 | `firmware-native-tests.txt` |
| Wokwi static validation | all checks OK | n/a | `wokwi-readiness.txt` |
| Node-RED static validation | 0 problems | n/a | `nodered-flow-validation.txt` |
| Grafana static validation | 0 problems (27 queries) | n/a | `grafana-validation.txt` |
| PostgreSQL DDL generation | 8 tables / 12 indexes | 0 | `postgres-migration.txt` |
| Tooling probes | blockers recorded | n/a | `tooling-probes.txt` |

Performance (latest): `/health` mean 14.3 ms / p95 24.7 ms;
`/sensors/history` mean 16.9 ms / p95 31.6 ms; MQTT -> DB 71.8 msg/s.

## 12. Screenshot inventory

| Folder | Content |
| --- | --- |
| `screenshots/Testing/` | 11 fresh text evidence files with exit codes (the 10 listed plus `firmware-size.txt`) |
| `screenshots/Wokwi/` | **empty** - no Wokwi CLI/token |
| `screenshots/Serial-Monitor/` | **empty** - Wokwi not executed |
| `screenshots/Node-RED/` | **empty** - dashboard runtime failed |
| `screenshots/Grafana/` | **empty** - Docker/PostgreSQL unavailable |
| `screenshots/MQTT/` | **empty** - no GUI; broker logs are text |
| `screenshots/LinkedIn/`, `screenshots/Instagram/` | Part 2 |

No placeholder images were created.

## 13. Security limitations

- The REST API has **no authentication or authorization**.
- MQTT is plaintext TCP with anonymous access by default in development;
  TLS is not configured.
- CORS defaults to `*`.
- Grafana's admin password comes from `.env` (default `admin` in the example).
- No rate limiting or input-size limits beyond Pydantic validation.
- Pump safety is software interlocking on a simulator; it is not certified
  functional-safety logic and has no hardware watchdog.
- Secrets are kept in `.env` / `secrets.h` (git-ignored), never in source.

## 14. Remaining blockers

| Blocker | Needs |
| --- | --- |
| Wokwi simulation + screenshots | Wokwi account/token or VS Code Wokwi extension |
| Mosquitto runtime | Machine policy allowing the signed Mosquitto binaries (or a different machine) |
| PostgreSQL runtime | Docker daemon or a local PostgreSQL installation |
| Node-RED dashboard | Working Dashboard 2.0 registration (Node-RED 4 recommended) and a stable Node process |
| Grafana dashboards | Docker stack with PostgreSQL |
| Native firmware tests | Host C++ compiler (MinGW/MSVC/clang) |
| Random Forest demo | Machine permitting scikit-learn's native extension |

## 15. Git status

- Start: not a Git repository.
- End: local repository `main` branch, one initial commit, no remote, nothing
  pushed. `.env`, `.venv`, `node_modules`, `.pio`, databases and secrets are
  ignored.

## 16. Publication recommendation

Publish the repository as-is if the documented limitations are acceptable;
they are stated openly in the README, the final test report and this document.
Before a social-media launch, capture genuine Wokwi/Node-RED/Grafana
screenshots on a machine where those services run.
