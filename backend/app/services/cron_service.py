import asyncio
import logging
from typing import Any, Dict, Optional

from app.core.config import settings
from app.services.storage_service import storage_service

logger = logging.getLogger("cron_service")

# Background task reference
_cron_task: Optional[asyncio.Task] = None


def execute_db_ping() -> Dict[str, Any]:
    """Execute the database ping hit synchronously via storage_service."""
    logger.info("Executing scheduled DB keep-alive ping...")
    result = storage_service.ping()
    if result.get("status") == "healthy":
        logger.info(
            "DB ping successful | backend: %s | latency: %sms",
            result.get("backend"),
            result.get("latency_ms"),
        )
    else:
        logger.error(
            "DB ping failed | error: %s",
            result.get("error"),
        )
    return result


async def _daily_cron_loop() -> None:
    """Async background worker that hits the database once daily (every 24h)."""
    try:
        interval_seconds = max(60, settings.DB_PING_INTERVAL_SECONDS)
        logger.info(
            "Starting daily DB ping cron worker with interval: %ds", interval_seconds
        )
        # Initial ping upon startup with small delay to let connections settle
        await asyncio.sleep(2)
        execute_db_ping()

        while True:
            await asyncio.sleep(interval_seconds)
            execute_db_ping()
    except asyncio.CancelledError:
        logger.info("Daily DB ping cron worker cancelled.")
    except Exception as exc:
        logger.error("Unexpected error in DB ping cron loop: %s", exc)


def start_cron_scheduler() -> Optional[asyncio.Task]:
    """Start the background cron worker if enabled in settings."""
    global _cron_task
    if not settings.ENABLE_INTERNAL_CRON:
        logger.info("Internal cron worker is disabled by configuration.")
        return None

    if _cron_task is None or _cron_task.done():
        _cron_task = asyncio.create_task(_daily_cron_loop())
        logger.info("Daily DB ping cron task spawned.")
    return _cron_task


async def stop_cron_scheduler() -> None:
    """Gracefully cancel and await termination of the cron task."""
    global _cron_task
    if _cron_task and not _cron_task.done():
        _cron_task.cancel()
        try:
            await _cron_task
        except (asyncio.CancelledError, Exception):
            pass
        logger.info("Daily DB ping cron task stopped.")
    _cron_task = None
