"""Wikipedia On This Day fetch and cache."""

from datetime import datetime

import requests

from app.db import get_history_for_date, get_setting, replace_history_events, set_setting

PRIMARY_URL = "https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/events/{month}/{day}"
FALLBACK_URL = "https://en.wikipedia.org/api/rest_v1/feed/onthisday/events/{month}/{day}"
HISTORY_VERSION = "2"

UK_KEYWORDS = (
    "united kingdom",
    "britain",
    "british",
    "england",
    "english",
    "scotland",
    "scottish",
    "wales",
    "welsh",
    "northern ireland",
    "london",
    "westminster",
    "parliament of the united kingdom",
    "house of commons",
    "house of lords",
    "british empire",
    "great britain",
    "uk government",
    "prime minister of the united kingdom",
    "monarch of the united kingdom",
    "battle of britain",
    "union jack",
)

UK_PAGE_HINTS = (
    "united_kingdom",
    "england",
    "scotland",
    "wales",
    "london",
    "british_",
    "english_",
    "scottish_",
    "welsh_",
    "northern_ireland",
    "parliament_of_the_united_kingdom",
    "house_of_commons",
    "house_of_lords",
)


def today_event_date() -> str:
    now = datetime.now()
    return now.strftime("%m-%d")


def _classify_region(text: str, pages: list[dict]) -> str:
    lowered = text.lower()
    for keyword in UK_KEYWORDS:
        if keyword in lowered:
            return "uk"

    for page in pages:
        titles = page.get("titles", {})
        title_parts = [
            titles.get("normalized", ""),
            titles.get("canonical", ""),
            page.get("title", ""),
        ]
        combined = " ".join(title_parts).lower().replace(" ", "_")
        for hint in UK_PAGE_HINTS:
            if hint in combined:
                return "uk"

    return "world"


def _extract_events(payload: dict) -> list[dict]:
    events = []
    for item in payload.get("events", []):
        year = item.get("year")
        text = item.get("text", "").strip()
        if not year or not text:
            continue

        pages = item.get("pages") or []
        link = None
        if pages:
            link = pages[0].get("content_urls", {}).get("desktop", {}).get("page")

        events.append(
            {
                "year": year,
                "text": text,
                "link": link,
                "region": _classify_region(text, pages),
            }
        )
    return events


def fetch_on_this_day(month: int, day: int) -> list[dict]:
    urls = [
        PRIMARY_URL.format(month=month, day=day),
        FALLBACK_URL.format(month=month, day=day),
    ]

    last_error = None
    for url in urls:
        try:
            response = requests.get(
                url,
                headers={"User-Agent": "HomepageDashboard/1.0 (personal dashboard)"},
                timeout=15,
            )
            response.raise_for_status()
            return _extract_events(response.json())
        except requests.RequestException as exc:
            last_error = exc

    raise RuntimeError(f"Failed to fetch On This Day data: {last_error}")


def refresh_today() -> int:
    now = datetime.now()
    event_date = now.strftime("%m-%d")
    events = fetch_on_this_day(now.month, now.day)
    count = replace_history_events(event_date, events)
    set_setting("history_version", HISTORY_VERSION)
    return count


def refresh_today_history() -> dict:
    refresh_today()
    data = get_today_history()
    data["cached"] = False
    return data


def get_today_history() -> dict:
    event_date = today_event_date()
    events = get_history_for_date(event_date)
    fetched_at = events[0]["fetched_at"] if events else None

    uk_events = []
    world_events = []
    for event in events:
        payload = {
            "year": event["year"],
            "text": event["text"],
            "link": event.get("link"),
        }
        if event.get("region") == "uk":
            uk_events.append(payload)
        else:
            world_events.append(payload)

    return {
        "event_date": event_date,
        "uk": uk_events,
        "world": world_events,
        "fetched_at": fetched_at,
    }


def history_cache_is_current() -> bool:
    return get_setting("history_version") == HISTORY_VERSION
