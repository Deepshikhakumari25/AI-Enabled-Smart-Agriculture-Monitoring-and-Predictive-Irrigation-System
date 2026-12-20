from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AutomationConfigUpdate(BaseModel):
    mode: Literal["auto", "manual"] | None = None
    emergency_stop: bool | None = None
    soil_on_threshold: float | None = Field(default=None, ge=0, le=100)
    soil_off_threshold: float | None = Field(default=None, ge=0, le=100)
    temperature_on_threshold: float | None = Field(default=None, ge=-40, le=85)
    temperature_off_threshold: float | None = Field(default=None, ge=-40, le=85)
    light_on_threshold: float | None = Field(default=None, ge=0, le=200_000)
    light_off_threshold: float | None = Field(default=None, ge=0, le=200_000)
    pump_max_runtime_seconds: int | None = Field(default=None, ge=10, le=3600)
    pump_cooldown_seconds: int | None = Field(default=None, ge=0, le=3600)
    tank_min_level_percent: float | None = Field(default=None, ge=0, le=100)
    pump_flow_lpm: float | None = Field(default=None, gt=0, le=100)
    irrigation_seconds_per_percent: float | None = Field(default=None, gt=0, le=600)

    @model_validator(mode="after")
    def validate_pairs(self) -> "AutomationConfigUpdate":
        if (
            self.soil_on_threshold is not None
            and self.soil_off_threshold is not None
            and self.soil_on_threshold >= self.soil_off_threshold
        ):
            raise ValueError("soil_on_threshold must be lower than soil_off_threshold")
        if (
            self.temperature_off_threshold is not None
            and self.temperature_on_threshold is not None
            and self.temperature_off_threshold >= self.temperature_on_threshold
        ):
            raise ValueError("temperature_off_threshold must be lower than temperature_on_threshold")
        if (
            self.light_on_threshold is not None
            and self.light_off_threshold is not None
            and self.light_on_threshold >= self.light_off_threshold
        ):
            raise ValueError("light_on_threshold must be lower than light_off_threshold")
        return self


class AutomationConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mode: str
    emergency_stop: bool
    soil_on_threshold: float
    soil_off_threshold: float
    temperature_on_threshold: float
    temperature_off_threshold: float
    light_on_threshold: float
    light_off_threshold: float
    pump_max_runtime_seconds: int
    pump_cooldown_seconds: int
    tank_min_level_percent: float
    pump_flow_lpm: float
    irrigation_seconds_per_percent: float
    updated_at: datetime


class AutomationConfigUpdateResponse(BaseModel):
    config: AutomationConfigOut
    device_sync: Literal["sent", "unavailable", "not_required"]
    command_ids: list[str]
