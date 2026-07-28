"""BBC news RSS feed integration."""

import feedparser

from app.cache_store import cached_or_fetch

UK_FEED = "http://feeds.bbci.co.uk/news/rss.xml"
WORLD_FEED = "http://feeds.bbci.co.uk/news/world/rss.xml"
CACHE_KEY = "bbc_news"


def _extract_thumbnail(entry: dict) -> str | None:
    thumbnails = entry.get("media_thumbnail") or []
    if thumbnails:
        return thumbnails[0].get("url")

    media_content = entry.get("media_content") or []
    for item in media_content:
        if item.get("medium") == "image" and item.get("url"):
            return item["url"]

    return None


def _parse_feed(url: str, category: str, limit: int = 6) -> list[dict]:
    feed = feedparser.parse(url)
    items = []

    for entry in feed.entries[:limit]:
        items.append(
            {
                "title": entry.get("title", "Untitled"),
                "link": entry.get("link", ""),
                "published": entry.get("published", ""),
                "thumbnail": _extract_thumbnail(entry),
                "category": category,
            }
        )
    return items


def fetch_news() -> dict:
    return {"uk": _parse_feed(UK_FEED, "UK"), "world": _parse_feed(WORLD_FEED, "World")}


def refresh_news() -> dict:
    return cached_or_fetch(CACHE_KEY, fetch_news, force=True)


def get_news(*, force_refresh: bool = False) -> dict:
    return cached_or_fetch(CACHE_KEY, fetch_news, force=force_refresh)
