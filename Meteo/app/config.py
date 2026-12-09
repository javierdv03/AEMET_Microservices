import os
from zoneinfo import ZoneInfo

import httpx

# Read from the environment (.env via docker-compose)
API_KEY = os.getenv("AEMET_API_KEY", "")

municipe_INE = "04013"
AEMET_FORECAST_URL = (
    "https://opendata.aemet.es/opendata/api/"
    f"prediccion/especifica/municipio/diaria/{municipe_INE}"
)

HTTP_TIMEOUT = httpx.Timeout(8.0, connect=3.0)

# AEMET updates the daily forecast a few times a day: cache it for 30 minutes
METEO_CACHE_TTL_SECONDS = 30 * 60

# Used to pick the forecast period that contains "now"
LOCAL_TIMEZONE = ZoneInfo("Europe/Madrid")