from datetime import datetime

from pydantic import BaseModel, Field


class AnalyticsSummary(BaseModel):
    device_id: str | None
    window_hours: int
    reading_count: int
    latest_reading_at: datetime | None
    averages: dict[str, float | None]
    minimums: dict[str, float | None]
    maximums: dict[str, float | None]
    pump_runtime_seconds: float
    estimated_water_liters: float
    active_alerts: int
    generated_at: datetime


class IrrigationPrediction(BaseModel):
    device_id: str
    available: bool
    reason: str | None = None
    method: str = "baseline_robust_trend"
    data_points: int = 0
    current_soil_moisture: float | None = None
    soil_on_threshold: float | None = None
    target_moisture: float | None = None
    decline_rate_pct_per_hour: float | None = None
    hours_until_irrigation: float | None = None
    recommended_pump_seconds: float | None = None
    estimated_water_liters: float | None = None
    trend_r2: float | None = None
    assumptions: list[str] = Field(default_factory=list)
    generated_at: datetime
