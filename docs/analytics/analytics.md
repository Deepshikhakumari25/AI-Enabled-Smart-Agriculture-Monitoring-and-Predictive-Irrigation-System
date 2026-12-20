# Analytics

## Data provenance

| Data | Source | Use |
| --- | --- | --- |
| Simulated | Wokwi / simulator bridge | Demo and integration tests |
| Synthetic | `analytics/training/train_random_forest.py` | ML pipeline demo only |
| Measured field data | Real sensors | Not available |

Every metric is reported with its data source. No model is trained on
fabricated "real farm" data.

## Baseline predictive irrigation (implemented)

`backend/app/analytics/predictor.py`:

1. Take the last 100 valid soil-moisture readings.
2. Compute the median of all pairwise slopes (robust to pump refill jumps).
3. Decline `%`/h = `-slope`; reject non-declining or implausible (> 25 %/h) windows.
4. `hours_until_irrigation = (current - soil_on) / decline`.
5. `deficit = max(0, target - current)`.
6. `pump_seconds = min(deficit x seconds_per_percent, max_runtime)`.
7. `estimated_liters = flow_lpm / 60 x pump_seconds`.
8. Report OLS R2 of the window as a fit-quality indicator (not a confidence score).

Assumptions are returned with every prediction. The `seconds_per_percent`
constant is a calibration parameter, not a measured soil-water relationship.

## Random Forest demo (optional, synthetic)

`analytics/training/train_random_forest.py` trains a RandomForestRegressor on
a synthetic dataset generated from a transparent formula. Metrics (MAE, RMSE,
R2) describe the synthetic generator only. On this development machine the
script could not be executed because the Application Control policy blocks
scikit-learn's native extension; the script remains runnable on a normal
machine.

## Why no confidence score

A confidence value must be calibrated against real outcomes. With synthetic
data and a heuristic baseline there is nothing meaningful to calibrate, so the
API reports the trend fit (R2) and the assumptions instead.
