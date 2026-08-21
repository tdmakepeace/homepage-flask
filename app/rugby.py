"""Premiership Rugby standings and recent results via ESPN's public API."""

import json
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

from app.db import get_cache_entry, set_cache_entry

LEAGUE_ID = "267979"
# site.api.espn.com currently 403s rugby; the site-web host is what espn.co.uk uses.
STANDINGS_URL = f"https://site.web.api.espn.com/apis/v2/sports/rugby/{LEAGUE_ID}/standings"
SCOREBOARD_URL = f"https://site.web.api.espn.com/apis/site/v2/sports/rugby/{LEAGUE_ID}/scoreboard"
CACHE_KEY = "premiership_rugby"
_UK_TZ = ZoneInfo("Europe/London")

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

_STAT_KEYS = {
    "gamesPlayed": "played",
    "gamesWon": "won",
    "gamesDrawn": "drawn",
    "gamesLost": "lost",
    "pointsFor": "points_for",
    "pointsAgainst": "points_against",
    "pointsDifference": "diff",
    "bonusPoints": "bonus",
    "points": "points",
}


def _get(url: str, params: dict | None = None) -> dict:
    response = requests.get(url, params=params or {}, headers=_HEADERS, timeout=12)
    response.raise_for_status()
    return response.json()


def _season_year(today: date | None = None) -> int:
    """ESPN season year is the calendar year the Premiership campaign ends."""
    today = today or date.today()
    if today.month >= 8:
        return today.year + 1
    return today.year


def _stat_map(stats: list[dict]) -> dict:
    values = {}
    for item in stats or []:
        key = _STAT_KEYS.get(item.get("name") or "")
        if key:
            raw = item.get("displayValue")
            try:
                values[key] = int(float(raw))
            except (TypeError, ValueError):
                values[key] = 0
    return values


def _parse_standings(data: dict) -> list[dict]:
    children = data.get("children") or []
    if not children:
        return []

    entries = (children[0].get("standings") or {}).get("entries") or []
    table = []
    for index, entry in enumerate(entries, start=1):
        team = entry.get("team") or {}
        stats = _stat_map(entry.get("stats") or [])
        logos = team.get("logos") or []
        badge = None
        if logos and isinstance(logos[0], dict):
            badge = logos[0].get("href")
        table.append(
            {
                "rank": index,
                "team": team.get("displayName") or team.get("name") or "Unknown",
                "short": team.get("abbreviation") or "",
                "badge": badge,
                "played": stats.get("played", 0),
                "won": stats.get("won", 0),
                "drawn": stats.get("drawn", 0),
                "lost": stats.get("lost", 0),
                "points_for": stats.get("points_for", 0),
                "points_against": stats.get("points_against", 0),
                "diff": stats.get("diff", 0),
                "bonus": stats.get("bonus", 0),
                "points": stats.get("points", 0),
            }
        )
    return table


def _standings_have_games(table: list[dict]) -> bool:
    return any(row.get("played", 0) > 0 for row in table)


def get_standings(season: int | None = None) -> tuple[list[dict], int]:
    season = season or _season_year()
    table = _parse_standings(_get(STANDINGS_URL, {"season": season}))

    if not _standings_have_games(table) and season > 2000:
        prev = season - 1
        table = _parse_standings(_get(STANDINGS_URL, {"season": prev}))
        return table, prev

    return table, season


def _parse_match(event: dict, *, completed: bool | None = None) -> dict | None:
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

    competition = competitions[0]
    competitors = competition.get("competitors") or []
    try:
        home = next(c for c in competitors if c.get("homeAway") == "home")
        away = next(c for c in competitors if c.get("homeAway") == "away")
    except StopIteration:
        return None

    home_team = home.get("team") or {}
    away_team = away.get("team") or {}
    stamp = event.get("date") or ""
    venue = (competition.get("venue") or {}).get("fullName") or ""

    match = {
        "date": stamp[:10],
        "datetime": stamp,
        "home": home_team.get("displayName") or home_team.get("name") or "Home",
        "away": away_team.get("displayName") or away_team.get("name") or "Away",
        "venue": venue,
        "status": status.get("shortDetail") or status.get("description") or "",
    }

    if is_final:
        match["home_score"] = int(home.get("score") or 0)
        match["away_score"] = int(away.get("score") or 0)
        match["status"] = match["status"] or "FT"
    else:
        match["kickoff"] = _format_kickoff(stamp)

    return match


def _format_kickoff(stamp: str) -> str:
    if not stamp:
        return ""
    try:
        when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        return when.astimezone(_UK_TZ).strftime("%H:%M")
    except ValueError:
        return stamp[11:16] if len(stamp) >= 16 else ""


def _collect_matches(
    *,
    completed: bool,
    limit: int,
    start: date,
    direction: int,
    span_days: int,
    window: int = 30,
) -> list[dict]:
    seen: set[tuple] = set()
    matches: list[dict] = []

    for offset in range(0, span_days, window):
        if direction < 0:
            range_end = start - timedelta(days=offset)
            range_start = range_end - timedelta(days=window - 1)
        else:
            range_start = start + timedelta(days=offset)
            range_end = range_start + timedelta(days=window - 1)

        dates = f"{range_start.strftime('%Y%m%d')}-{range_end.strftime('%Y%m%d')}"
        data = _get(SCOREBOARD_URL, {"dates": dates})

        for event in data.get("events") or []:
            parsed = _parse_match(event, completed=completed)
            if not parsed:
                continue
            key = (parsed["date"], parsed["home"], parsed["away"], parsed.get("status"))
            if key in seen:
                continue
            seen.add(key)
            matches.append(parsed)

        if len(matches) >= limit:
            break

    matches.sort(key=lambda item: item.get("datetime") or item["date"], reverse=completed)
    return matches[:limit]


def get_recent_results(limit: int = 8, lookback_days: int = 90) -> list[dict]:
    return _collect_matches(
        completed=True,
        limit=limit,
        start=date.today(),
        direction=-1,
        span_days=lookback_days,
    )


def get_upcoming_fixtures(limit: int = 8, lookahead_days: int = 120) -> list[dict]:
    """Fetch scheduled matches in one forward window (more reliable than chunks)."""
    today = date.today()
    end = today + timedelta(days=lookahead_days)
    dates = f"{today.strftime('%Y%m%d')}-{end.strftime('%Y%m%d')}"
    data = _get(SCOREBOARD_URL, {"dates": dates})

    seen: set[tuple] = set()
    fixtures: list[dict] = []
    for event in data.get("events") or []:
        parsed = _parse_match(event, completed=False)
        if not parsed:
            continue
        key = (parsed["date"], parsed["home"], parsed["away"])
        if key in seen:
            continue
        seen.add(key)
        fixtures.append(parsed)

    fixtures.sort(key=lambda item: item.get("datetime") or item["date"])
    return fixtures[:limit]


def fetch_rugby() -> dict:
    """Hit ESPN and return a fresh Premiership payload."""
    standings, season = get_standings()
    results = get_recent_results()
    fixtures = get_upcoming_fixtures()
    season_label = f"{season - 1}/{str(season)[2:]}"

    return {
        "league": "Premiership Rugby",
        "season": season,
        "season_label": season_label,
        "standings": standings,
        "results": results,
        "fixtures": fixtures,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": "espn.com",
        "cached": False,
    }


def refresh_rugby() -> dict:
    """Fetch from ESPN and replace the local cache."""
    data = fetch_rugby()
    fetched_at = set_cache_entry(CACHE_KEY, json.dumps(data))
    data["fetched_at"] = fetched_at
    data["cached"] = False
    return data


def get_rugby(*, force_refresh: bool = False) -> dict:
    """Return cached Premiership data, fetching from ESPN only when needed."""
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

    return refresh_rugby()
