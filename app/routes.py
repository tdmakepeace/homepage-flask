"""Flask routes and API endpoints."""

from urllib.parse import urlparse

import requests
from flask import Blueprint, Response, jsonify, render_template, request, url_for

from app import db
from app.history import get_today_history
from app.news import get_news
from app.photos import get_bing_photo, get_nasa_photo
from app.weather import geocode_location, get_forecast, get_timezone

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
    return render_template(
        "index.html",
        location=location,
        links=links,
        clocks=clocks,
        max_clocks=db.MAX_TIMEZONE_CLOCKS,
    )


@main_bp.route("/api/weather")
def api_weather():
    try:
        lat = float(request.args.get("lat", ""))
        lon = float(request.args.get("lon", ""))
    except ValueError:
        return jsonify({"error": "lat and lon are required"}), 400

    try:
        forecast = get_forecast(lat, lon)
        return jsonify(forecast)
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
        return jsonify(get_news())
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/history")
def api_history():
    return jsonify(get_today_history())


@main_bp.route("/api/photo/bing")
def api_photo_bing():
    try:
        return jsonify(_proxy_photo(get_bing_photo()))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@main_bp.route("/api/photo/nasa")
def api_photo_nasa():
    try:
        return jsonify(_proxy_photo(get_nasa_photo()))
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
