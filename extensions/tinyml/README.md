# Extension: TinyML anomaly detection with Edge Impulse

Status: **not implemented** (interface design only).

## Goal
Detect sensor faults or unusual soil behaviour on-device, without sending raw
data to the cloud.

## Approach
1. Collect a dataset of sensor windows (soil, temperature, humidity, light)
   including labelled faults (disconnected probe, stuck value, spikes).
2. Train a small model in Edge Impulse (e.g. anomaly detection with
   K-means / Gaussian mixture, or a tiny dense network).
3. Export as an Arduino C++ library.
4. Integrate into `SensorManager::read()`:

```cpp
#include <edge_impulse_anomaly.h>

bool anomaly = run_classifier(
    soil_moisture, temperature, humidity, light_lux);
if (anomaly) faults.add("model_anomaly");
```

## Constraints
- Keep the model tiny (tens of KB) for the ESP32.
- Flash the model only if RAM/Flash budgets are verified.
- Do not claim fault detection accuracy without a labelled validation set.
- The existing rule-based fault detection (ADC rails, NaN, ranges) stays as a
  fallback even when TinyML is enabled.

## MQTT
Add `"model_anomaly"` to the telemetry `faults` array; the backend already
stores arbitrary fault strings.
