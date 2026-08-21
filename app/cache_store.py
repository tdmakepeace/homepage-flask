"""JSON payload cache helpers backed by SQLite ``cache_entries``."""

import json
from typing import Callable

from app.db import delete_cache_entry, get_cache_entry, set_cache_entry


def read_cache(key: str) -> tuple[dict | None, str | None]:
    entry = get_cache_entry(key)
    if not entry or not entry.get("payload"):
        return None, None
    try:
        data = json.loads(entry["payload"])
    except (TypeError, json.JSONDecodeError):
        return None, None
    if not isinstance(data, dict):
        return None, None
    return data, entry.get("fetched_at")


def write_cache(key: str, data: dict) -> dict:
    payload = dict(data)
    fetched_at = set_cache_entry(key, json.dumps(payload))
    payload["fetched_at"] = fetched_at
    payload["cached"] = False
    return payload


def clear_cache(key: str) -> bool:
    return delete_cache_entry(key)


def cached_or_fetch(
    key: str,
    fetcher: Callable[[], dict],
    *,
    force: bool = False,
) -> dict:
    """Return cached JSON, or call ``fetcher`` and store the result."""
    if not force:
        data, fetched_at = read_cache(key)
        if data is not None:
            data["fetched_at"] = fetched_at
            data["cached"] = True
            return data

    fresh = fetcher()
    if not isinstance(fresh, dict):
        raise TypeError("cache fetcher must return a dict")
    return write_cache(key, fresh)
