import httpx
from fastapi import HTTPException

from app.cache import TTLCache
from app.clients.aemet_client import download_from_AEMET
from app.config import (
    API_KEY,
    AEMET_municipe_URL,
    GEO_CACHE_TTL_SECONDS,
    municipe_INE,
)
from app.schemas import MunicipeGeo

_geo_cache: TTLCache[MunicipeGeo] = TTLCache(GEO_CACHE_TTL_SECONDS)


async def get_almeria_geo(client: httpx.AsyncClient) -> MunicipeGeo:
    if not API_KEY:
        raise HTTPException(
            status_code=500,
            detail="AEMET_API_KEY is not configured",
        )

    return await _geo_cache.get_or_load(lambda: _load_almeria_geo(client))


async def _load_almeria_geo(client: httpx.AsyncClient) -> MunicipeGeo:
    headers = {"api_key": API_KEY, "accept": "application/json"}

    try:
        aemet_data = await download_from_AEMET(
            client,
            AEMET_municipe_URL,
            headers,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Error querying AEMET: {exc}",
        ) from exc

    if not isinstance(aemet_data, list):
        raise HTTPException(
            status_code=502,
            detail="AEMET returned municipe data in an unexpected format",
        )

    almeria = next(
        (
            municipe
            for municipe in aemet_data
            if isinstance(municipe, dict)
            and (
                str(municipe.get("id", "")).endswith(municipe_INE)
                or str(municipe.get("id_old", "")) == municipe_INE
            )
        ),
        None,
    )

    if almeria is None:
        raise HTTPException(
            status_code=502,
            detail="AEMET did not return geographic data for Almería",
        )

    try:
        return MunicipeGeo(
            municipeid=int(municipe_INE),
            latitude=float(almeria["latitud_dec"]),
            longitude=float(almeria["longitud_dec"]),
            altitude=float(almeria["altitud"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="AEMET returned incomplete or invalid geographic data",
        ) from exc