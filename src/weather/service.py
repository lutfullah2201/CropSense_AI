"""Open-Meteo weather and geocoding integration.

Every network call has a timeout, validates the response and is cached. If the
service is unreachable the caller receives a ``WeatherUnavailableError`` and the
rest of the application (including crop prediction) keeps working.
"""
from __future__ import annotations

import time
from typing import Any, Optional

import requests

from config import settings
from src.utilities.logger import get_logger

logger = get_logger("weather")

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WMO_CODES = {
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

_cache: dict[str, tuple[float, Any]] = {}


class WeatherUnavailableError(RuntimeError):
    """Raised when weather data cannot be retrieved."""


def _cache_get(key: str) -> Optional[Any]:
    entry = _cache.get(key)
    if not entry:
        return None
    timestamp, value = entry
    if time.time() - timestamp > settings.WEATHER_CACHE_TTL:
        _cache.pop(key, None)
        return None
    return value


def _cache_set(key: str, value: Any) -> None:
    _cache[key] = (time.time(), value)


def geocode(query: str) -> dict:
    """Resolve a place name to coordinates and administrative details."""
    query = (query or "").strip()
    if not query:
        raise WeatherUnavailableError("Please enter a place name to look up.")

    cache_key = f"geo:{query.lower()}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    try:
        response = requests.get(
            GEOCODE_URL,
            params={"name": query, "count": 1, "language": "en", "format": "json"},
            timeout=settings.WEATHER_TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("Geocoding failed for %r: %s", query, exc)
        raise WeatherUnavailableError(
            "Could not look up that location. Check your internet connection and try again."
        ) from exc

    results = payload.get("results") or []
    if not results:
        raise WeatherUnavailableError(f"No location found for '{query}'.")

    top = results[0]
    location = {
        "name": top.get("name", query),
        "country": top.get("country", ""),
        "admin1": top.get("admin1", ""),
        "admin2": top.get("admin2", ""),
        "latitude": top.get("latitude"),
        "longitude": top.get("longitude"),
        "label": ", ".join(
            part for part in [top.get("name"), top.get("admin1"), top.get("country")] if part
        ),
    }
    _cache_set(cache_key, location)
    return location


def _agricultural_context(current: dict, daily: dict[str, list]) -> list[str]:
    notes: list[str] = []
    rain_total = sum(v for v in daily.get("precipitation_sum", []) if v is not None)
    temp_max = max((v for v in daily.get("temperature_2m_max", []) if v is not None), default=None)
    temp_min = min((v for v in daily.get("temperature_2m_min", []) if v is not None), default=None)
    humidity = current.get("relative_humidity_2m")

    if rain_total is not None:
        if rain_total >= 40:
            notes.append(f"Substantial rainfall expected over the forecast ({rain_total:.0f} mm) - ensure good field drainage.")
        elif rain_total <= 5:
            notes.append(f"Very little rainfall expected ({rain_total:.0f} mm) - plan supplementary irrigation.")
        else:
            notes.append(f"Moderate rainfall expected ({rain_total:.0f} mm) - normal irrigation should suffice.")
    if temp_max is not None and temp_max >= 38:
        notes.append("High temperatures are forecast - irrigate in the early morning or evening to reduce evaporation.")
    if temp_min is not None and temp_min <= 8:
        notes.append("Cool nights are forecast - monitor frost-sensitive crops.")
    if humidity is not None and humidity >= 85:
        notes.append("High humidity raises fungal disease risk - inspect crops for mildew and blight.")
    return notes


def get_weather(latitude: float, longitude: float, label: str = "") -> dict:
    """Fetch current conditions and a short forecast for a coordinate."""
    cache_key = f"wx:{round(float(latitude), 3)}:{round(float(longitude), 3)}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code",
        "timezone": "auto",
        "forecast_days": 5,
    }
    try:
        response = requests.get(FORECAST_URL, params=params, timeout=settings.WEATHER_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("Weather fetch failed for %s,%s: %s", latitude, longitude, exc)
        raise WeatherUnavailableError(
            "Weather service is currently unavailable. Crop prediction still works."
        ) from exc

    current_raw = payload.get("current") or {}
    daily_raw = payload.get("daily") or {}
    if "temperature_2m" not in current_raw:
        raise WeatherUnavailableError("Weather service returned an unexpected response.")

    current = {
        "temperature": current_raw.get("temperature_2m"),
        "humidity": current_raw.get("relative_humidity_2m"),
        "precipitation": current_raw.get("precipitation"),
        "wind_speed": current_raw.get("wind_speed_10m"),
        "condition": WMO_CODES.get(current_raw.get("weather_code"), "Unknown"),
        "weather_code": current_raw.get("weather_code"),
    }

    forecast = []
    dates = daily_raw.get("time", [])
    for index, day in enumerate(dates):
        forecast.append(
            {
                "date": day,
                "temp_max": _safe_index(daily_raw.get("temperature_2m_max"), index),
                "temp_min": _safe_index(daily_raw.get("temperature_2m_min"), index),
                "precipitation": _safe_index(daily_raw.get("precipitation_sum"), index),
                "condition": WMO_CODES.get(
                    _safe_index(daily_raw.get("weather_code"), index), "Unknown"
                ),
            }
        )

    result = {
        "label": label,
        "latitude": latitude,
        "longitude": longitude,
        "current": current,
        "forecast": forecast,
        "context": _agricultural_context(current, daily_raw),
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    _cache_set(cache_key, result)
    return result


def _safe_index(sequence, index):
    if not sequence or index >= len(sequence):
        return None
    return sequence[index]


def weather_for_place(place: str) -> dict:
    """Geocode a place name and return its weather (convenience helper)."""
    location = geocode(place)
    weather = get_weather(location["latitude"], location["longitude"], location["label"])
    weather["location"] = location
    return weather
