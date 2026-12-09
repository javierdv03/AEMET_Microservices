from typing import Annotated

import httpx
from fastapi import APIRouter, Depends

from app.dependencies import get_http_client
from app.schemas import MunicipeMeteo
from app.services.meteo_service import get_almeria_meteo

router = APIRouter()


# Endpoint "GET" /almeria/meteo to get weather forecast of Almería from AEMET API
@router.get(
    "/almeria/meteo",
    summary="Weather forecast for Almería from AEMET",
    response_model=MunicipeMeteo,
)
async def get_meteo(
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> MunicipeMeteo:
    return await get_almeria_meteo(client)