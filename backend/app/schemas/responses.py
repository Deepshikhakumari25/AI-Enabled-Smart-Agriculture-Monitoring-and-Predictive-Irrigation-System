from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SensorReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: str
    temperature: float | None
    humidity: float | None
    soil_moisture: float | None
    light_intensity: float | None
    tank_level: float | None
    faults: list[str] = []
    device_timestamp: datetime | None
    received_at: datetime


class SensorLatestOut(BaseModel):
    device_id: str
    reading: SensorReadingOut | None


class DeviceOut(BaseModel):
    device_id: str
    online: bool
    last_seen: datetime | None
    firmware_version: str | None
    ip_address: str | None
    rssi: int | None


class ActuatorStateOut(BaseModel):
    device_id: str
    actuator: str
    state: str
    status: str
    source: str
    command_id: str | None
    occurred_at: datetime


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: str
    severity: str
    code: str
    message: str
    resolved: bool
    created_at: datetime
    resolved_at: datetime | None


class AlertCreate(BaseModel):
    device_id: str = Field(min_length=1, max_length=64)
    severity: str = Field(default="warning", pattern="^(info|warning|critical)$")
    code: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=500)


class HealthOut(BaseModel):
    status: str
    version: str
    database: str
    mqtt: str
    timestamp: datetime
