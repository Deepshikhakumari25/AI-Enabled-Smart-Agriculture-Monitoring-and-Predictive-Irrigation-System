from datetime import datetime, timedelta, timezone

from app.analytics.predictor import predict

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def samples(values: list[float], step_minutes: int = 15):
    return [
        (NOW - timedelta(minutes=step_minutes * (len(values) - i - 1)), value)
        for i, value in enumerate(values)
    ]


def test_prediction_needs_five_points():
    result = predict(samples([50, 49, 48]), 30, 65, 4.0, 30, 300)
    assert result.available is False
    assert result.reason


def test_prediction_flat_series_unavailable():
    result = predict(samples([50, 50, 50, 50, 50, 50]), 30, 65, 4.0, 30, 300)
    assert result.available is False
    assert "not declining" in result.reason


def test_prediction_declining_series():
    values = [60, 58, 56, 54, 52, 50, 48, 46]
    result = predict(samples(values), 30, 65, 4.0, 30, 1000)
    assert result.available is True
    assert result.decline_rate_pct_per_hour > 0
    assert result.hours_until_irrigation is not None
    assert result.hours_until_irrigation > 0
    assert result.recommended_pump_seconds == (65 - result.current_soil_moisture) * 30
    assert result.estimated_water_liters == 4.0 / 60 * result.recommended_pump_seconds
    assert result.trend_r2 is not None


def test_prediction_caps_pump_runtime():
    values = [60, 58, 56, 54, 52, 50]
    result = predict(samples(values), 30, 65, 4.0, 30, max_pump_seconds=120)
    assert result.available is True
    assert result.recommended_pump_seconds == 120


def test_prediction_ignores_invalid_values():
    data = samples([50, 49, 48, 47, 46])
    data.append((NOW, 120.0))  # out of range
    result = predict(data, 30, 65, 4.0, 30, 300)
    assert result.data_points == 5
