from app.schemas.analytics import AnalyticsSummary, IrrigationPrediction
from app.schemas.automation import AutomationConfigOut, AutomationConfigUpdate
from app.schemas.control import ActuatorControlRequest, CommandResponse
from app.schemas.responses import (
    ActuatorStateOut,
    AlertCreate,
    AlertOut,
    DeviceOut,
    HealthOut,
    SensorLatestOut,
    SensorReadingOut,
)
from app.schemas.telemetry import (
    ActuatorAckPayload,
    DeviceAlertPayload,
    DeviceStatusPayload,
    TelemetryPayload,
)

__all__ = [
    "ActuatorAckPayload",
    "ActuatorControlRequest",
    "ActuatorStateOut",
    "AlertCreate",
    "AlertOut",
    "AnalyticsSummary",
    "AutomationConfigOut",
    "AutomationConfigUpdate",
    "CommandResponse",
    "DeviceAlertPayload",
    "DeviceOut",
    "DeviceStatusPayload",
    "HealthOut",
    "IrrigationPrediction",
    "SensorLatestOut",
    "SensorReadingOut",
    "TelemetryPayload",
]
