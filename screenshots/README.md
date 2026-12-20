# Screenshots & Visual Evidence

Nothing here is mocked up. Every image is either a genuine capture from a
running application or a clearly-labelled generated diagram/design graphic.

## Captured and verified

| Evidence | Location | Kind |
| --- | --- | --- |
| FastAPI Swagger UI - endpoint list | `Backend-API/swagger-ui-endpoints.png` | **Genuine application screenshot** (1600x1200) |
| FastAPI Swagger UI - schemas | `Backend-API/swagger-ui-schemas.png` | **Genuine application screenshot** (1600x1200) |
| System architecture | `Architecture/system-architecture.png` | Conceptual diagram (1600x900), clearly labelled - **not** a screenshot |
| 7 LinkedIn graphics | `LinkedIn/01...07*.png` | Generated portfolio graphics (1200x627), not screenshots |
| 5 Instagram graphics | `Instagram/01...05*.png` | Generated portfolio graphics (1080x1350), not screenshots |
| Test evidence and audit logs | `Testing/*.txt` | Text command output with exit codes |

The architecture diagram and social graphics are design artefacts, not
captures of Wokwi, Node-RED or Grafana.

## Implemented but not runtime-verified

These exist in the repository but could not be captured because the runtime was
not available in this environment:

| Feature | Files | Blocker |
| --- | --- | --- |
| Wokwi ESP32 circuit | `firmware/diagram.json`, `wokwi.toml` | No Wokwi CLI/account token |
| ESP32 serial monitor | `firmware/src/main.cpp` console | Wokwi not executed |
| Live soil/temperature readings | Wokwi virtual sensors | Wokwi not executed |
| MQTT message flow | `docs/mqtt/`, broker logs | No GUI capture; text logs only |
| Node-RED dashboard | `frontend/nodered/flows.json` | Dashboard palette did not register at runtime |
| Grafana dashboards | `frontend/grafana/dashboards/` | Docker + PostgreSQL unavailable |
| PostgreSQL persistence | `backend/alembic/` | PostgreSQL not installed |
| Docker Compose stack | `docker-compose.yml` | Docker daemon unavailable |

## Pending external environment

Empty folders reserved for evidence that requires another machine:

- `Wokwi/` - virtual circuit screenshot
- `Serial-Monitor/` - ESP32 console output
- `Node-RED/` - dashboard screenshot
- `Grafana/` - analytics dashboard screenshot
- `MQTT/` - broker/UI screenshot

Reproduction instructions are in `docs/finalization/part-1.5-readiness-report.md`
and `docs/deployment/`.
