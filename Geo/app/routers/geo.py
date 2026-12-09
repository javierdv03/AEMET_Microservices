from typing import Annotated

import httpx
from fastapi import APIRouter, Depends

from app.dependencies import get_http_client
from app.schemas import MunicipeGeo
from app.services.geo_service import get_almeria_geo

router = APIRouter()

# Endpoint "GET" /almeria/geo to get geographic data of Almería from AEMET API
@router.get(
    "/almeria/geo",
    summary="Geographic data of Almería from AEMET",
    response_model=MunicipeGeo,
)
async def get_geo(
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> MunicipeGeo:
    return await get_almeria_geo(client)