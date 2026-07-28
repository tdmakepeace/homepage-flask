"""Photo of the day integrations: Bing and NASA APOD."""

import random

import requests

from app import db
from app.cache_store import cached_or_fetch

BING_BASE = "https://www.bing.com"
BING_ARCHIVE = "https://www.bing.com/HPImageArchive.aspx"
NASA_APOD = "https://api.nasa.gov/planetary/apod"
BING_CACHE_KEY = "bing_photo"
NASA_CACHE_KEY = "nasa_photo"

# Bing exposes roughly the last 8 daily images (idx 0-7).
BING_MAX_IDX = 7

# The NASA API key lives in a plain-text file inside the DB folder so it can be
# edited without touching the code. A default file is created if none exists.
NASA_KEY_FILE = db.DB_DIR / "nasa_api_key.txt"
DEFAULT_NASA_KEY = "DEMO_KEY"


def get_nasa_api_key() -> str:
    """Read the NASA API key from db/nasa_api_key.txt.

    If the file does not exist, it is created with the default ``DEMO_KEY``.
    """
    if not NASA_KEY_FILE.exists():
        NASA_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        NASA_KEY_FILE.write_text(DEFAULT_NASA_KEY, encoding="utf-8")

    key = NASA_KEY_FILE.read_text(encoding="utf-8").strip()
    return key or DEFAULT_NASA_KEY


def fetch_bing_photo(idx: int | None = None) -> dict:
    """Fetch a Bing daily wallpaper. A random recent day is used by default."""
    if idx is None:
        idx = random.randint(0, BING_MAX_IDX)
    idx = max(0, min(BING_MAX_IDX, int(idx)))

    resp = requests.get(
        BING_ARCHIVE,
        params={"format": "js", "idx": idx, "n": 1, "mkt": "en-US"},
        timeout=10,
    )
    resp.raise_for_status()
    images = (resp.json() or {}).get("images") or []
    if not images:
        raise RuntimeError("No Bing image available")

    img = images[0]
    url_base = img.get("urlbase", "")
    # Prefer a sensibly sized image over the full UHD wallpaper.
    url = f"{BING_BASE}{url_base}_1920x1080.jpg" if url_base else f"{BING_BASE}{img.get('url', '')}"

    return {
        "url": url,
        "title": img.get("title") or "Bing Photo of the Day",
        "copyright": img.get("copyright", ""),
        "date": img.get("startdate", ""),
        "link": img.get("copyrightlink") or "",
    }


def fetch_nasa_photo() -> dict:
    """Fetch a random NASA Astronomy Picture of the Day."""
    api_key = get_nasa_api_key()

    resp = requests.get(
        NASA_APOD,
        params={"api_key": api_key, "count": 1, "thumbs": "true"},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, list):
        data = data[0] if data else {}

    media_type = data.get("media_type")
    if media_type == "video":
        image_url = data.get("thumbnail_url") or ""
    else:
        image_url = data.get("url") or data.get("hdurl") or ""

    return {
        "url": image_url,
        "title": data.get("title") or "NASA Astronomy Picture of the Day",
        "copyright": (data.get("copyright") or "").strip(),
        "date": data.get("date", ""),
        "media_type": media_type,
        "link": data.get("hdurl") or data.get("url") or "",
    }


def get_bing_photo(*, force_refresh: bool = False) -> dict:
    return cached_or_fetch(BING_CACHE_KEY, fetch_bing_photo, force=force_refresh)


def refresh_bing_photo() -> dict:
    return get_bing_photo(force_refresh=True)


def get_nasa_photo(*, force_refresh: bool = False) -> dict:
    return cached_or_fetch(NASA_CACHE_KEY, fetch_nasa_photo, force=force_refresh)


def refresh_nasa_photo() -> dict:
    return get_nasa_photo(force_refresh=True)
