import os

import httpx

# Read from the environment (.env via docker-compose)
API_KEY = os.getenv("AEMET_API_KEY", "")

municipe_INE = "04013"
AEMET_municipe_URL = (
    "https://opendata.aemet.es/opendata/api/maestro/municipios"
)

HTTP_TIMEOUT = httpx.Timeout(8.0, connect=3.0)

# Geographic data practically never changes: cache it for 24 hours
GEO_CACHE_TTL_SECONDS = 24 * 60 * 60