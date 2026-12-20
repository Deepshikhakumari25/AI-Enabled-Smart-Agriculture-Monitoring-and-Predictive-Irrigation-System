from datetime import datetime, timedelta, timezone

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analytics.predictor import ASSUMPTIONS, predict
from app.models import Alert, IrrigationHistory, SensorReading
from app.schemas.analytics import AnalyticsSummary, IrrigationPrediction
from app.services.automation_service import get_or_create_config
from app.utils.time import ensure_utc

METRICS = ("temperature", "humidity", "soil_moisture", "light_intensity", "tank_level")


def _stats(values: list[float | None]) -> tuple[float | None, ...]:
    valid = [float(v) for v in values if v is not None]
    if not valid:
        return None, None, None
    array = np.array(valid)
    return (
        round(float(np.mean(array)), 2),
        round(float(np.min(array)), 2),
        round(float(np.max(array)), 2),
    )


def summary(db: Session, device_id: str | None = None, hours: int = 24) -> AnalyticsSummary:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    stmt = (
        select(SensorReading)
        .where(SensorReading.received_at >= since)
        .order_by(SensorReading.received_at.desc())
    )
    if device_id:
        stmt = stmt.where(SensorReading.device_id == device_id)
    readings = db.scalars(stmt).all()

    averages: dict[str, float | None] = {}
    minimums: dict[str, float | None] = {}
    maximums: dict[str, float | None] = {}
    for metric in METRICS:
        avg, low, high = _stats([getattr(reading, metric) for reading in readings])
        averages[metric] = avg
        minimums[metric] = low
        maximums[metric] = high

    history_stmt = select(IrrigationHistory).where(IrrigationHistory.started_at >= since)
    if device_id:
        history_stmt = history_stmt.where(IrrigationHistory.device_id == device_id)
    histories = db.scalars(history_stmt).all()
    pump_seconds = round(sum(max(0.0, h.duration_seconds or 0.0) for h in histories), 1)

    alert_stmt = select(func.count()).select_from(Alert).where(Alert.resolved.is_(False))
    if device_id:
        alert_stmt = alert_stmt.where(Alert.device_id == device_id)
    active_alerts = int(db.scalar(alert_stmt) or 0)

    config = get_or_create_config(db)
    estimated_water = round(config.pump_flow_lpm / 60.0 * pump_seconds, 3)

    return AnalyticsSummary(
        device_id=device_id,
        window_hours=hours,
        reading_count=len(readings),
        latest_reading_at=ensure_utc(readings[0].received_at) if readings else None,
        averages=averages,
        minimums=minimums,
        maximums=maximums,
        pump_runtime_seconds=pump_seconds,
        estimated_water_liters=estimated_water,
        active_alerts=active_alerts,
        generated_at=datetime.now(timezone.utc),
    )


def irrigation_prediction(db: Session, device_id: str) -> IrrigationPrediction:
    config = get_or_create_config(db)
    rows = db.scalars(
        select(SensorReading)
        .where(
            SensorReading.device_id == device_id,
            SensorReading.soil_moisture.is_not(None),
        )
        .order_by(SensorReading.received_at.desc())
        .limit(100)
    ).all()
    samples = [
        (ensure_utc(row.received_at), float(row.soil_moisture))
        for row in reversed(rows)
        if row.soil_moisture is not None and ensure_utc(row.received_at) is not None
    ]
    result = predict(
        samples=samples,
        soil_on_threshold=config.soil_on_threshold,
        target_moisture=config.soil_off_threshold,
        pump_flow_lpm=config.pump_flow_lpm,
        seconds_per_percent=config.irrigation_seconds_per_percent,
        max_pump_seconds=float(config.pump_max_runtime_seconds),
    )
    return IrrigationPrediction(
        device_id=device_id,
        available=result.available,
        reason=result.reason,
        data_points=result.data_points,
        current_soil_moisture=(
            round(result.current_soil_moisture, 2)
            if result.current_soil_moisture is not None
            else None
        ),
        soil_on_threshold=config.soil_on_threshold,
        target_moisture=config.soil_off_threshold,
        decline_rate_pct_per_hour=(
            round(result.decline_rate_pct_per_hour, 3)
            if result.decline_rate_pct_per_hour is not None
            else None
        ),
        hours_until_irrigation=(
            round(result.hours_until_irrigation, 2)
            if result.hours_until_irrigation is not None
            else None
        ),
        recommended_pump_seconds=(
            round(result.recommended_pump_seconds, 1)
            if result.recommended_pump_seconds is not None
            else None
        ),
        estimated_water_liters=(
            round(result.estimated_water_liters, 3)
            if result.estimated_water_liters is not None
            else None
        ),
        trend_r2=round(result.trend_r2, 3) if result.trend_r2 is not None else None,
        assumptions=ASSUMPTIONS,
        generated_at=datetime.now(timezone.utc),
    )
