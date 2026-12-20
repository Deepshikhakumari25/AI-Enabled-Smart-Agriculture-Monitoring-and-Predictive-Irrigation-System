# Extension: Multi-zone irrigation

Status: **not implemented** (interface design only). The current system is a
single zone (`node1`, one pump).

## Goal
Independent irrigation for several zones, each with its own sensor node,
valve/pump and thresholds.

## Data model changes
```sql
ALTER TABLE sensor_readings ADD COLUMN zone_id TEXT;
ALTER TABLE actuator_events ADD COLUMN zone_id TEXT;
CREATE TABLE zone_config (
  zone_id TEXT PRIMARY KEY,
  name TEXT,
  soil_on_threshold REAL,
  soil_off_threshold REAL,
  pump_max_runtime_seconds INT
);
```

## MQTT topics
```
farm/zone1/telemetry      farm/zone1/control
farm/zone2/telemetry      farm/zone2/control
```
The backend's `farm/+/<suffix>` subscriptions already accept multiple devices,
so ingestion works without changes; only per-zone configuration and actuator
routing need to be added.

## Firmware
- One device per zone, same firmware, different `DEVICE_ID` and relay pin.
- A shared pump can be interlocked with a "pump busy" lock or a master valve
  controller.

## Safety
- Zone-level maximum runtime and cooldown.
- Never run two zones from the same pump simultaneously.
- Keep a manual emergency stop per zone and a global one.
