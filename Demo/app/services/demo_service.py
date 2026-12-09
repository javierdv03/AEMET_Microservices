from typing import Any

import httpx
from fastapi import HTTPException

from app.cache import TTLCache
from app.clients.ine_client import get_ine_data
from app.config import DEMO_CACHE_TTL_SECONDS, MAYOR, MUNICIPE_INE, POLITICAL_PARTY
from app.schemas import MunicipeDemo

_demo_cache: TTLCache[MunicipeDemo] = TTLCache(DEMO_CACHE_TTL_SECONDS)


def normalize_label(value: str) -> str:
    return " ".join(value.split())


def get_metadata_value(series: dict[str, Any], variable: str) -> str | None:
    metadata = series.get("MetaData", [])
    if not isinstance(metadata, list):
        return None

    for item in metadata:
        if isinstance(item, dict) and item.get("T3_Variable") == variable:
            name = item.get("Nombre")
            if isinstance(name, str):
                return normalize_label(name)

    return None


def get_metadata_code(series: dict[str, Any], variable: str) -> str | None:
    metadata = series.get("MetaData", [])
    if not isinstance(metadata, list):
        return None

    for item in metadata:
        if isinstance(item, dict) and item.get("T3_Variable") == variable:
            code = item.get("Codigo")
            if isinstance(code, str):
                return code

    return None


async def get_almeria_demographics(client: httpx.AsyncClient) -> MunicipeDemo:
    return await _demo_cache.get_or_load(lambda: _load_almeria_demographics(client))


async def _load_almeria_demographics(client: httpx.AsyncClient) -> MunicipeDemo:
    try:
        ine_data = await get_ine_data(client)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Error querying INE: {exc}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    population_by_year: dict[int, int] = {}

    for series in ine_data:
        if get_metadata_code(series, "Municipios") != MUNICIPE_INE:
            continue

        if get_metadata_value(series, "Indicadores") != "Población residente (Personas)":
            continue

        if get_metadata_value(series, "Sexo") != "Total":
            continue

        points = series.get("Data")
        if not isinstance(points, list):
            continue

        for point in points:
            if not isinstance(point, dict):
                continue

            year = point.get("Anyo")
            value = point.get("Valor")

            if isinstance(year, int) and isinstance(value, (int, float)):
                population_by_year[year] = int(value)

    if not population_by_year:
        raise HTTPException(
            status_code=502,
            detail="INE did not return total population data for Almería",
        )

    latest_year = max(population_by_year)

    return MunicipeDemo(
        municipeid=int(MUNICIPE_INE),
        mayor=MAYOR,
        party=POLITICAL_PARTY,
        numhabitants=population_by_year[latest_year],
    )