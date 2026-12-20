# Extension: Soil pH sensor

Status: **not implemented** (interface design only).

## Why pH matters
Soil pH controls nutrient availability. Most crops prefer pH 5.5-7.5. It is a
useful companion to soil moisture, but a pH value alone says nothing about
nutrient concentration.

## Hardware interface
| Item | Option |
| --- | --- |
| Sensor | Analog soil pH probe with signal-conditioning board |
| ADC | ADS1115 (I2C, 16-bit) recommended; ESP32 ADC is noisy for small voltages |
| Wiring | SDA GPIO21, SCL GPIO22, VCC 3V3, GND |
| Optional | DS18B20 for temperature compensation |

## Firmware interface
```cpp
struct PhReading {
  float ph;          // 0..14
  bool valid;
  float rawVoltage;
};
```
Calibration with two buffer solutions (pH 4.01 and 7.00) is mandatory:
`ph = slope * voltage + offset`.

## MQTT and backend
Extend the telemetry payload (the backend schema already ignores unknown
fields, so this is backward compatible):
```json
{ "device_id": "node1", "soil_ph": 6.4, "timestamp": "..." }
```
Add `soil_ph` to `SensorReading`, the Alembic migration, Grafana panels and the
`faults` list when the probe is disconnected.

## Caveats
- Analog pH probes drift and need regular calibration.
- pH is **not** NPK. A pH reading cannot tell you nitrogen, phosphorus or
  potassium levels. NPK requires different sensors or laboratory analysis.
