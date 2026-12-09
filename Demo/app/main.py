from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.config import HTTP_TIMEOUT
from app.routers.demo import router as demo_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # One HTTP client shared by all requests: reuses TCP/TLS connections
    app.state.http_client = httpx.AsyncClient(timeout=HTTP_TIMEOUT)
    yield
    await app.state.http_client.aclose()


app = FastAPI(title="Demographic Microservice - Almería", lifespan=lifespan)
app.include_router(demo_router)


@app.get("/health", include_in_schema=False)
async def health() -> dict[str, str]:
    return {"status": "ok"}