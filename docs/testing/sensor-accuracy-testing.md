# Sensor Accuracy Testing

## 1. What can be tested without hardware

The conversion math is unit tested on the host:

- Soil ADC -> percentage mapping (dry 0 %, wet 100 %, midpoint, clamping).
- Rail detection (disconnected/shorted probe).
- LDR voltage divider -> approximate lux (monotonic curve).
- DHT22 plausibility validation (NaN, humidity > 100 %, impossible temperature).

These tests validate the **code**, not the physical accuracy of a sensor.

## 2. Calibration procedure (real hardware, future)

1. Dry the probe completely in air, record ADC after stabilisation: `SOIL_ADC_DRY`.
2. Submerge the probe to its marked depth in water, record ADC: `SOIL_ADC_WET`.
3. Take 5-7 readings per condition, use the median.
4. Optionally compare against oven-dried soil samples for volumetric water
   content calibration.
5. Update `firmware/include/config.h`, rebuild and reflash.

For the LDR: measure with a phone lux app or a lux meter at 3-5 light levels,
fit the model, and adjust the constant in `sensor_conversion.cpp`.

## 3. Wokwi virtual sensors

A Wokwi potentiometer/photo sensor produces a clean analog signal; it cannot
represent probe drift, soil salinity, air gaps or corrosion. Scenario tests
only demonstrate firmware behaviour under different ADC values.

## 4. Known sources of error

| Sensor | Error source |
| --- | --- |
| Capacitive soil moisture | Soil salinity, temperature, air gaps, probe corrosion |
| DHT22 | Self-heating, long cable, humidity saturation |
| LDR | Non-linear response, spectral mismatch, module tolerance |

## 5. Status

- Unit tests: executed (see [final test report](final-test-report.md)).
- Physical accuracy tests: **not performed** - no hardware available.
