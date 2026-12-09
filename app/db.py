"""SQLite database helpers and schema management."""

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_DIR = Path(os.environ.get("DB_DIR", Path(__file__).resolve().parent.parent / "db"))
DB_PATH = DB_DIR / "homepage.db"


def get_connection() -> sqlite3.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                url TEXT NOT NULL,
                position INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS locations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                is_default INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS history_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_date TEXT NOT NULL,
                year INTEGER NOT NULL,
                text TEXT NOT NULL,
                link TEXT,
                region TEXT NOT NULL DEFAULT 'world',
                fetched_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS timezone_clocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                timezone TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                position INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS stocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                position INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cache_entries (
                key TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                fetched_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS office_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recorded_at TEXT NOT NULL,
                temp_c REAL NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_office_readings_recorded_at
                ON office_readings (recorded_at);
            """
        )

        _ensure_history_region_column(conn)

        location_count = conn.execute("SELECT COUNT(*) FROM locations").fetchone()[0]
        if location_count == 0:
            conn.execute(
                """
                INSERT INTO locations (name, latitude, longitude, is_default)
                VALUES (?, ?, ?, 1)
                """,
                ("Epsom, Surrey", 51.336, -0.267),
            )

        conn.commit()


def _ensure_history_region_column(conn: sqlite3.Connection) -> None:
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(history_events)").fetchall()
    }
    if "region" not in columns:
        conn.execute(
            "ALTER TABLE history_events ADD COLUMN region TEXT NOT NULL DEFAULT 'world'"
        )


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_default_location() -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, latitude, longitude FROM locations WHERE is_default = 1 LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


def set_default_location(name: str, latitude: float, longitude: float) -> dict:
    with get_connection() as conn:
        conn.execute("UPDATE locations SET is_default = 0")
        existing = conn.execute(
            "SELECT id FROM locations WHERE name = ? AND latitude = ? AND longitude = ?",
            (name, latitude, longitude),
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE locations SET is_default = 1 WHERE id = ?",
                (existing["id"],),
            )
            location_id = existing["id"]
        else:
            cursor = conn.execute(
                """
                INSERT INTO locations (name, latitude, longitude, is_default)
                VALUES (?, ?, ?, 1)
                """,
                (name, latitude, longitude),
            )
            location_id = cursor.lastrowid

        conn.commit()
        row = conn.execute(
            "SELECT id, name, latitude, longitude FROM locations WHERE id = ?",
            (location_id,),
        ).fetchone()
        return dict(row)


def get_links() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, title, url, position, created_at FROM links ORDER BY position, id"
        ).fetchall()
        return [dict(row) for row in rows]


def add_link(title: str, url: str) -> dict:
    with get_connection() as conn:
        position = conn.execute("SELECT COALESCE(MAX(position), 0) + 1 FROM links").fetchone()[0]
        created_at = utc_now_iso()
        cursor = conn.execute(
            "INSERT INTO links (title, url, position, created_at) VALUES (?, ?, ?, ?)",
            (title, url, position, created_at),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, title, url, position, created_at FROM links WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def delete_link(link_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM links WHERE id = ?", (link_id,))
        conn.commit()
        return cursor.rowcount > 0


MAX_TIMEZONE_CLOCKS = 5


def get_timezone_clocks() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, name, timezone, latitude, longitude, position, created_at
            FROM timezone_clocks
            ORDER BY position, id
            """
        ).fetchall()
        return [dict(row) for row in rows]


def add_timezone_clock(
    name: str, timezone: str, latitude: float, longitude: float
) -> dict:
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM timezone_clocks").fetchone()[0]
        if count >= MAX_TIMEZONE_CLOCKS:
            raise ValueError(f"Maximum of {MAX_TIMEZONE_CLOCKS} clocks allowed")

        existing = conn.execute(
            "SELECT id FROM timezone_clocks WHERE timezone = ?",
            (timezone,),
        ).fetchone()
        if existing:
            raise ValueError("This timezone is already on your clocks")

        position = conn.execute(
            "SELECT COALESCE(MAX(position), 0) + 1 FROM timezone_clocks"
        ).fetchone()[0]
        created_at = utc_now_iso()
        cursor = conn.execute(
            """
            INSERT INTO timezone_clocks (name, timezone, latitude, longitude, position, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, timezone, latitude, longitude, position, created_at),
        )
        conn.commit()
        row = conn.execute(
            """
            SELECT id, name, timezone, latitude, longitude, position, created_at
            FROM timezone_clocks WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def delete_timezone_clock(clock_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM timezone_clocks WHERE id = ?", (clock_id,))
        conn.commit()
        return cursor.rowcount > 0


MAX_STOCKS = 12


def get_stocks() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, symbol, name, position, created_at FROM stocks ORDER BY position, id"
        ).fetchall()
        return [dict(row) for row in rows]


def add_stock(symbol: str, name: str) -> dict:
    symbol = symbol.strip().upper()
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM stocks").fetchone()[0]
        if count >= MAX_STOCKS:
            raise ValueError(f"Maximum of {MAX_STOCKS} stocks allowed")

        existing = conn.execute(
            "SELECT id FROM stocks WHERE symbol = ?", (symbol,)
        ).fetchone()
        if existing:
            raise ValueError("This symbol is already on your ticker")

        position = conn.execute(
            "SELECT COALESCE(MAX(position), 0) + 1 FROM stocks"
        ).fetchone()[0]
        cursor = conn.execute(
            "INSERT INTO stocks (symbol, name, position, created_at) VALUES (?, ?, ?, ?)",
            (symbol, name.strip(), position, utc_now_iso()),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, symbol, name, position, created_at FROM stocks WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def delete_stock(stock_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM stocks WHERE id = ?", (stock_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_setting(key: str, default: str | None = None) -> str | None:
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        conn.commit()


def get_cache_entry(key: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT key, payload, fetched_at FROM cache_entries WHERE key = ?",
            (key,),
        ).fetchone()
        return dict(row) if row else None


def set_cache_entry(key: str, payload: str) -> str:
    fetched_at = utc_now_iso()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO cache_entries (key, payload, fetched_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                payload = excluded.payload,
                fetched_at = excluded.fetched_at
            """,
            (key, payload, fetched_at),
        )
        conn.commit()
    return fetched_at


def delete_cache_entry(key: str) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM cache_entries WHERE key = ?", (key,))
        conn.commit()
        return cursor.rowcount > 0


def get_history_for_date(event_date: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, event_date, year, text, link, region, fetched_at
            FROM history_events
            WHERE event_date = ?
            ORDER BY CASE region WHEN 'uk' THEN 0 ELSE 1 END, year DESC, id
            """,
            (event_date,),
        ).fetchall()
        return [dict(row) for row in rows]


def history_exists_for_date(event_date: str) -> bool:
    with get_connection() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM history_events WHERE event_date = ?",
            (event_date,),
        ).fetchone()[0]
        return count > 0


def replace_history_events(event_date: str, events: list[dict]) -> int:
    fetched_at = utc_now_iso()
    with get_connection() as conn:
        conn.execute("DELETE FROM history_events WHERE event_date = ?", (event_date,))
        for event in events:
            conn.execute(
                """
                INSERT INTO history_events (event_date, year, text, link, region, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event_date,
                    event["year"],
                    event["text"],
                    event.get("link"),
                    event.get("region", "world"),
                    fetched_at,
                ),
            )
        conn.commit()
        return len(events)
