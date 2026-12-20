import asyncio
import logging

from app.config import get_settings
from app.services.ingestion import mark_offline_devices

logger = logging.getLogger(__name__)


async def offline_device_watchdog() -> None:
    """Periodically mark devices without telemetry as offline."""
    settings = get_settings()
    interval = max(10, settings.device_offline_after_seconds // 2)
    while True:
        await asyncio.sleep(interval)
        try:
            marked = await asyncio.to_thread(
                mark_offline_devices, settings.device_offline_after_seconds
            )
            if marked:
                logger.info("marked %s device(s) offline", marked)
        except Exception:  # noqa: BLE001 - watchdog must survive transient DB errors
            logger.exception("device offline watchdog failed")
