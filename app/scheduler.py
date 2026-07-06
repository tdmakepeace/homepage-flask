"""Background scheduler for daily history refresh."""

import logging
import os

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app import db
from app.history import history_cache_is_current, refresh_today, today_event_date

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _run_history_refresh() -> None:
    try:
        count = refresh_today()
        logger.info("History refresh completed: %s events cached", count)
    except Exception:
        logger.exception("History refresh failed")


def ensure_today_history() -> None:
    if not history_cache_is_current() or not db.history_exists_for_date(today_event_date()):
        _run_history_refresh()


def start_scheduler() -> None:
    global _scheduler

    if os.environ.get("DISABLE_SCHEDULER") == "1":
        return

    if _scheduler is not None:
        return

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        _run_history_refresh,
        trigger=CronTrigger(hour=7, minute=0),
        id="history_refresh",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler started: history refresh at 07:00 daily")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
