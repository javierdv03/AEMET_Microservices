# Microservicios — Almería

Arquitectura de microservicios para la asignatura **Ingeniería de Servicios** (Máster Universitario en Desarrollo de Software, UGR), centrada en el municipio de **Almería** (código INE `04013`). Combina servicios en **Java (Spring Boot)** y **Python (FastAPI)**, contenerizados con **Docker** y desplegados con **Docker Compose**.

## Arquitectura

| Servicio | Carpeta | Endpoint | Tecnología | Puerto | Fuente de datos |
|---|---|---|---|---|---|
| Core | `Core/` | `GET /almeria` | Java 17 · Spring Boot | 8080 | Fichero JSON local |
| Geo | `Geo/` | `GET /almeria/geo` | Python 3.12 · FastAPI | 5000 | AEMET OpenData (requiere `AEMET_API_KEY`) |
| Meteo | `Meteo/` | `GET /almeria/meteo` | Python 3.12 · FastAPI | 5001 | AEMET OpenData (requiere `AEMET_API_KEY`) |
| Demo | `Demo/` | `GET /almeria/demo` | Python 3.12 · FastAPI | 5002 | API del INE + datos locales |
| Orchestrator | `Orchestrator/` | `GET /almeria/{tipo1}/{tipo2}` | Java 17 · Spring Boot | 8081 | Compone Core + dos de `geo`, `meteo`, `demo` |

```
                         ┌──────────────┐
          cliente ─────► │ Orchestrator │ :8081
                         └──────┬───────┘
          ┌──────────────┬──────┴───────┬──────────────┐
          ▼              ▼              ▼              ▼
     ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
     │  Core   │    │   Geo   │    │  Meteo  │    │  Demo   │
     │  :8080  │    │  :5000  │    │  :5001  │    │  :5002  │
     └─────────┘    └────┬────┘    └────┬────┘    └────┬────┘
      JSON local         └──── AEMET ───┘             INE
```

El Orchestrator siempre incluye los datos de **Core** y añade los dos tipos solicitados. Las tres llamadas se realizan **en paralelo**.

## Estructura del proyecto

```
microservicios-AEMET/
├── docker-compose.yml        # Despliegue construyendo las imágenes desde el código
├── docker-compose.hub.yml    # Despliegue usando las imágenes publicadas en Docker Hub
├── .env.example              # Plantilla de variables de entorno
├── Core/                     # Spring Boot  · Dockerfile, pom.xml, src/
├── Orchestrator/             # Spring Boot  · Dockerfile, pom.xml, src/
├── Geo/                      # FastAPI      · Dockerfile, requirements.txt, app/
├── Meteo/                    # FastAPI      · Dockerfile, requirements.txt, app/
├── Demo/                     # FastAPI      · Dockerfile, requirements.txt, app/
```

Cada servicio incluye su especificación OpenAPI en `docs/openapi.yaml`. Los servicios FastAPI exponen además documentación interactiva en `/docs`, por ejemplo `http://localhost:5000/docs`.

## Configuración: `AEMET_API_KEY`

Solo **Geo** y **Meteo** consultan AEMET OpenData y necesitan una clave, que se puede solicitar gratuitamente en <https://opendata.aemet.es/centrodedescargas/altaUsuario>.

La clave **no se incluye en el código ni en las imágenes Docker**: se inyecta como variable de entorno al arrancar los contenedores.

```powershell
copy .env.example .env      # Windows  (Linux/macOS: cp .env.example .env)
```

Contenido de `.env`:

```env
AEMET_API_KEY=<tu_api_key>
```

> `.env` está excluido de git y de las imágenes (`.gitignore` y `.dockerignore`).

## Despliegue con Docker Compose (desde el código)

**Requisitos:** Docker Desktop (o Docker Engine con el plugin Compose).

```bash
docker compose up --build
```

Compose construye las cinco imágenes a partir del `Dockerfile` de cada carpeta y arranca los contenedores. El Orchestrator espera a que los demás servicios estén **healthy** antes de arrancar.

Comprobar el estado (pasados unos 30–40 s, todos deben aparecer como `healthy`):

```bash
docker compose ps
```

Detener y eliminar los contenedores:

```bash
docker compose down
```

## Despliegue desde Docker Hub

Las imágenes están publicadas en Docker Hub:

| Servicio | Imagen |
|---|---|
| Core | [`javidv03/aemet-core:1.0`](https://hub.docker.com/r/javidv03/aemet-core) |
| Geo | [`javidv03/aemet-geo:1.0`](https://hub.docker.com/r/javidv03/aemet-geo) |
| Meteo | [`javidv03/aemet-meteo:1.0`](https://hub.docker.com/r/javidv03/aemet-meteo) |
| Demo | [`javidv03/aemet-demo:1.0`](https://hub.docker.com/r/javidv03/aemet-demo) |
| Orchestrator | [`javidv03/aemet-orchestrator:1.0`](https://hub.docker.com/r/javidv03/aemet-orchestrator) |

Para ejecutarlas sin el código fuente basta con `docker-compose.hub.yml` y un fichero `.env` con la clave:

```bash
docker compose -f docker-compose.hub.yml up
```

Para publicar una nueva versión (actualizando antes la etiqueta en ambos ficheros compose):

```bash
docker login
docker compose build
docker compose push
```

## Ejemplos de uso

Todos los servicios son accesibles desde el host en su puerto:

```bash
curl http://localhost:8080/almeria            # Core
curl http://localhost:5000/almeria/geo        # Geo
curl http://localhost:5001/almeria/meteo      # Meteo
curl http://localhost:5002/almeria/demo       # Demo
curl http://localhost:8081/almeria/geo/meteo  # Orchestrator
```

Combinaciones válidas en el Orchestrator (en cualquier orden): `geo/meteo`, `geo/demo`, `meteo/demo`.

Ejemplo de respuesta de `GET /almeria/geo/meteo`:

```json
{
  "municipe": "almeria",
  "core":  { "municipeid": 4013, "demonym": "almeriense", "website": "https://www.almeriaciudad.es/", "province": "Almería" },
  "geo":   { "municipeid": 4013, "latitude": 36.84, "longitude": -2.46, "altitude": 16.0 },
  "meteo": { "municipeid": 4013, "actual_temperature": "17 °C (forecast 12:00)", "temperatures": { "max": "19 °C", "min": "10 °C" }, "...": "..." }
}
```

> Los nombres de los campos son la traducción al inglés de los definidos en `esquemasJSON/`.

### Códigos de error

| Código | Servicio | Causa |
|---|---|---|
| `400` | Orchestrator | Tipo no válido o `tipo1` igual a `tipo2` |
| `404` | Orchestrator | Municipio no soportado (solo `almeria`) |
| `500` | Geo / Meteo | `AEMET_API_KEY` no configurada |
| `502` | Todos | Fallo o respuesta inválida del servicio externo (AEMET, INE) o de un microservicio |

### Health checks

Utilizados por Docker (`HEALTHCHECK`) y por Compose (`depends_on: service_healthy`):

| Servicio | Endpoint |
|---|---|
| Core / Orchestrator | `GET /actuator/health` |
| Geo / Meteo / Demo | `GET /health` |

## Ejecución local sin Docker

**Requisitos:** Python 3.12, JDK 17 y Maven 3.8+.

**Orden de arranque:** Core, Geo, Meteo y Demo primero; el Orchestrator al final.

### Servicios Python (Geo, Meteo, Demo)

Desde la carpeta de cada servicio:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Arranque (uno por terminal). Geo y Meteo leen la clave del `.env` de la raíz:

```powershell
uvicorn app.main:app --port 5000 --reload --env-file ..\.env   # Geo
uvicorn app.main:app --port 5001 --reload --env-file ..\.env   # Meteo
uvicorn app.main:app --port 5002 --reload                      # Demo
```

### Servicios Java (Core, Orchestrator)

Desde la carpeta de cada servicio:

```bash
mvn clean package -DskipTests
mvn spring-boot:run
```

Fuera de Docker, el Orchestrator usa por defecto `http://localhost:<puerto>` para localizar cada servicio. Dentro de Docker las URLs se pasan como variables de entorno (`CORE_BASE_URL`, `GEO_BASE_URL`, `METEO_BASE_URL`, `DEMO_BASE_URL`) en `docker-compose.yml`.

## Decisiones técnicas

- **Orquestación en paralelo:** el Orchestrator lanza las tres peticiones simultáneamente (`CompletableFuture` + pool de hilos dedicado), por lo que el tiempo de respuesta es el del servicio más lento y no la suma de los tres.
- **Timeouts:** todas las llamadas HTTP tienen timeout de conexión y de lectura; un servicio caído provoca un `502` en lugar de bloquear la petición.
- **Caché en memoria:** los datos geográficos y demográficos se cachean 24 h y la predicción meteorológica 30 min. Así se reduce la latencia y el número de llamadas a AEMET, que limita las peticiones por clave. Los errores no se cachean.
- **Predicción "actual":** Meteo selecciona el periodo de la predicción de AEMET que contiene la hora actual en `Europe/Madrid` (con alternativa a periodos de 12 h o 24 h si AEMET no lo incluye).
- **Servicios asíncronos:** los servicios FastAPI usan endpoints `async` y un único cliente `httpx.AsyncClient` compartido, que reutiliza conexiones.
- **Imágenes Docker:** builds multi-etapa para Java (Maven → JRE Alpine), caché de dependencias, ejecución con usuario no root, `HEALTHCHECK` en todas las imágenes y dependencias Python con versiones fijadas.
