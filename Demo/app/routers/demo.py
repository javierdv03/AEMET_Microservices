from typing import Annotated

import httpx
from fastapi import APIRouter, Depends

from app.dependencies import get_http_client
from app.schemas import MunicipeDemo
from app.services.demo_service import get_almeria_demographics

router = APIRouter()

# Endpoint "GET" /almeria/demo to get demographic information of Almería from INE API
@router.get(
    "/almeria/demo",
    summary="Demographic information for Almería from INE",
    response_model=MunicipeDemo,
)
async def get_demo(
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> MunicipeDemo:
    return await get_almeria_demographics(client)