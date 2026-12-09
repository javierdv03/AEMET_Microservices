from typing import Any

import httpx

from app.config import INE_TABLE_URL

async def get_ine_data(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    response = await client.get(
        INE_TABLE_URL,
        params={"tip": "AM", "nult": 20},
    )
    response.raise_for_status()

    try:
        data = response.json()
    except ValueError as exc:
        raise ValueError("INE returned invalid JSON") from exc

    if not isinstance(data, list):
        raise ValueError("INE returned data in an unexpected format")

    if not all(isinstance(item, dict) for item in data):
        raise ValueError("INE response contains an invalid series")

    return data