from typing import Literal

from pydantic import BaseModel, Field


class ActuatorControlRequest(BaseModel):
    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    actuator: Literal["pump", "fan", "grow_light"]
    action: Literal["on", "off"]
    reason: str | None = Field(default=None, max_length=200)
    # The device only accepts actuator commands in manual mode, so the API
    # switches it to manual first unless explicitly disabled.
    switch_to_manual: bool = True


class CommandResponse(BaseModel):
    command_id: str
    published: bool
    topic: str
    detail: str
