# Docker Deployment

## 1. Prerequisites

- Windows 11 with WSL2, or Linux/macOS
- Docker Desktop with the daemon running
- `docker compose` v2
- Free ports: 1883, 5432, 8000, 1880, 3000

## 2. Configuration

```powershell
Copy-Item .env.example .env
# edit credentials in .env - never commit it
```

`.env` is git-ignored. Mosquitto gets its credentials at container start; the
PostgreSQL and Grafana passwords are read from the same file.

## 3. Start

Full stack:

```powershell
docker compose --profile dashboards up -d --build
```

Minimal (broker + database + API only):

```powershell
docker compose up -d mosquitto postgres backend
```

| Service | URL |
| --- | --- |
| FastAPI docs | http://localhost:8000/docs |
| Node-RED editor | http://localhost:1880 |
| Node-RED dashboard | http://localhost:1880/farm |
| Grafana | http://localhost:3000 |
| MQTT broker | localhost:1883 |
| PostgreSQL | localhost:5432 |

## 4. First run

1. The backend container runs `alembic upgrade head` before uvicorn.
2. Import `frontend/nodered/flows.json` in Node-RED (Menu -> Import).
   The flow's MQTT broker host is `mosquitto`, which resolves inside the
   Compose network.
3. Grafana provisions the PostgreSQL datasource and dashboards from
   `infrastructure/grafana/provisioning` and `frontend/grafana/dashboards`.
4. Start the ESP32/Wokwi or the simulator bridge against `localhost:1883`:
   ```powershell
   .\.venv\Scripts\python.exe scripts\simulator_bridge.py --host localhost
   ```

## 5. Operations

```powershell
docker compose ps
docker compose logs -f backend
docker compose --profile dashboards stop nodered grafana
docker compose down          # keeps named volumes
docker compose down -v       # DANGER: deletes database data
```

## 6. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| Backend restarts repeatedly | PostgreSQL not ready yet; check `docker compose logs postgres` |
| MQTT `not authorized` | Credentials in `.env` differ between broker and backend |
| Grafana shows no data | Datasource password or `postgres` hostname; check provisioning logs |
| Node-RED dashboard empty | Flow not imported, or MQTT broker name mismatch |
| Port already in use | Stop the conflicting local service or change the port mapping |

## 7. Notes on this repository's verification

The Docker daemon was not available in the environment where this project was
built, so the Compose stack could not be executed there. Backend, MQTT,
firmware and analytics were verified through their own test suites instead.
See `docs/testing/final-test-report.md`.
