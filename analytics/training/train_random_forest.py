"""Random-Forest demo on SYNTHETIC data.

This script exists to demonstrate the ML pipeline (features -> model ->
metrics -> artifact). It is NOT a validated agronomic model:

* The dataset is generated from a hand-written formula plus noise.
* No real farm data is used.
* Metrics therefore describe how well the model reconstructs the synthetic
  generator, not real irrigation performance.

Run:
    python analytics/training/train_random_forest.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
METRICS_DIR = ROOT / "predictions"
RANDOM_STATE = 42


def make_synthetic_dataset(n_samples: int = 3000, seed: int = RANDOM_STATE) -> pd.DataFrame:
    """Create a synthetic sensor table. Clearly not measured field data."""
    rng = np.random.default_rng(seed)
    soil = rng.uniform(5, 90, n_samples)
    temperature = np.clip(rng.normal(28, 6, n_samples), 5, 45)
    humidity = np.clip(rng.normal(60, 15, n_samples), 10, 100)
    light = np.clip(rng.gamma(2.0, 300.0, n_samples), 0, 3000)

    # Transparent synthetic relationship + noise (not agronomy).
    evaporative = 0.8 * temperature + 0.02 * light / 10 - 0.15 * humidity
    target = np.clip((65 - soil) * 30 + evaporative * 5 + rng.normal(0, 20, n_samples), 0, 300)

    return pd.DataFrame(
        {
            "soil_moisture": soil,
            "temperature": temperature,
            "humidity": humidity,
            "light_intensity": light,
            "target_pump_seconds": target,
        }
    )


def main() -> None:
    print("=" * 68)
    print(" SYNTHETIC DATA ONLY - this model is not a validated crop model")
    print("=" * 68)

    frame = make_synthetic_dataset()
    features = ["soil_moisture", "temperature", "humidity", "light_intensity"]
    x_train, x_test, y_train, y_test = train_test_split(
        frame[features], frame["target_pump_seconds"], test_size=0.2, random_state=RANDOM_STATE
    )

    model = RandomForestRegressor(
        n_estimators=120,
        max_depth=10,
        min_samples_leaf=3,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)

    metrics = {
        "data_source": "synthetic",
        "note": "Metrics describe the synthetic generator only; not field performance.",
        "generated_on": date.today().isoformat(),
        "samples": int(len(frame)),
        "train_samples": int(len(x_train)),
        "test_samples": int(len(x_test)),
        "features": features,
        "target": "target_pump_seconds",
        "model": "RandomForestRegressor(n_estimators=120, max_depth=10)",
        "mae": round(float(mean_absolute_error(y_test, predictions)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, predictions))), 3),
        "r2": round(float(r2_score(y_test, predictions)), 3),
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODELS_DIR / "synthetic_irrigation_rf.joblib")
    (METRICS_DIR / "synthetic_training_metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )

    print(json.dumps(metrics, indent=2))
    print("\nSaved model   : analytics/models/synthetic_irrigation_rf.joblib")
    print("Saved metrics : analytics/predictions/synthetic_training_metrics.json")


if __name__ == "__main__":
    main()
