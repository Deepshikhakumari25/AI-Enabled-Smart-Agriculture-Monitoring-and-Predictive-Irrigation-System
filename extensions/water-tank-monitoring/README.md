# Extension: Water tank monitoring

Status: **partially supported in software** (tank_level field + pump interlock
already exist); no physical sensor is implemented in the Wokwi circuit.

## Hardware interface
| Item | Option |
| --- | --- |
| Sensor | HC-SR04 (indoor) or JSN-SR04T (waterproof) ultrasonic |
| Wiring | TRIG GPIO18, ECHO GPIO19 (through a level shifter if required) |
| Mounting | Sensor above the maximum water level, facing the surface |

Tank level percentage:
```
distance_empty_cm = distance from sensor to tank bottom
level_cm = clamp(distance_empty_cm - measured_cm, 0, tank_height_cm)
level_pct = level_cm / tank_height_cm * 100
```

## Software integration (already prepared)
- Telemetry accepts an optional `tank_level` (0-100).
- Backend raises `TANK_LEVEL_LOW` below `tank_min_level_percent`.
- Firmware `AGRI` config has `tankMonitoringEnabled` / `tankMinLevelPercent`.
- `applyPumpSafety()` blocks irrigation when `tankOk` is false.

## Remaining work
1. Implement `readTankLevel()` in the firmware and feed it into
   `AutomationInput.tankOk`.
2. Add the sensor to `diagram.json`.
3. Calibrate and document the geometry of the actual tank.

## Caveats
Ultrasonic readings are affected by foam, condensation and tank shape; use
median filtering and a low-level debounce.
