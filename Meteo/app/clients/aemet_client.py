import json
from typing import Any

import httpx
from fastapi import HTTPException


def parse_to_JSON(bytes_content: bytes) -> Any:
    # AEMET answers in ISO-8859-15 (sometimes UTF-8). ISO-8859-15 can decode
    # any byte sequence, so it is the last option.
    for encoding in ("utf-8", "iso-8859-15"):
        try:
            return json.loads(bytes_content.decode(encoding))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue

    raise HTTPException(
        status_code=502,
        detail="AEMET returned invalid JSON",
    )


async def download_from_AEMET(
    client: httpx.AsyncClient,
    url: str,
    headers: dict[str, str],
) -> Any:
    # First request gets metadata containing the temporary URL for the data.
    response_meta = await client.get(url, headers=headers)
    response_meta.raise_for_status()
    meta_json = parse_to_JSON(response_meta.content)

    if not isinstance(meta_json, dict):
        raise HTTPException(
            status_code=502,
            detail="AEMET returned metadata in an unexpected format",
        )

    data_url = meta_json.get("datos")
    if not isinstance(data_url, str) or not data_url.strip():
        raise HTTPException(
            status_code=502,
            detail={
                "message": "AEMET did not return a valid data URL",
                "response": meta_json,
            },
        )

    # Second request downloads the actual data from the temporary URL.
    response_data = await client.get(data_url.strip())
    response_data.raise_for_status()
    return parse_to_JSON(response_data.content)