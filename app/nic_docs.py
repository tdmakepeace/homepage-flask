"""Google News watches for AMD Pollara / Vulcano NIC and company-wide AMD news."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
import re

import feedparser
import requests

from app.cache_store import cached_or_fetch

WINDOW_DAYS = 14
MAX_ITEMS = 15
GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

_HEADERS = {
    "User-Agent": "HomepageDashboard/1.0 (personal dashboard)",
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}

LOCALES = (
    {"hl": "en-GB", "gl": "GB", "ceid": "GB:en"},
    {"hl": "en-US", "gl": "US", "ceid": "US:en"},
)

NIC_CACHE_KEY = f"nic_docs_{WINDOW_DAYS}d"
AMD_CACHE_KEY = f"amd_news_{WINDOW_DAYS}d"

# Separate queries keep results on-topic; Google News expands unquoted AMD terms.
NIC_SEARCHES = (
    {
        "topic": "Pollara",
        "query": '"AMD Pollara" OR "Pollara 400" OR "Pollara NIC" OR "Pensando Pollara"',
    },
    {
        "topic": "Vulcano",
        "query": '"Vulcano NIC" OR "AMD Vulcano" OR "Pensando Vulcano"',
    },
)

AMD_SEARCHES = (
    {
        "topic": "AMD",
        "query": 'AMD OR "Advanced Micro Devices"',
    },
)

NIC_TOPICS = (
    {"name": "Pollara", "contains": ("pollara",)},
    {"name": "Vulcano", "contains": ("vulcano",)},
)

AMD_TOPICS = (
    {
        "name": "AMD",
        "contains": ("advanced micro devices",),
        "words": ("amd",),
        "exclude": ("macular", "ophthalmol", "retina", "wet amd", "dry amd"),
    },
)


def _window_start() -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)


def _parse_published(entry: dict) -> datetime | None:
    raw = entry.get("published") or entry.get("updated") or ""
    if not raw:
        parsed = entry.get("published_parsed") or entry.get("updated_parsed")
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
            except (TypeError, ValueError):
                return None
        return None

    try:
        dt = parsedate_to_datetime(raw)
    except (TypeError, ValueError, IndexError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _source_name(entry: dict) -> str:
    source = entry.get("source")
    if isinstance(source, dict):
        return (source.get("title") or "").strip()
    if isinstance(source, str):
        return source.strip()
    return ""


def _clean_title(title: str, source: str) -> str:
    title = (title or "Untitled").strip()
    if source and title.endswith(f" - {source}"):
        title = title[: -(len(source) + 3)].rstrip()
    return title or "Untitled"


def _topics_from_text(blob: str, topic_rules: tuple[dict, ...]) -> list[str]:
    lower = blob.lower()
    topics = []
    for rule in topic_rules:
        if any(term in lower for term in rule.get("exclude") or ()):
            continue
        if any(term in lower for term in rule.get("contains") or ()):
            topics.append(rule["name"])
            continue
        if any(re.search(rf"\b{re.escape(word)}\b", lower) for word in rule.get("words") or ()):
            topics.append(rule["name"])
    return topics


def _host_label(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _entry_to_item(entry: dict, topic_rules: tuple[dict, ...]) -> dict | None:
    published = _parse_published(entry)
    if published is None or published < _window_start():
        return None

    source = _source_name(entry)
    title = _clean_title(entry.get("title", ""), source)
    summary = entry.get("summary") or entry.get("description") or ""
    topics = _topics_from_text(" ".join((title, summary, source)), topic_rules)
    if not topics:
        return None

    link = (entry.get("link") or "").strip()
    if not link:
        return None

    return {
        "title": title,
        "link": link,
        "source": source or _host_label(link) or "Google News",
        "published": published.isoformat(),
        "topics": topics,
    }


def _fetch_feed(query: str, locale: dict) -> list[dict]:
    response = requests.get(
        GOOGLE_NEWS_RSS,
        params={"q": f"{query} when:{WINDOW_DAYS}d", **locale},
        headers=_HEADERS,
        timeout=12,
    )
    response.raise_for_status()
    feed = feedparser.parse(response.content)
    return list(feed.entries or [])


def _fetch_watch(searches: tuple[dict, ...], topic_rules: tuple[dict, ...]) -> dict:
    items_by_title: dict[str, dict] = {}
    errors: list[str] = []
    jobs = [(search["query"], locale) for search in searches for locale in LOCALES]

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_fetch_feed, query, locale) for query, locale in jobs]
        for future in as_completed(futures):
            try:
                entries = future.result()
            except Exception as exc:
                errors.append(str(exc))
                continue
            for entry in entries:
                item = _entry_to_item(entry, topic_rules)
                if not item:
                    continue
                key = item["title"].casefold()
                existing = items_by_title.get(key)
                if existing is None:
                    items_by_title[key] = item
                    continue
                existing["topics"] = sorted(set(existing["topics"] + item["topics"]))

    if not items_by_title and errors:
        raise RuntimeError(errors[0])

    items = sorted(items_by_title.values(), key=lambda row: row["published"], reverse=True)
    return {
        "items": items[:MAX_ITEMS],
        "window_days": WINDOW_DAYS,
        "queries": [search["topic"] for search in searches],
        "engine": "Google News",
    }


def fetch_nic_docs() -> dict:
    return _fetch_watch(NIC_SEARCHES, NIC_TOPICS)


def refresh_nic_docs() -> dict:
    return cached_or_fetch(NIC_CACHE_KEY, fetch_nic_docs, force=True)


def get_nic_docs(*, force_refresh: bool = False) -> dict:
    return cached_or_fetch(NIC_CACHE_KEY, fetch_nic_docs, force=force_refresh)


def fetch_amd_news() -> dict:
    return _fetch_watch(AMD_SEARCHES, AMD_TOPICS)


def refresh_amd_news() -> dict:
    return cached_or_fetch(AMD_CACHE_KEY, fetch_amd_news, force=True)


def get_amd_news(*, force_refresh: bool = False) -> dict:
    return cached_or_fetch(AMD_CACHE_KEY, fetch_amd_news, force=force_refresh)
