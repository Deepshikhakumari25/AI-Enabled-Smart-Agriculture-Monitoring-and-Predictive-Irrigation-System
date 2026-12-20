# Node-RED Dashboard

Flow: [`flows.json`](flows.json) - built for Node-RED 4 with
**FlowFuse Dashboard 2.0** (`@flowfuse/node-red-dashboard`).

## Import

1. Open Node-RED (http://localhost:1880).
2. Menu -> Import -> paste `flows.json` (or upload the file).
3. Open the MQTT broker config node and confirm host/port
   (`mosquitto:1883` inside Docker, `localhost:1883` locally).
4. Deploy and open http://localhost:1880/farm.

## Dashboard layout

| Group | Widgets |
| --- | --- |
| Live sensors | Soil gauge, temperature, humidity, light, last telemetry, connection status |
| Controls | Auto/manual selector, pump/fan/grow-light switches, emergency stop, clear emergency, last ack |
| Threshold configuration | Six sliders + Apply |
| Alerts | Latest device alerts |
| History | Soil moisture chart from the backend API |

## Command semantics

- Actuator switches are accepted by the device **only in manual mode**.
  Select "Manual" first (the REST API can switch automatically; the dashboard
  sends the mode explicitly).
- Every command contains a unique `command_id`; the firmware ignores
  duplicates.
- Emergency stop latches all actuators off; "Clear emergency" is deliberate.
- Threshold sliders are stored in flow context and sent as one `config`
  command when **Apply thresholds** is pressed.

## History chart

The chart fetches `http://backend:8000/api/v1/sensors/history?limit=100` every
60 seconds. If Node-RED runs outside Docker, change the URL in the
`GET /sensors/history` node to `http://localhost:8000/...`.

## Verification status

The flow JSON is syntactically valid (parsed, 57 nodes, unique IDs).

A runtime attempt was made with Node-RED 5.0.12 and Dashboard 2.0 v1.41.0.
Node-RED started, but the Dashboard palette (`ui_base`, `ui_page`, ...) did
not register in that environment and the Node process was terminated within
seconds by the shared machine. The dashboard therefore has **not** been
visually verified. Widget property names can differ between Dashboard 2.0
releases: if a widget shows a configuration error after import, compare its
properties with the installed version's documentation.

Recommended verification on a normal machine:

```powershell
docker compose --profile dashboards up -d nodered
# import flows.json, deploy, open http://localhost:1880/farm
```
