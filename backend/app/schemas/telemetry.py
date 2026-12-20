from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class TelemetryPayload(BaseModel):
    """Telemetry published by the ESP32 on farm/<device>/telemetry.

    Sensor fields are optional: a disconnected sensor is reported as null
    together with an entry in `faults`.
    """

    model_config = ConfigDict(extra="ignore")

    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    temperature: float | None = Field(default=None, ge=-40, le=85)
    humidity: float | None = Field(default=None, ge=0, le=100)
    soil_moisture: float | None = Field(default=None, ge=0, le=100)
    light_intensity: float | None = Field(default=None, ge=0, le=200_000)
    tank_level: float | None = Field(default=None, ge=0, le=100)
    timestamp: datetime | None = None
    firmware_version: str | None = Field(default=None, max_length=32)
    uptime_ms: int | None = Field(default=None, ge=0)
    faults: list[str] = Field(default_factory=list)

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        return _as_utc(value)


class DeviceStatusPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    online: bool = True
    ip_address: str | None = Field(default=None, max_length=64)
    rssi: int | None = Field(default=None, ge=-150, le=0)
    firmware_version: str | None = Field(default=None, max_length=32)
    uptime_ms: int | None = Field(default=None, ge=0)
    timestamp: datetime | None = None

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        return _as_utc(value)


class ActuatorAckPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    device_id: str = Field(min_length=1, max_length=64)
    command_id: str = Field(min_length=1, max_length=64)
    actuator: str = Field(min_length=1, max_length=32)
    state: str = Field(min_length=1, max_length=32)
    status: Literal["ack", "rejected", "error"] = "ack"
    reason: str | None = Field(default=None, max_length=255)
    timestamp: datetime | None = None

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        return _as_utc(value)


class DeviceAlertPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    device_id: str = Field(min_length=1, max_length=64)
    severity: Literal["info", "warning", "critical"] = "warning"
    code: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=500)
    timestamp: datetime | None = None

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        return _as_utc(value)
