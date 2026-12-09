import httpx
from fastapi import Request


def get_http_client(request: Request) -> httpx.AsyncClient:
    """Returns the shared HTTP client created in main.py (lifespan)."""
    return request.app.state.http_client