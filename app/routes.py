"""Flask routes and API endpoints."""

import urllib.error
from urllib.parse import urlparse

import requests
from flask import Blueprint, Response, jsonify, render_template, request, url_for

from app import db
from app.cursor_agent import (
    CursorAgentError,
    delete_analysis,
    follow_up_analysis,
    get_analysis,
    rerun_analysis,
    start_analysis,
)
from app.history import get_today_history, refresh_today_history
from app.news import get_news, refresh_news
from app.nic_docs import get_amd_news, get_nic_docs, refresh_amd_news, refresh_nic_docs
from app.office_temp import poll_once, snapshot
from app.photos import get_bing_photo, get_nasa_photo, refresh_bing_photo, refresh_nasa_photo
from app.international_rugby import get_international_rugby, refresh_international_rugby
from app.rugby import get_rugby, refresh_rugby
from app.stocks import RANGE_MAP, get_history, get_quotes, refresh_quotes, search_symbols
from app.weather import geocode_location, get_forecast, refresh_forecast, get_timezone

main_bp = Blueprint("main", __name__)

# Hosts whose images may be streamed through the /api/photo/proxy endpoint.
ALLOWED_IMAGE_HOSTS = ("bing.com", "nasa.gov")


def _is_allowed_image_host(host: str) -> bool:
    host = (host or "").lower()
    return any(host == base or host.endswith("." + base) for base in ALLOWED_IMAGE_HOSTS)


def _proxy_photo(data: dict) -> dict:
    """Rewrite a photo's external image URL to load it through our backend."""
    external = data.get("url")
    if external:
        data["url"] = url_for("main.api_photo_proxy", url=external)
    return data


@main_bp.route("/")
def index():
    location = db.get_default_location()
    links = db.get_links()
    clocks = db.get_timezone_clocks()
    stocks = db.get_stocks()
    return render_template(
        "index.html",
        location=location,
        links=links,
        clocks=clocks,
        max_clocks=db.MAX_TIMEZONE_CLOCKS,
        stocks=stocks,
        max_stocks=db.MAX_STOCKS,
    )


@main_bp.route("/api/weather")
def api_weather():
    try:
        lat = float(request.args.get("lat", ""))
        lon = float(request.args.get("lon", ""))
    except ValueError:
        return jsonify({"error": "lat and lon are required"}), 400

    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        forecast = get_forecast(lat, lon, force_refresh=force)
        return jsonify(forecast)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/weather/refresh", methods=["POST"])
def api_weather_refresh():
    data = request.get_json(silent=True) or {}
    try:
        lat = float(data.get("lat", request.args.get("lat", "")))
        lon = float(data.get("lon", request.args.get("lon", "")))
    except (TypeError, ValueError):
        return jsonify({"error": "lat and lon are required"}), 400

    try:
        return jsonify(refresh_forecast(lat, lon))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/geocode")
def api_geocode():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"results": []})

    try:
        results = geocode_location(query)
        return jsonify({"results": results})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/news")
def api_news():
    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify(get_news(force_refresh=force))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/news/refresh", methods=["POST"])
def api_news_refresh():
    try:
        return jsonify(refresh_news())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/nic-docs")
def api_nic_docs():
    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify(get_nic_docs(force_refresh=force))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/nic-docs/refresh", methods=["POST"])
def api_nic_docs_refresh():
    try:
        return jsonify(refresh_nic_docs())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/amd-news")
def api_amd_news():
    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify(get_amd_news(force_refresh=force))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/amd-news/refresh", methods=["POST"])
def api_amd_news_refresh():
    try:
        return jsonify(refresh_amd_news())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/search-analysis")
def api_search_analysis_get():
    try:
        return jsonify(get_analysis())
    except CursorAgentError as exc:
        payload = get_analysis(refresh=False)
        payload["error"] = str(exc)
        return jsonify(payload), exc.status_code
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/search-analysis", methods=["POST"])
def api_search_analysis_post():
    data = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()
    try:
        return jsonify(start_analysis(query)), 202
    except CursorAgentError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/search-analysis/<item_id>/follow-up", methods=["POST"])
def api_search_analysis_follow_up(item_id: str):
    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or data.get("query") or "").strip()
    try:
        return jsonify(follow_up_analysis(item_id, prompt)), 202
    except CursorAgentError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/search-analysis/<item_id>/rerun", methods=["POST"])
def api_search_analysis_rerun(item_id: str):
    try:
        return jsonify(rerun_analysis(item_id)), 202
    except CursorAgentError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/search-analysis/<item_id>", methods=["DELETE"])
def api_search_analysis_delete(item_id: str):
    try:
        return jsonify(delete_analysis(item_id))
    except CursorAgentError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/history")
def api_history():
    return jsonify(get_today_history())


@main_bp.route("/api/history/refresh", methods=["POST"])
def api_history_refresh():
    try:
        return jsonify(refresh_today_history())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/rugby")
def api_rugby():
    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify(get_rugby(force_refresh=force))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/rugby/refresh", methods=["POST"])
def api_rugby_refresh():
    try:
        return jsonify(refresh_rugby())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/international-rugby")
def api_international_rugby():
    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify(get_international_rugby(force_refresh=force))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/international-rugby/refresh", methods=["POST"])
def api_international_rugby_refresh():
    try:
        return jsonify(refresh_international_rugby())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/office-temp")
def api_office_temp():
    return jsonify(snapshot())


@main_bp.route("/api/office-temp/refresh", methods=["POST"])
def api_office_temp_refresh():
    error = None
    try:
        poll_once()
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        error = f"Could not reach the office sensor: {exc}"
    payload = snapshot()
    if error:
        payload["error"] = error
    return jsonify(payload)


@main_bp.route("/api/photo/bing")
def api_photo_bing():
    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify(_proxy_photo(get_bing_photo(force_refresh=force)))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/photo/bing/refresh", methods=["POST"])
def api_photo_bing_refresh():
    try:
        return jsonify(_proxy_photo(refresh_bing_photo()))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/photo/nasa")
def api_photo_nasa():
    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify(_proxy_photo(get_nasa_photo(force_refresh=force)))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/photo/nasa/refresh", methods=["POST"])
def api_photo_nasa_refresh():
    try:
        return jsonify(_proxy_photo(refresh_nasa_photo()))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/photo/proxy")
def api_photo_proxy():
    """Stream an external image through the backend to avoid browser-side
    hotlink/CORS blocking. Restricted to a small allowlist of hosts."""
    url = request.args.get("url", "")
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not _is_allowed_image_host(parsed.hostname):
        return jsonify({"error": "Invalid image URL"}), 400

    try:
        upstream = requests.get(url, timeout=15)
        upstream.raise_for_status()
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502

    content_type = upstream.headers.get("Content-Type", "image/jpeg")
    return Response(
        upstream.content,
        content_type=content_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@main_bp.route("/api/links", methods=["GET"])
def api_links_get():
    return jsonify({"links": db.get_links()})


@main_bp.route("/api/links", methods=["POST"])
def api_links_post():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    url = (data.get("url") or "").strip()

    if not title or not url:
        return jsonify({"error": "title and url are required"}), 400

    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    link = db.add_link(title, url)
    return jsonify(link), 201


@main_bp.route("/api/links/<int:link_id>", methods=["DELETE"])
def api_links_delete(link_id: int):
    if db.delete_link(link_id):
        return jsonify({"success": True})
    return jsonify({"error": "Link not found"}), 404


@main_bp.route("/api/location/default", methods=["POST"])
def api_location_default():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()

    try:
        latitude = float(data.get("latitude"))
        longitude = float(data.get("longitude"))
    except (TypeError, ValueError):
        return jsonify({"error": "name, latitude, and longitude are required"}), 400

    if not name:
        return jsonify({"error": "name is required"}), 400

    location = db.set_default_location(name, latitude, longitude)
    return jsonify(location)


@main_bp.route("/api/clocks", methods=["GET"])
def api_clocks_get():
    return jsonify({"clocks": db.get_timezone_clocks(), "max": db.MAX_TIMEZONE_CLOCKS})


@main_bp.route("/api/clocks", methods=["POST"])
def api_clocks_post():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()

    try:
        latitude = float(data.get("latitude"))
        longitude = float(data.get("longitude"))
    except (TypeError, ValueError):
        return jsonify({"error": "name, latitude, and longitude are required"}), 400

    if not name:
        return jsonify({"error": "name is required"}), 400

    timezone = (data.get("timezone") or "").strip()

    try:
        if not timezone:
            timezone = get_timezone(latitude, longitude)
        clock = db.add_timezone_clock(name, timezone, latitude, longitude)
        return jsonify(clock), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/clocks/<int:clock_id>", methods=["DELETE"])
def api_clocks_delete(clock_id: int):
    if db.delete_timezone_clock(clock_id):
        return jsonify({"success": True})
    return jsonify({"error": "Clock not found"}), 404


@main_bp.route("/api/stocks", methods=["GET"])
def api_stocks_get():
    return jsonify({"stocks": db.get_stocks(), "max": db.MAX_STOCKS})


@main_bp.route("/api/stocks", methods=["POST"])
def api_stocks_post():
    data = request.get_json(silent=True) or {}
    symbol = (data.get("symbol") or "").strip().upper()
    name = (data.get("name") or "").strip() or symbol

    if not symbol:
        return jsonify({"error": "symbol is required"}), 400

    try:
        stock = db.add_stock(symbol, name)
        return jsonify(stock), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/stocks/<int:stock_id>", methods=["DELETE"])
def api_stocks_delete(stock_id: int):
    if db.delete_stock(stock_id):
        return jsonify({"success": True})
    return jsonify({"error": "Stock not found"}), 404


@main_bp.route("/api/stocks/search")
def api_stocks_search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"results": []})

    try:
        return jsonify({"results": search_symbols(query)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/stocks/quotes")
def api_stocks_quotes():
    symbols_param = request.args.get("symbols", "").strip()
    if symbols_param:
        symbols = [s.strip().upper() for s in symbols_param.split(",") if s.strip()]
    else:
        symbols = [s["symbol"] for s in db.get_stocks()]

    if not symbols:
        return jsonify({"quotes": []})

    try:
        force = request.args.get("refresh", "").lower() in ("1", "true", "yes")
        return jsonify({"quotes": get_quotes(symbols, force_refresh=force)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/stocks/quotes/refresh", methods=["POST"])
def api_stocks_quotes_refresh():
    data = request.get_json(silent=True) or {}
    symbols = data.get("symbols")
    if isinstance(symbols, str):
        symbols = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    elif isinstance(symbols, list):
        symbols = [str(s).strip().upper() for s in symbols if str(s).strip()]
    else:
        symbols = [s["symbol"] for s in db.get_stocks()]

    if not symbols:
        return jsonify({"quotes": []})

    try:
        return jsonify({"quotes": refresh_quotes(symbols)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/stocks/history")
def api_stocks_history():
    symbol = request.args.get("symbol", "").strip().upper()
    range_key = request.args.get("range", "1mo").strip()

    if not symbol:
        return jsonify({"error": "symbol is required"}), 400
    if range_key not in RANGE_MAP:
        return jsonify({"error": "invalid range"}), 400

    try:
        return jsonify(get_history(symbol, range_key))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502
