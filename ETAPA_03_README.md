# Etapa 3 - Exposicion de Datos y Dashboard

Esta etapa completa la capa de consumo del proyecto semestral Open-Meteo + PostGIS.

## Objetivo

Exponer los datos meteorologicos geoespaciales mediante una API REST con FastAPI y visualizarlos en un dashboard interactivo con Streamlit.

## Servicios

- FastAPI: `http://localhost:8000`
- Swagger/OpenAPI: `http://localhost:8000/docs`
- Streamlit Dashboard: `http://localhost:8501`
- pgAdmin: `http://localhost:5051`
- PostgreSQL/PostGIS: `localhost:5433`
- Ingestor Open-Meteo: servicio Docker `open_meteo_ingestor`, refresca datos cada hora.

## Endpoints principales

### API base

```text
GET /
GET /health
GET /metadata
```

### Ubicaciones

```text
GET /locations
GET /locations/{location_name}
GET /locations?province={province}
```

Ejemplo:

```text
http://localhost:8000/locations
http://localhost:8000/locations/Ciudad%20de%20Panama
```

### Consulta espacial por radio

```text
GET /locations/radius?lat={lat}&lon={lon}&dist_km={distancia}
```

Ejemplo:

```text
http://localhost:8000/locations/radius?lat=8.9824&lon=-79.5199&dist_km=50
```

Este endpoint usa PostGIS con `ST_DWithin` y `ST_Distance` para encontrar ubicaciones dentro de un radio.

### Datos meteorologicos

```text
GET /weather/locations/summary?limit=10
GET /weather/locations/summary?limit=10&order_by=temperature
GET /weather/provinces/summary
GET /weather/extremes
GET /weather/risk/locations
GET /weather/risk/provinces
GET /weather/alerts
GET /weather/insights
GET /weather/locations/{location_name}/daily?days=7
GET /weather/locations/{location_name}/hourly?hours=48
GET /weather/locations/{location_name}/best-hours?hours=48
GET /weather/map/geojson?metric=total_precipitation
```

Ejemplos:

```text
http://localhost:8000/weather/locations/summary?limit=10
http://localhost:8000/weather/provinces/summary
http://localhost:8000/weather/extremes
http://localhost:8000/weather/risk/locations
http://localhost:8000/weather/alerts
http://localhost:8000/weather/insights
http://localhost:8000/weather/locations/Ciudad%20de%20Panama/daily?days=7
http://localhost:8000/weather/locations/Ciudad%20de%20Panama/hourly?hours=48
http://localhost:8000/weather/locations/Ciudad%20de%20Panama/best-hours?hours=48
http://localhost:8000/weather/map/geojson?metric=avg_temperature_max
```

## Dashboard

El dashboard en Streamlit consume la API y muestra:

- Vista ejecutiva con KPIs generales, metadata de ingesta y extremos climaticos.
- Indice de riesgo climatico por ubicacion y por provincia.
- Alertas automaticas por lluvia, probabilidad de lluvia, calor, humedad, viento y riesgo compuesto.
- Insights/resumen inteligente con los principales hallazgos del pronostico.
- Comparacion entre ciudades seleccionadas por el usuario.
- Recomendacion de mejores horarios para actividades exteriores.
- Resumen por provincia.
- Mapa interactivo por color de riesgo y tamano segun variable seleccionada.
- Ranking dinamico segun la variable seleccionada.
- Analisis diario por ubicacion.
- Analisis horario por ubicacion.
- Consulta espacial por radio con PostGIS.
- Tablas descargables en CSV.

## Metodologia del indice de riesgo

El indice de riesgo se calcula dinamicamente en FastAPI con una escala de 0 a 100:

- 0 a 30 puntos: lluvia acumulada.
- 0 a 20 puntos: probabilidad de lluvia.
- 0 a 15 puntos: temperatura elevada.
- 0 a 15 puntos: humedad alta.
- 0 a 20 puntos: viento.

Niveles:

- Bajo: menor de 30.
- Moderado: 30 a 54.9.
- Alto: 55 a 74.9.
- Critico: 75 o mas.

URL:

```text
http://localhost:8501
```

## Comandos

Levantar o reconstruir:

```bash
docker compose up -d --build
```

Ver servicios:

```bash
docker compose ps
```

Detener:

```bash
docker compose down
```

## Archivos desarrollados

- `api/main.py`: API REST con endpoints basicos, meteorologicos y espaciales.
- `dashboard/app.py`: dashboard interactivo conectado a la API.
- `dashboard/Dockerfile`: contenedor de Streamlit.
- `dashboard/requirements.txt`: dependencias del dashboard.
- `refresh_open_meteo_data.py`: ingesta y refresco de Open-Meteo.
- `ingestor/Dockerfile`: servicio de actualizacion automatica.
- `ingestor/requirements.txt`: dependencias del ingestor.
- `docker-compose.yml`: orquestacion de PostgreSQL/PostGIS, pgAdmin, FastAPI y Streamlit.

## Actualizacion automatica

El servicio `ingestor` consulta Open-Meteo al iniciar y luego repite el proceso cada 3600 segundos.

Flujo:

```text
Open-Meteo API -> ingestor Python -> PostgreSQL/PostGIS -> FastAPI -> Streamlit
```

Validacion rapida:

```bash
docker compose logs --tail=50 ingestor
```

El resultado esperado muestra el rango de fechas actualizado y la cantidad de registros cargados.
