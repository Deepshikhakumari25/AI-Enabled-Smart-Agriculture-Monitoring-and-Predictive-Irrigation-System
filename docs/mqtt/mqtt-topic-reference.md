# MQTT Topic Reference

Broker: Eclipse Mosquitto 2 (port 1883). Topic prefix: `farm/`.

## 1. Topic map

| Topic | Direction | QoS | Retained | Purpose |
| --- | --- | --- | --- | --- |
| `farm/node1/telemetry` | Device -> backend | 1 | No | Sensor readings every 5 s |
| `farm/node1/status` | Device -> backend | 1 | **Yes** | Online state; LWT publishes offline |
| `farm/node1/control` | Dashboard/backend -> device | 1 | No | Commands |
| `farm/node1/actuators` | Device -> backend | 1 | No | Command acknowledgements |
| `farm/node1/alerts` | Device -> backend | 1 | No | Sensor/safety alerts |

## 2. Telemetry

```json
{
  "device_id": "node1",
  "temperature": 29.5,
  "humidity": 65.0,
  "soil_moisture": 42.0,
  "light_intensity": 450,
  "timestamp": "2026-12-20T10:00:00Z",
  "firmware_version": "1.0.0",
  "uptime_ms": 123456,
  "faults": []
}
```

Fields:

| Field | Range | Notes |
| --- | --- | --- |
| device_id | `[A-Za-z0-9_-]{1,64}` | Required |
| temperature | -40..85 °C | null when the DHT22 fails |
| humidity | 0..100 % | null when the DHT22 fails |
| soil_moisture | 0..100 % | null when the probe is invalid |
| light_intensity | 0..200000 lux | Approximate LDR estimate |
| tank_level | 0..100 % | Optional extension |
| timestamp | ISO-8601 | Device NTP time; may be epoch if unsynced |
| faults | list of strings | e.g. `["soil_moisture"]` |

The server records `received_at` independently, so a device with an unsynced
clock does not corrupt time-series ordering.

## 3. Status

Online (retained):

```json
{ "device_id": "node1", "online": true, "ip_address": "192.0.2.10",
  "rssi": -58, "firmware_version": "1.0.0", "timestamp": "2026-12-20T10:00:00Z" }
```

Last will (retained, published by the broker on unexpected disconnect):

```json
{ "device_id": "node1", "online": false }
```

## 4. Control commands

All commands carry a `command_id` (UUID/hex) for idempotency. The device keeps
the last 8 IDs and ignores duplicates.

Mode:

```json
{ "command_id": "a1b2", "type": "mode", "mode": "manual",
  "source": "dashboard", "timestamp": "2026-12-20T10:01:00Z" }
```

Actuator (accepted only in manual mode):

```json
{ "command_id": "a1b3", "type": "actuator", "actuator": "pump",
  "action": "on", "source": "manual", "timestamp": "2026-12-20T10:01:05Z" }
```

Thresholds:

```json
{ "command_id": "a1b4", "type": "config", "source": "config",
  "thresholds": { "soil_on": 30, "soil_off": 65, "temperature_on": 32,
                  "temperature_off": 28, "light_on": 300, "light_off": 500,
                  "pump_max_runtime_s": 300, "pump_cooldown_s": 120 } }
```

Emergency:

```json
{ "command_id": "a1b5", "type": "emergency", "action": "stop" }
{ "command_id": "a1b6", "type": "emergency", "action": "clear" }
```

## 5. Acknowledgements

```json
{ "device_id": "node1", "command_id": "a1b3", "actuator": "pump",
  "state": "on", "status": "ack", "reason": "manual command accepted",
  "timestamp": "2026-12-20T10:01:06Z" }
```

`status` is one of `ack`, `rejected`, `error`. Rejections create a
`COMMAND_REJECTED` alert in the backend.

## 6. Alerts

```json
{ "device_id": "node1", "severity": "critical", "code": "PUMP_MAX_RUNTIME",
  "message": "Pump exceeded maximum runtime and was switched off",
  "timestamp": "2026-12-20T10:10:00Z" }
```

## 7. Broker configuration

- Anonymous access: development only (`.env` empty MQTT credentials).
- Authenticated mode: `MQTT_USERNAME` / `MQTT_PASSWORD` in `.env`; the
  Mosquitto entrypoint creates the password file at container start.
- No credentials are stored in source code.
- TLS is not configured; terminate TLS at a reverse proxy or add Mosquitto
  certificates for production.
