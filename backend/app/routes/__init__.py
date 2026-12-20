from fastapi import APIRouter

from app.routes import actuators, alerts, analytics, automation, devices, sensors

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(sensors.router)
api_router.include_router(devices.router)
api_router.include_router(actuators.router)
api_router.include_router(alerts.router)
api_router.include_router(analytics.router)
api_router.include_router(automation.router)

__all__ = ["api_router"]
