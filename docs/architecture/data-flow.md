# Data Flow

## 1. Telemetry path (device -> dashboard)

```
ESP32 (5 s loop)
  -> MQTT publish farm/node1/telemetry  (QoS 1, JSON)
    -> Mosquitto
      -> FastAPI MqttService._on_message (callback thread)
        -> dispatch queue
          -> worker thread
            -> TelemetryPayload validation (Pydantic)
              -> sensor_readings INSERT
              -> device_status upsert
              -> alert evaluation
              -> automation recommendation (auto mode)
                -> automation_logs
                  -> Node-RED dashboard (live gauges)
                  -> Grafana (SQL panels)
```

Failure handling:

| Failure | Behaviour |
| --- | --- |
| Invalid JSON | Message discarded and logged |
| Schema violation | `ValidationError` logged, nothing persisted |
| Database error | Transaction rolled back, worker keeps running |
| Queue full | Message dropped with an error log (backpressure) |
| Device offline | Last known reading stays visible; `DEVICE_OFFLINE` alert after timeout |

## 2. Command path (dashboard -> actuator)

```
User toggles switch (Node-RED)
  -> JSON command farm/node1/control
    -> Mosquitto
      -> ESP32 MQTT callback
        -> command validation + duplicate check
          -> command queue
            -> main loop
              -> manual mode check
                -> actuator output
                  -> ack farm/node1/actuators
                    -> backend actuator_events
                      -> dashboard state
```

The backend REST equivalent is `POST /api/v1/actuators/control`. Because the
device accepts actuator commands only in manual mode, the API sends a
`mode: manual` command first (`switch_to_manual`, default true).

## 3. Irrigation accounting

```
pump ack "on"  -> open irrigation_history row
pump ack "off" -> close row:
                   duration = ended_at - started_at
                   estimated_water = flow_lpm / 60 * duration
```

Water is an **estimate**. There is no flow meter. The configured flow rate is
an assumption and is labelled as such in Grafana and the API.

## 4. Analytics path

```
sensor_readings (window)
  -> /api/v1/analytics/summary          (min/max/avg, pump runtime, alerts)
  -> /api/v1/analytics/irrigation-prediction
       -> robust median pairwise slope
       -> hours until soil-on threshold
       -> recommended pump seconds (capped at max runtime)
       -> estimated litres = flow x seconds
```

The prediction output documents its assumptions and is not presented as a
calibrated model.

## 5. Message contract summary

| Topic | Direction | QoS | Retained | Payload |
| --- | --- | --- | --- | --- |
| farm/node1/telemetry | device -> backend | 1 | no | sensor readings |
| farm/node1/status | device -> backend | 1 | yes | online/offline (LWT) |
| farm/node1/control | dashboard/backend -> device | 1 | no | commands |
| farm/node1/actuators | device -> backend | 1 | no | acknowledgements |
| farm/node1/alerts | device -> backend | 1 | no | fault alerts |

Details: [MQTT topic reference](../mqtt/mqtt-topic-reference.md).
