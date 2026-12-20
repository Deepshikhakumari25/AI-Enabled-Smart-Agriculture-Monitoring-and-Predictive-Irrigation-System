"""Baseline irrigation prediction.

Method: a robust median of pairwise slopes over the recent soil-moisture
series gives the decline rate; a simple water-balance estimate then proposes a
pump duration. This is a transparent baseline heuristic, not a trained or
validated crop model, so no confidence score is reported. All outputs are
estimates with explicit assumptions.

Irrigation refill events create upward jumps in the series. The median slope
is resilient to a minority of such jumps, and implausibly steep declines are
rejected instead of being reported as a prediction.
"""

from dataclasses import dataclass
from datetime import datetime

import numpy as np

MAX_PLAUSIBLE_DECLINE_PCT_PER_HOUR = 25.0
MIN_SPAN_MINUTES = 1.0


@dataclass(frozen=True)
class PredictionResult:
    available: bool
    reason: str | None
    data_points: int
    current_soil_moisture: float | None
    decline_rate_pct_per_hour: float | None
    hours_until_irrigation: float | None
    recommended_pump_seconds: float | None
    estimated_water_liters: float | None
    trend_r2: float | None


ASSUMPTIONS = [
    "Decline rate is a robust median pairwise slope of recent soil-moisture readings.",
    "Pump duration uses a configurable seconds-per-percent calibration, not a measured soil water balance.",
    "Estimated water = flow rate (L/min) x pump runtime; it is not a measured volume.",
    "No crop, evapotranspiration, rainfall or soil-type model is applied.",
    "Irrigation refill jumps can bias the window; the median slope only limits their influence.",
]


def _unavailable(reason: str, points: int, current: float | None = None,
                 decline: float | None = None, r2: float | None = None) -> PredictionResult:
    return PredictionResult(
        available=False,
        reason=reason,
        data_points=points,
        current_soil_moisture=current,
        decline_rate_pct_per_hour=decline,
        hours_until_irrigation=None,
        recommended_pump_seconds=None,
        estimated_water_liters=None,
        trend_r2=r2,
    )


def _r2(hours: np.ndarray, values: np.ndarray) -> float | None:
    slope, intercept = np.polyfit(hours, values, 1)
    fitted = slope * hours + intercept
    ss_res = float(np.sum((values - fitted) ** 2))
    ss_tot = float(np.sum((values - values.mean()) ** 2))
    if ss_tot == 0:
        return None
    return max(0.0, 1.0 - ss_res / ss_tot)


def predict(
    samples: list[tuple[datetime, float]],
    soil_on_threshold: float,
    target_moisture: float,
    pump_flow_lpm: float,
    seconds_per_percent: float,
    max_pump_seconds: float,
) -> PredictionResult:
    valid = [(ts, value) for ts, value in samples if value is not None and 0 <= value <= 100]
    if len(valid) < 5:
        return _unavailable("at least 5 valid soil-moisture readings are required", len(valid))

    valid.sort(key=lambda item: item[0])
    first_ts = valid[0][0]
    hours = np.array([(ts - first_ts).total_seconds() / 3600.0 for ts, _ in valid])
    values = np.array([value for _, value in valid], dtype=float)

    if (hours[-1] - hours[0]) * 60.0 < MIN_SPAN_MINUTES:
        return _unavailable("soil-moisture samples span less than one minute", len(valid))

    r2 = _r2(hours, values)

    # Robust slope: median of all pairwise slopes (Theil-Sen style).
    pairwise: list[float] = []
    for i in range(len(hours) - 1):
        dx = hours[i + 1 :] - hours[i]
        dy = values[i + 1 :] - values[i]
        mask = dx > 0
        pairwise.extend((dy[mask] / dx[mask]).tolist())
    slope = float(np.median(pairwise)) if pairwise else 0.0

    current = float(values[-1])
    decline = float(-slope)
    if decline <= 0.01:
        return _unavailable(
            "soil moisture is not declining in the recent window", len(valid), current, 0.0, r2
        )
    if decline > MAX_PLAUSIBLE_DECLINE_PCT_PER_HOUR:
        return _unavailable(
            "decline rate is implausibly high - sensor noise or active irrigation "
            "may dominate the window",
            len(valid),
            current,
            round(decline, 3),
            r2,
        )

    hours_until = max(0.0, (current - soil_on_threshold) / decline)
    deficit = max(0.0, target_moisture - current)
    pump_seconds = min(deficit * seconds_per_percent, max_pump_seconds)
    liters = pump_flow_lpm / 60.0 * pump_seconds

    return PredictionResult(
        available=True,
        reason=None,
        data_points=len(valid),
        current_soil_moisture=current,
        decline_rate_pct_per_hour=decline,
        hours_until_irrigation=hours_until,
        recommended_pump_seconds=pump_seconds,
        estimated_water_liters=liters,
        trend_r2=r2,
    )
