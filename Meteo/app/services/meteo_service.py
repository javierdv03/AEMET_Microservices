from datetime import datetime
from typing import Any

import httpx
from fastapi import HTTPException

from app.cache import TTLCache
from app.clients.aemet_client import download_from_AEMET
from app.config import (
    API_KEY,
    AEMET_FORECAST_URL,
    LOCAL_TIMEZONE,
    METEO_CACHE_TTL_SECONDS,
    municipe_INE,
)
from app.schemas import MunicipeMeteo, Temperatures

# The raw AEMET forecast is cached; the "current" values are computed on
# every request from it, so they follow the clock even with a cached forecast.
_forecast_cache: TTLCache[list[Any]] = TTLCache(METEO_CACHE_TTL_SECONDS)


def _bad_gateway(detail: str) -> HTTPException:
    return HTTPException(status_code=502, detail=detail)


def _has_value(value: Any) -> bool:
    return value not in (None, "")


def candidate_periods(hour: int) -> list[str]:
    """Forecast periods that contain `hour`, from most to least specific.

    AEMET daily forecasts use 6-hour periods (00-06, 06-12, 12-18, 18-24),
    12-hour periods (00-12, 12-24) and the whole day (00-24).
    """
    start_6 = (hour // 6) * 6
    start_12 = (hour // 12) * 12
    return [
        f"{start_6:02d}-{start_6 + 6:02d}",
        f"{start_12:02d}-{start_12 + 12:02d}",
        "00-24",
    ]


def find_for_periods(
    entries: Any,
    periods: list[str],
    is_usable,
) -> tuple[dict[str, Any], str] | None:
    """Returns the first usable entry, trying the periods in order."""
    if not isinstance(entries, list):
        return None

    for period in periods:
        for item in entries:
            if (
                isinstance(item, dict)
                and item.get("periodo") == period
                and is_usable(item)
            ):
                return item, period

    return None


def find_nearest_hour(entries: Any, hour: int) -> dict[str, Any] | None:
    """Returns the hourly point (6, 12, 18, 24) closest to `hour`."""
    if not isinstance(entries, list):
        return None

    points = []
    for item in entries:
        if not isinstance(item, dict) or not _has_value(item.get("value")):
            continue
        try:
            points.append((abs(int(item["hora"]) - hour), item))
        except (KeyError, TypeError, ValueError):
            continue

    if not points:
        return None

    return min(points, key=lambda point: point[0])[1]


def select_day(days: list[Any], now: datetime) -> dict[str, Any]:
    """Picks today's forecast (AEMET 'fecha' is like 2026-12-08T00:00:00)."""
    today = now.date().isoformat()
    for day in days:
        if isinstance(day, dict) and str(day.get("fecha", "")).startswith(today):
            return day

    first = days[0] if days else None
    if not isinstance(first, dict):
        raise _bad_gateway("AEMET returned no daily forecast")
    return first


async def get_almeria_meteo(client: httpx.AsyncClient) -> MunicipeMeteo:
    if not API_KEY:
        raise HTTPException(
            status_code=500,
            detail="AEMET_API_KEY is not configured",
        )

    forecast = await _forecast_cache.get_or_load(lambda: _download_forecast(client))
    return build_meteo(forecast, datetime.now(LOCAL_TIMEZONE))


async def _download_forecast(client: httpx.AsyncClient) -> list[Any]:
    headers = {"api_key": API_KEY, "accept": "application/json"}

    try:
        forecast = await download_from_AEMET(client, AEMET_FORECAST_URL, headers)
    except httpx.HTTPError as exc:
        raise _bad_gateway(f"Error querying AEMET: {exc}") from exc

    if (
        not isinstance(forecast, list)
        or not forecast
        or not isinstance(forecast[0], dict)
    ):
        raise _bad_gateway("AEMET returned forecast data in an unexpected format")

    return forecast


def build_meteo(forecast: list[Any], now: datetime) -> MunicipeMeteo:
    prediction = forecast[0].get("prediccion")
    if not isinstance(prediction, dict):
        raise _bad_gateway("AEMET forecast is missing prediction data")

    days = prediction.get("dia")
    if not isinstance(days, list) or not days:
        raise _bad_gateway("AEMET returned no daily forecast")

    day = select_day(days, now)
    periods = candidate_periods(now.hour)

    temperature = day.get("temperatura")
    humidity = day.get("humedadRelativa")
    if not isinstance(temperature, dict) or not isinstance(humidity, dict):
        raise _bad_gateway("AEMET forecast is missing temperature or humidity data")

    temperature_point = find_nearest_hour(temperature.get("dato"), now.hour)
    humidity_point = find_nearest_hour(humidity.get("dato"), now.hour)

    sky = find_for_periods(
        day.get("estadoCielo"),
        periods,
        lambda item: _has_value(item.get("descripcion")),
    )
    wind = find_for_periods(
        day.get("viento"),
        periods,
        lambda item: _has_value(item.get("velocidad")) or _has_value(item.get("direccion")),
    )
    precipitation = find_for_periods(
        day.get("probPrecipitacion"),
        periods,
        lambda item: _has_value(item.get("value")),
    )

    maximum = temperature.get("maxima")
    minimum = temperature.get("minima")

    if (
        temperature_point is None
        or humidity_point is None
        or sky is None
        or wind is None
        or precipitation is None
        or maximum is None
        or minimum is None
    ):
        raise _bad_gateway(
            f"AEMET returned incomplete forecast data for {now:%Y-%m-%d %H:%M}"
        )

    sky_item, sky_period = sky
    wind_item, wind_period = wind
    precipitation_item, precipitation_period = precipitation

    wind_parts = []
    if _has_value(wind_item.get("velocidad")):
        wind_parts.append(f"{wind_item['velocidad']} km/h")
    if _has_value(wind_item.get("direccion")):
        wind_parts.append(str(wind_item["direccion"]))

    temperature_hour = int(temperature_point["hora"])
    humidity_hour = int(humidity_point["hora"])

    return MunicipeMeteo(
        municipeid=int(municipe_INE),
        actual_temperature=f"{temperature_point['value']} °C (forecast {temperature_hour:02d}:00)",
        temperatures=Temperatures(
            max=f"{maximum} °C",
            min=f"{minimum} °C",
        ),
        humedity=f"{humidity_point['value']} % (forecast {humidity_hour:02d}:00)",
        wind=" ".join(wind_parts) + f" ({wind_period})",
        precipitation=f"{precipitation_item['value']}% probability ({precipitation_period})",
        skystate=f"{sky_item['descripcion']} ({sky_period})",
    )