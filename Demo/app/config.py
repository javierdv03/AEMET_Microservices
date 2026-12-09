import httpx

MUNICIPE_INE = "04013"
INE_TABLE_URL = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/69301"

MAYOR = "María del Mar Vázquez Agüero"
POLITICAL_PARTY = "Partido Popular"

HTTP_TIMEOUT = httpx.Timeout(15.0, connect=3.0)

# INE population figures change once a year: cache them for 24 hours
DEMO_CACHE_TTL_SECONDS = 24 * 60 * 60