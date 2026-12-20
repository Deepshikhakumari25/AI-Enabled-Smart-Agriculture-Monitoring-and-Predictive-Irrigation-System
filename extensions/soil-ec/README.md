# Extension: Soil EC (electrical conductivity)

Status: **not implemented** (interface design only).

## What EC measures
Electrical conductivity indicates the concentration of soluble salts in the
soil solution (salinity). It is affected by soil moisture, temperature and
fertilizer. Values are usually reported in dS/m or µS/cm at 25 °C.

## Hardware interface
| Item | Option |
| --- | --- |
| Sensor | Analog EC probe with conditioner (e.g. DFR0300-style) |
| ADC | ADS1115 over I2C |
| Compensation | Temperature reading (DHT22 or DS18B20) |

## Firmware interface
```cpp
struct EcReading {
  float ec_ds_per_m;   // temperature compensated to 25 C
  bool valid;
};
```

## MQTT and backend
```json
{ "device_id": "node1", "soil_ec": 1.35, "timestamp": "..." }
```
Persist in `sensor_readings.soil_ec`, show in Grafana and include in the
irrigation prediction once a crop-specific relationship is validated.

## Caveats
- EC depends strongly on moisture: compare readings at similar soil water content.
- EC is **not** a direct NPK measurement. It reflects dissolved salts in
  general; it cannot separate nitrogen, phosphorus and potassium.
