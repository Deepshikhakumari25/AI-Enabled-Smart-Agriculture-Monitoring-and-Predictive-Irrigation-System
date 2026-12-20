# Screenshots & Visual Evidence

Nothing here is mocked up. Every image is either a genuine capture from a
running application or a clearly-labelled generated diagram/design graphic.

## Captured and verified

| Evidence | Location | Kind |
| --- | --- | --- |
| FastAPI Swagger UI - endpoint list | `Backend-API/swagger-ui-endpoints.png` | **Genuine application screenshot** (1600x1200) |
| FastAPI Swagger UI - schemas | `Backend-API/swagger-ui-schemas.png` | **Genuine application screenshot** (1600x1200) |
| Swagger endpoint crop | `Backend-API/swagger-ui-endpoints-crop.png` | Genuine crop, used in the LinkedIn graphic |
| Node-RED editor with deployed flow | `Node-RED/node-red-editor-flow.png` | **Genuine application screenshot** (1600x1200) |
| Node-RED MQTT input nodes | `Node-RED/node-red-editor-mqtt-nodes.png` | Genuine crop, used in the social graphics |
| System architecture | `Architecture/system-architecture.png` | Conceptual diagram (1600x900), clearly labelled - **not** a screenshot |
| 7 LinkedIn graphics | `LinkedIn/01...07*.png` | Generated portfolio graphics (1200x627), not screenshots |
| 5 Instagram graphics | `Instagram/01...05*.png` | Generated portfolio graphics (1080x1350), not screenshots |
| Test evidence and audit logs | `Testing/*.txt` | Text command output with exit codes |

### Node-RED runtime status

Node-RED 4.1.20 was executed locally with the project flow and Dashboard 2.0
v1.41.0:

- Flow deploys without errors.
- MQTT broker connects, and live widget values arrive over socket.io
  (soil 34.3 %, 29.7 °C, 54.6 % RH, 925 lux from the simulator bridge).
- The dashboard **client UI did not render widgets** in the captured browser
  environment (socket transport errors), so **no dashboard screenshot exists**.
- The genuine **editor** screenshot above is captured and verified.

## Implemented but not runtime-verified

| Feature | Files | Blocker |
| --- | --- | --- |
| Wokwi ESP32 circuit | `firmware/diagram.json`, `wokwi.toml` | No Wokwi CLI/account token |
| ESP32 serial monitor | `firmware/src/main.cpp` console | Wokwi not executed |
| Live soil/temperature readings | Wokwi virtual sensors | Wokwi not executed |
| Node-RED dashboard UI | `frontend/nodered/flows.json` | Client widgets did not render (server verified) |
| Grafana dashboards | `frontend/grafana/dashboards/` | Docker + PostgreSQL unavailable |
| PostgreSQL persistence | `backend/alembic/` | PostgreSQL not installed |
| Docker Compose stack | `docker-compose.yml` | Docker daemon unavailable |
| MQTT broker UI | - | No GUI; text logs only |

## Pending external environment

Empty folders reserved for evidence that requires another machine:

- `Wokwi/` - virtual circuit screenshot
- `Serial-Monitor/` - ESP32 console output
- `Grafana/` - analytics dashboard screenshot
- `MQTT/` - broker/UI screenshot
- `Node-RED/` contains the editor capture; a dashboard capture is still pending

Reproduction instructions are in `docs/finalization/part-1.5-readiness-report.md`
and `docs/deployment/`.
