import json
import os
from datetime import date as DateType, datetime, time as TimeType

import httpx
import redis.asyncio as aioredis
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

_WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
_REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
_OWM_CURRENT  = "https://api.openweathermap.org/data/2.5/weather"
_OWM_FORECAST = "https://api.openweathermap.org/data/2.5/forecast"
_CACHE_TTL = 10800  # 3 hours
_DEFAULT = {"temp": 10, "wind_speed": 0.0, "precipitation": 0.0}


def _redis() -> aioredis.Redis:
    return aioredis.from_url(_REDIS_URL, decode_responses=True)


async def get_weather(lat: float, lon: float) -> dict:
    """Current weather for a coordinate."""
    cache_key = f"weather:{lat}:{lon}"

    try:
        async with _redis() as client:
            cached = await client.get(cache_key)
            if cached:
                return json.loads(cached)
    except Exception:
        pass

    try:
        async with httpx.AsyncClient(timeout=10.0) as http:
            response = await http.get(
                _OWM_CURRENT,
                params={"lat": lat, "lon": lon, "appid": _WEATHER_API_KEY, "units": "metric"},
            )
            response.raise_for_status()
            data = response.json()

        result = {
            "temp": round(float(data["main"]["temp"]), 1),
            "wind_speed": round(float(data["wind"]["speed"]) * 3.6, 1),
            "precipitation": float(data.get("rain", {}).get("1h", 0)),
        }

        try:
            async with _redis() as client:
                await client.setex(cache_key, _CACHE_TTL, json.dumps(result))
        except Exception:
            pass

        return result

    except Exception:
        return dict(_DEFAULT)


async def get_weather_for_date(lat: float, lon: float, target_date: DateType | None = None) -> dict:
    """
    Return weather for a specific date:
    - today or past  → current weather
    - within 5 days  → OWM 5-day forecast (3-hour steps, picks closest to noon)
    - beyond 5 days  → current weather as estimate (free tier limitation)
    """
    today = DateType.today()

    if target_date is None or target_date <= today:
        return await get_weather(lat, lon)

    days_ahead = (target_date - today).days
    if days_ahead > 5:
        return await get_weather(lat, lon)

    return await _get_forecast(lat, lon, target_date)


async def _get_forecast(lat: float, lon: float, target_date: DateType) -> dict:
    cache_key = f"forecast:{lat}:{lon}:{target_date.isoformat()}"

    try:
        async with _redis() as client:
            cached = await client.get(cache_key)
            if cached:
                return json.loads(cached)
    except Exception:
        pass

    try:
        async with httpx.AsyncClient(timeout=10.0) as http:
            response = await http.get(
                _OWM_FORECAST,
                params={"lat": lat, "lon": lon, "appid": _WEATHER_API_KEY, "units": "metric"},
            )
            response.raise_for_status()
            data = response.json()

        forecasts = data.get("list", [])
        if not forecasts:
            return dict(_DEFAULT)

        # Pick the forecast point closest to noon on the target date
        target_ts = int(datetime.combine(target_date, TimeType(12, 0)).timestamp())
        closest = min(forecasts, key=lambda f: abs(f["dt"] - target_ts))

        # Precipitation: OWM forecast uses "3h" key; convert to per-hour average
        rain = closest.get("rain", {}).get("3h", 0.0)
        snow = closest.get("snow", {}).get("3h", 0.0)

        result = {
            "temp": round(float(closest["main"]["temp"]), 1),
            "wind_speed": round(float(closest["wind"]["speed"]) * 3.6, 1),
            "precipitation": round((rain + snow) / 3, 2),
        }

        try:
            async with _redis() as client:
                await client.setex(cache_key, _CACHE_TTL, json.dumps(result))
        except Exception:
            pass

        return result

    except Exception:
        return dict(_DEFAULT)
