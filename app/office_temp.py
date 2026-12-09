"""Office temperature history.

Polls the ESP32 sensor used by ESP32Test/climate and keeps the readings
in the homepage database. Same rules as that app: read
``http://192.168.102.63/temp`` (override with ``ESP_TEMP_URL`` or the
``esp_temp_url`` setting), store a point every five minutes, and drop
anything older than eight days.
"""

import logging
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import db

logger = logging.getLogger(__name__)

DEFAULT_ESP_TEMP_URL = "http://192.168.102.63/temp"
POLL_SECONDS = int(os.environ.get("POLL_SECONDS", "300"))
KEEP_DAYS = 8

_lock = threading.Lock()
_collector_started = False


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def esp_temp_url() -> str:
    configured = db.get_setting("esp_temp_url")
    if configured:
        return configured.strip()
    return os.environ.get("ESP_TEMP_URL", DEFAULT_ESP_TEMP_URL)


def _source_history_path() -> Path:
    override = os.environ.get("OFFICE_TEMP_SOURCE_DB")
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "ESP32Test" / "climate" / "temps.db"


def import_existing_history() -> int:
    """Copy readings already saved by the standalone climate app, once."""
    source = _source_history_path()
    if not source.is_file():
        return 0

    with _lock:
        with db.get_connection() as conn:
            count = conn.execute("SELECT COUNT(*) FROM office_readings").fetchone()[0]
            if count:
                return 0
            uri = source.resolve().as_uri() + "?mode=ro"
            try:
                src = sqlite3.connect(uri, uri=True)
            except sqlite3.Error:
                logger.exception("Could not open climate history at %s", source)
                return 0
            try:
                rows = src.execute(
                    "SELECT recorded_at, temp_c FROM readings ORDER BY recorded_at"
                ).fetchall()
            except sqlite3.Error:
                logger.exception("Could not read climate history at %s", source)
                return 0
            finally:
                src.close()

            if not rows:
                return 0
            conn.executemany(
                "INSERT INTO office_readings (recorded_at, temp_c) VALUES (?, ?)",
                [(row[0], row[1]) for row in rows],
            )
            logger.info("Imported %s office temperature readings from %s", len(rows), source)
            return len(rows)


def save_reading(temp_c: float, recorded_at: datetime) -> None:
    cutoff = (recorded_at - timedelta(days=KEEP_DAYS)).isoformat()
    with _lock:
        with db.get_connection() as conn:
            conn.execute(
                "INSERT INTO office_readings (recorded_at, temp_c) VALUES (?, ?)",
                (recorded_at.isoformat(), temp_c),
            )
            conn.execute("DELETE FROM office_readings WHERE recorded_at < ?", (cutoff,))


def fetch_temp() -> float:
    req = urllib.request.Request(esp_temp_url(), method="GET")
    with urllib.request.urlopen(req, timeout=5) as response:
        return float(response.read().decode().strip())


def poll_once() -> dict:
    temp_c = fetch_temp()
    recorded_at = utcnow()
    save_reading(temp_c, recorded_at)
    logger.info("Saved office temp %.1f C at %s", temp_c, recorded_at.isoformat())
    return {"recordedAt": recorded_at.isoformat(), "tempC": temp_c}


def latest_reading() -> dict | None:
    with _lock:
        with db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT recorded_at, temp_c
                FROM office_readings
                ORDER BY recorded_at DESC
                LIMIT 1
                """
            ).fetchone()
    if row is None:
        return None
    return {"recordedAt": row["recorded_at"], "tempC": row["temp_c"]}


def history(hours: int) -> list[dict]:
    since = (utcnow() - timedelta(hours=hours)).isoformat()
    with _lock:
        with db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT recorded_at, temp_c
                FROM office_readings
                WHERE recorded_at >= ?
                ORDER BY recorded_at
                """,
                (since,),
            ).fetchall()
    return [{"t": row["recorded_at"], "tempC": row["temp_c"]} for row in rows]


def snapshot() -> dict:
    return {
        "ok": True,
        "latest": latest_reading(),
        "day": history(24),
        "week": history(24 * 7),
        "pollSeconds": POLL_SECONDS,
        "keepDays": KEEP_DAYS,
    }


def collector_loop() -> None:
    while True:
        try:
            poll_once()
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            logger.warning("Office temp poll failed: %s", exc)
        time.sleep(POLL_SECONDS)


def serving_process() -> bool:
    """Skip the Flask debug-reloader parent so only the serving process polls."""
    if os.environ.get("HOMEPAGE_DEBUG") == "1":
        return os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    return True


def start_collector() -> None:
    global _collector_started
    if not serving_process() or _collector_started:
        return
    _collector_started = True
    imported = import_existing_history()
    if imported:
        logger.info("Office temperature history ready (%s imported readings)", imported)
    thread = threading.Thread(target=collector_loop, name="office-temp-collector", daemon=True)
    thread.start()
    logger.info(
        "Office temperature collector started: %s every %ss",
        esp_temp_url(),
        POLL_SECONDS,
    )
