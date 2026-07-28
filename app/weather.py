"""Open-Meteo weather and geocoding integration."""

import requests

from app.cache_store import cached_or_fetch

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def _weather_description(code: int | None) -> str:
    if code is None:
        return "Unknown"
    return WEATHER_CODES.get(code, "Unknown")


def geocode_location(query: str) -> list[dict]:
    if not query or len(query.strip()) < 2:
        return []

    response = requests.get(
        GEOCODING_URL,
        params={"name": query.strip(), "count": 8, "language": "en", "format": "json"},
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()

    results = []
    for item in data.get("results", []):
        name = item.get("name", "")
        admin1 = item.get("admin1")
        country = item.get("country", "")
        label_parts = [name]
        if admin1:
            label_parts.append(admin1)
        if country:
            label_parts.append(country)

        results.append(
            {
                "name": ", ".join(label_parts),
                "latitude": item["latitude"],
                "longitude": item["longitude"],
                "timezone": item.get("timezone"),
            }
        )
    return results


def get_timezone(latitude: float, longitude: float) -> str:
    response = requests.get(
        FORECAST_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m",
            "forecast_days": 1,
            "timezone": "auto",
        },
        timeout=10,
    )
    response.raise_for_status()
    timezone = response.json().get("timezone")
    if not timezone:
        raise ValueError("Could not determine timezone for this location")
    return timezone


def _weather_cache_key(latitude: float, longitude: float) -> str:
    return f"weather:{round(float(latitude), 2)}:{round(float(longitude), 2)}"


def fetch_forecast(latitude: float, longitude: float) -> dict:
    response = requests.get(
        FORECAST_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "hourly": (
                "temperature_2m,precipitation_probability,precipitation,weather_code,"
                "is_day,cloud_cover,sunshine_duration"
            ),
            "timezone": "Europe/London",
            "forecast_days": 7,
        },
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()

    current = data.get("current", {})
    daily = data.get("daily", {})
    hourly = data.get("hourly", {})

    daily_forecast = []
    dates = daily.get("time", [])
    for index, date in enumerate(dates):
        daily_forecast.append(
            {
                "date": date,
                "weather_code": daily.get("weather_code", [None])[index],
                "description": _weather_description(daily.get("weather_code", [None])[index]),
                "temp_max": daily.get("temperature_2m_max", [None])[index],
                "temp_min": daily.get("temperature_2m_min", [None])[index],
                "precipitation_probability": daily.get("precipitation_probability_max", [None])[index],
            }
        )

    hourly_by_date: dict[str, list[dict]] = {}
    hourly_times = hourly.get("time", [])
    for index, timestamp in enumerate(hourly_times):
        date_key = timestamp[:10]
        code = hourly.get("weather_code", [None])[index]
        sunshine_seconds = hourly.get("sunshine_duration", [None])[index]
        hourly_by_date.setdefault(date_key, []).append(
            {
                "time": timestamp[11:16],
                "datetime": timestamp,
                "temperature": hourly.get("temperature_2m", [None])[index],
                "precipitation_probability": hourly.get("precipitation_probability", [None])[index],
                "precipitation": hourly.get("precipitation", [None])[index],
                "weather_code": code,
                "description": _weather_description(code),
                "is_day": hourly.get("is_day", [None])[index],
                "cloud_cover": hourly.get("cloud_cover", [None])[index],
                "sunshine_minutes": round(sunshine_seconds / 60) if sunshine_seconds is not None else None,
            }
        )

    current_code = current.get("weather_code")
    return {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": data.get("timezone"),
        "current": {
            "temperature": current.get("temperature_2m"),
            "apparent_temperature": current.get("apparent_temperature"),
            "humidity": current.get("relative_humidity_2m"),
            "wind_speed": current.get("wind_speed_10m"),
            "weather_code": current_code,
            "description": _weather_description(current_code),
        },
        "daily": daily_forecast,
        "hourly": hourly_by_date,
    }


def get_forecast(latitude: float, longitude: float, *, force_refresh: bool = False) -> dict:
    key = _weather_cache_key(latitude, longitude)
    return cached_or_fetch(
        key,
        lambda: fetch_forecast(latitude, longitude),
        force=force_refresh,
    )


def refresh_forecast(latitude: float, longitude: float) -> dict:
    return get_forecast(latitude, longitude, force_refresh=True)
