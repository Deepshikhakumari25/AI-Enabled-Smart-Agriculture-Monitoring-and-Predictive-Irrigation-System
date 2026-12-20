import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database.init import init_database
from app.database.session import session_scope
from app.logging_config import configure_logging
from app.mqtt.service import MqttService
from app.routes import api_router
from app.routes.health import router as health_router
from app.services.device_watchdog import offline_device_watchdog
from app.services.ingestion import handle_mqtt_message

logger = logging.getLogger(__name__)


def _mqtt_handler(topic: str, payload: dict) -> None:
    with session_scope() as db:
        handled = handle_mqtt_message(topic, payload, db)
        if not handled:
            logger.warning("MQTT message not handled: %s", topic)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    init_database()

    mqtt_service = MqttService(settings, handler=_mqtt_handler)
    app.state.mqtt_service = mqtt_service
    mqtt_service.start()

    watchdog = asyncio.create_task(offline_device_watchdog())
    logger.info(
        "%s %s started environment=%s", settings.app_name, settings.app_version, settings.environment
    )
    try:
        yield
    finally:
        watchdog.cancel()
        try:
            await watchdog
        except asyncio.CancelledError:
            pass
        mqtt_service.stop()
        logger.info("backend stopped")


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "REST API for the AI-Enabled IoT Smart Agriculture Monitoring & "
            "Predictive Irrigation System. Sensor data arrives over MQTT, is "
            "validated and stored in PostgreSQL, and is exposed through the "
            "endpoints documented below."
        ),
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(health_router)
    application.include_router(api_router)

    @application.middleware("http")
    async def request_logging(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "http method=%s path=%s status=%s duration_ms=%.1f request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request_id,
        )
        return response

    @application.exception_handler(Exception)
    async def unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "internal server error"})

    return application


app = create_app()
