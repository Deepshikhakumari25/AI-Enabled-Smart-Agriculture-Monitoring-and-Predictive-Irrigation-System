# Automation Rules

## 1. Thresholds and hysteresis

| Actuator | Activates | Deactivates | Dead band |
| --- | --- | --- | --- |
| Pump | soil < 30 % | soil > 65 % | 30-65 % |
| Fan | temperature > 32 °C | temperature < 28 °C | 28-32 °C |
| Grow light | light < 300 lux | light > 500 lux | 300-500 lux |

Without hysteresis the pump would chatter around 30 %:

```
soil = 29.9 -> ON, soil = 30.1 -> OFF, soil = 29.8 -> ON ...
```

With hysteresis the pump starts below 30 % and keeps running until the soil
reaches 65 %, so each irrigation cycle has a purpose.

Example:

```
soil 45 %, pump off -> stays off (inside dead band)
soil 29 %, pump off -> turns ON
soil 40 %, pump on  -> stays ON (inside dead band)
soil 66 %, pump on  -> turns OFF
```

## 2. Execution locations

| Logic | Where | Always active |
| --- | --- | --- |
| Hysteresis rules | ESP32 `automation.cpp` | Yes (auto mode) |
| Pump safety | ESP32 `applyPumpSafety` | Yes, even in manual |
| Emergency stop | ESP32 + backend command | Yes |
| Rule mirror | Backend `automation/engine.py` | Logs recommendations |

The edge controller owns actuator decisions. The backend records what the
rules would recommend so drift between policy and device state is visible in
`automation_logs` and Grafana.

## 3. Modes

- **Automatic** (default): hysteresis controls pump, fan and grow light.
- **Manual**: commands from Node-RED or the REST API control the actuators.
  Automatic thresholds do not override manual states.
- **Emergency stop**: latched all-off state from the physical button or an MQTT
  command. Cleared explicitly (`emergency clear` command or serial `estop clear`).

Manual mode expires 10 minutes after the MQTT connection is lost, after which
the node returns to automatic control (documented failsafe).

## 4. Pump safety interlocks

Applied by `applyPumpSafety()` on every evaluation, in every mode:

| Interlock | Effect |
| --- | --- |
| Invalid soil reading | Pump forced OFF (`SOIL_SENSOR_FAULT` alert) |
| Tank level below minimum | Pump blocked (when tank monitoring is enabled) |
| Maximum runtime (300 s default) | Pump forced OFF, cooldown started, critical alert |
| Cooldown (120 s default) | Blocks starting the pump; never interrupts a running pump |

Additional protections:

- Hysteresis prevents short cycling.
- Manual pump requests are cleared after a max-runtime event.
- Cooldown timestamps use wraparound-safe `millis()` arithmetic.
- On startup all relays are set OFF before any rule is evaluated.

## 5. Tank level

Tank monitoring is disabled by default (`TANK_MONITORING_ENABLED 0`) because no
tank sensor exists in the current build. The telemetry field, backend alert and
pump interlock are implemented and ready for the
[water tank extension](../../extensions/water-tank-monitoring/README.md).

## 6. Configuration

Runtime thresholds are stored in `automation_config` and can be changed with
`PUT /api/v1/automation/config`. Changes are persisted and sent to the device as
a `config` MQTT command (the API response reports `device_sync`). The ESP32 also
keeps safe compile-time defaults so it can run without ever receiving config.

Validation rules: `soil_on < soil_off`, `temperature_off < temperature_on`,
`light_on < light_off`, runtime 10-3600 s, cooldown 0-3600 s.

## 7. Known limitations

- The device does not monitor backend liveness while the broker is reachable;
  local automatic mode runs regardless, so this does not affect irrigation.
- Manual mode is global (one mode for all three actuators), not per actuator.
- Threshold changes are not persisted in ESP32 NVS: after a reboot the device
  falls back to compile-time defaults until the backend re-sends config.
