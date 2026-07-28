"""Yahoo Finance integration for stock search, quotes, and history.

Uses Yahoo's public, keyless endpoints (the same ones libraries like
``yfinance`` wrap) and proxies them through the backend so the browser never
hits Yahoo directly. A desktop User-Agent is required or Yahoo returns 429.
"""

import requests

SEARCH_URL = "https://query2.finance.yahoo.com/v1/finance/search"
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

RANGE_MAP = {
    "1d": ("1d", "5m"),
    "1w": ("5d", "30m"),
    "1mo": ("1mo", "1d"),
    "1y": ("1y", "1d"),
    "5y": ("5y", "1wk"),
}

_ALLOWED_TYPES = {"EQUITY", "ETF", "INDEX", "MUTUALFUND", "CRYPTOCURRENCY", "CURRENCY"}


def _get(url: str, params: dict) -> dict:
    response = requests.get(url, params=params, headers=_HEADERS, timeout=10)
    response.raise_for_status()
    return response.json()


def search_symbols(query: str) -> list[dict]:
    query = (query or "").strip()
    if len(query) < 1:
        return []

    data = _get(
        SEARCH_URL,
        {"q": query, "quotesCount": 10, "newsCount": 0, "listsCount": 0},
    )

    results = []
    for item in data.get("quotes", []):
        symbol = item.get("symbol")
        quote_type = (item.get("quoteType") or "").upper()
        if not symbol or quote_type not in _ALLOWED_TYPES:
            continue

        name = (
            item.get("shortname")
            or item.get("longname")
            or item.get("shortName")
            or symbol
        )
        results.append(
            {
                "symbol": symbol,
                "name": name,
                "exchange": item.get("exchDisp") or item.get("exchange") or "",
                "type": item.get("typeDisp") or quote_type.title(),
            }
        )
    return results


def _fetch_chart(symbol: str, range_: str, interval: str) -> dict:
    data = _get(
        CHART_URL.format(symbol=symbol),
        {"range": range_, "interval": interval, "includePrePost": "false"},
    )
    chart = data.get("chart") or {}
    if chart.get("error"):
        raise ValueError(chart["error"].get("description", "Unknown symbol"))

    results = chart.get("result") or []
    if not results:
        raise ValueError("No data for this symbol")
    return results[0]


def _meta_quote(meta: dict) -> dict:
    price = meta.get("regularMarketPrice")
    previous = meta.get("chartPreviousClose") or meta.get("previousClose")
    change = None
    change_percent = None
    if price is not None and previous:
        change = price - previous
        change_percent = (change / previous) * 100 if previous else None

    return {
        "symbol": meta.get("symbol"),
        "name": meta.get("shortName") or meta.get("longName") or meta.get("symbol"),
        "price": price,
        "previous_close": previous,
        "change": change,
        "change_percent": change_percent,
        "currency": meta.get("currency"),
        "market_state": meta.get("marketState"),
    }


def get_quote(symbol: str) -> dict:
    result = _fetch_chart(symbol, "1d", "5m")
    return _meta_quote(result.get("meta") or {})


def get_quotes(symbols: list[str], *, force_refresh: bool = False) -> list[dict]:
    from app.cache_store import cached_or_fetch

    symbols = [s.strip().upper() for s in symbols if s and s.strip()]
    if not symbols:
        return []

    key = "stocks_quotes:" + ",".join(sorted(symbols))

    def fetch() -> dict:
        quotes = []
        for symbol in symbols:
            try:
                quotes.append(get_quote(symbol))
            except Exception:
                quotes.append({"symbol": symbol, "error": True})
        return {"quotes": quotes}

    data = cached_or_fetch(key, fetch, force=force_refresh)
    return data.get("quotes") or []


def refresh_quotes(symbols: list[str]) -> list[dict]:
    return get_quotes(symbols, force_refresh=True)


def get_history(symbol: str, range_key: str) -> dict:
    range_, interval = RANGE_MAP.get(range_key, RANGE_MAP["1mo"])
    result = _fetch_chart(symbol, range_, interval)

    meta = result.get("meta") or {}
    timestamps = result.get("timestamp") or []
    indicators = (result.get("indicators") or {}).get("quote") or [{}]
    closes = indicators[0].get("close") or []

    points = []
    for ts, close in zip(timestamps, closes):
        if close is None:
            continue
        points.append({"t": ts, "close": close})

    quote = _meta_quote(meta)
    quote.update({"range": range_key, "points": points})
    return quote
