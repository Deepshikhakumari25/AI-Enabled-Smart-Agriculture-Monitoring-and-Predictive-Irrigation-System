# Future Expansion Roadmap

The main platform is a single-zone, virtual-hardware demonstration. The
following extensions are designed but not implemented (details in
`extensions/<name>/README.md`).

## Phase 1 - Sensing extensions

| Extension | Interface | Status |
| --- | --- | --- |
| Soil pH | ADS1115 + analog probe -> `soil_ph` telemetry | Designed |
| Soil EC | ADS1115 + EC probe -> `soil_ec` telemetry | Designed |
| Water tank | Ultrasonic -> `tank_level` (field and interlock already supported) | Partially supported |

pH and EC describe soil chemistry conditions but do **not** measure NPK
concentration. NPK needs laboratory analysis or ion-selective sensors.

## Phase 2 - Connectivity

| Extension | Purpose |
| --- | --- |
| LoRa | Long range, low bandwidth telemetry via gateway |
| ESP-NOW | Low-power multi-node local mesh |
| TLS for MQTT | Encrypt broker traffic |

## Phase 3 - Intelligence

| Extension | Purpose |
| --- | --- |
| TinyML (Edge Impulse) | On-device anomaly detection |
| Crop health classification | Camera-based disease detection (future) |
| Validated irrigation model | Requires real field data first |

The current predictive irrigation endpoint uses a transparent baseline, not a
trained model, because no real field dataset exists. A Random Forest demo on
synthetic data is provided only to show the pipeline; its metrics are not
agronomic evidence.

## Phase 4 - Scale and deployment

| Extension | Purpose |
| --- | --- |
| Multi-zone irrigation | Several valves/zones with one backend |
| Solar power | Off-grid deployment (proper MPPT controller, not TP4056 alone) |
| OTA firmware updates | Field maintenance without USB |
| User authentication | Protect the API and dashboards |

## Data collection before advanced ML

1. Deploy the platform in real soil.
2. Log at least several weeks per crop/season.
3. Label irrigation events and outcomes.
4. Validate any model on held-out real data with MAE/RMSE/R2 or
   precision/recall/F1 before presenting confidence to users.
