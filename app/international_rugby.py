"""International rugby fixtures and results via ESPN's public API."""

import json
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

from app.db import get_cache_entry, set_cache_entry

CACHE_KEY = "international_rugby"
_UK_TZ = ZoneInfo("Europe/London")

# Major international competitions (ESPN league IDs).
INTERNATIONAL_LEAGUES = (
    ("289234", "International Test"),
    ("180659", "Six Nations"),
    ("244293", "Rugby Championship"),
    ("17567", "Nations Championship"),
    ("268565", "Lions Tour"),
    ("164205", "World Cup"),
)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


def _scoreboard_url(league_id: str) -> str:
    return f"https://site.api.espn.com/apis/site/v2/sports/rugby/{league_id}/scoreboard"


def _get(url: str, params: dict | None = None) -> dict:
    response = requests.get(url, params=params or {}, headers=_HEADERS, timeout=12)
    response.raise_for_status()
    return response.json()


def _format_kickoff(stamp: str) -> str:
    if not stamp:
        return ""
    try:
        when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        return when.astimezone(_UK_TZ).strftime("%H:%M")
    except ValueError:
        return stamp[11:16] if len(stamp) >= 16 else ""


def _parse_match(event: dict, competition: str, *, completed: bool | None = None) -> dict | None:
    status = (event.get("status") or {}).get("type") or {}
    is_final = bool(status.get("completed") or status.get("state") == "post")
    is_upcoming = status.get("state") == "pre" or status.get("name") == "STATUS_SCHEDULED"

    if completed is True and not is_final:
        return None
    if completed is False and not is_upcoming:
        return None

    competitions = event.get("competitions") or []
    if not competitions:
        return None

    competition_data = competitions[0]
    competitors = competition_data.get("competitors") or []
    try:
        home = next(c for c in competitors if c.get("homeAway") == "home")
        away = next(c for c in competitors if c.get("homeAway") == "away")
    except StopIteration:
        return None

    home_team = home.get("team") or {}
    away_team = away.get("team") or {}
    stamp = event.get("date") or ""
    venue = (competition_data.get("venue") or {}).get("fullName") or ""

    match = {
        "date": stamp[:10],
        "datetime": stamp,
        "home": home_team.get("displayName") or home_team.get("name") or "Home",
        "away": away_team.get("displayName") or away_team.get("name") or "Away",
        "venue": venue,
        "competition": competition,
        "status": status.get("shortDetail") or status.get("description") or "",
    }

    if is_final:
        match["home_score"] = int(home.get("score") or 0)
        match["away_score"] = int(away.get("score") or 0)
        match["status"] = match["status"] or "FT"
    else:
        match["kickoff"] = _format_kickoff(stamp)

    return match


def _fetch_window(start: date, end: date, *, completed: bool) -> list[dict]:
    dates = f"{start.strftime('%Y%m%d')}-{end.strftime('%Y%m%d')}"
    matches: list[dict] = []
    seen: set[tuple] = set()

    for league_id, competition in INTERNATIONAL_LEAGUES:
        try:
            data = _get(_scoreboard_url(league_id), {"dates": dates})
        except Exception:
            continue

        for event in data.get("events") or []:
            parsed = _parse_match(event, competition, completed=completed)
            if not parsed:
                continue
            key = (parsed["date"], parsed["home"], parsed["away"], parsed.get("home_score"), parsed.get("away_score"))
            if key in seen:
                continue
            seen.add(key)
            matches.append(parsed)

    matches.sort(key=lambda item: item.get("datetime") or item["date"], reverse=completed)
    return matches


def get_upcoming_fixtures(limit: int = 10, lookahead_days: int = 365) -> list[dict]:
    today = date.today()
    return _fetch_window(today, today + timedelta(days=lookahead_days), completed=False)[:limit]


def get_recent_results(limit: int = 10, lookback_days: int = 365) -> list[dict]:
    today = date.today()
    return _fetch_window(today - timedelta(days=lookback_days), today, completed=True)[:limit]


def fetch_international_rugby() -> dict:
    fixtures = get_upcoming_fixtures()
    results = get_recent_results()
    return {
        "league": "International Rugby",
        "fixtures": fixtures,
        "results": results,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": "espn.com",
        "cached": False,
    }


def refresh_international_rugby() -> dict:
    data = fetch_international_rugby()
    fetched_at = set_cache_entry(CACHE_KEY, json.dumps(data))
    data["fetched_at"] = fetched_at
    data["cached"] = False
    return data


def get_international_rugby(*, force_refresh: bool = False) -> dict:
    if not force_refresh:
        entry = get_cache_entry(CACHE_KEY)
        if entry and entry.get("payload"):
            try:
                data = json.loads(entry["payload"])
                data["fetched_at"] = entry["fetched_at"]
                data["cached"] = True
                return data
            except (TypeError, json.JSONDecodeError):
                pass

    return refresh_international_rugby()
