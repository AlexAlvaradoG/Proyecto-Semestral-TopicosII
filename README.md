# Dashboard climatico geoespacial de Panama

Proyecto semestral de Topicos Especiales II. El sistema consume datos vivos de Open-Meteo API, los transforma en indicadores climaticos y los visualiza en un dashboard geoespacial para Panama.

## Proposito

El dashboard no solo muestra clima. Su proposito es apoyar decisiones rapidas sobre ubicaciones con posible afectacion por lluvia, viento, temperatura, humedad y probabilidad de lluvia. Para eso calcula un indice de riesgo climatico por ciudad o provincia, genera alertas automaticas, recomienda horarios para actividades exteriores y permite explorar relaciones espaciales en un mapa.

## Funciones principales

- Consulta de datos desde Open-Meteo API por coordenadas.
- Ingesta automatica cada hora en modo Docker.
- Dashboard desplegable en Streamlit Cloud con refresco de cache cada hora.
- API REST con FastAPI para exponer datos, riesgo, alertas, insights, mejores horarios y consultas espaciales.
- Base PostgreSQL con PostGIS para almacenar ubicaciones y consultas geograficas.
- Mapa interactivo con color por riesgo y tamano por variable climatica.
- Demostracion espacial por radio para encontrar ubicaciones cercanas a un punto.
- Comparacion entre ciudades o provincias.
- Seccion de metodologia y arquitectura dentro del propio dashboard.

## Arquitectura

```text
Open-Meteo API
      |
      v
Ingestor Python / Pandas
      |
      v
PostgreSQL + PostGIS
      |
      v
FastAPI
      |
      v
Streamlit Dashboard
```

## Despliegue en Streamlit Cloud

Streamlit Cloud debe apuntar al archivo:

```text
streamlit_app.py
```

Este archivo es una version autocontenida para la nube. Consulta Open-Meteo directamente y usa `st.cache_data(ttl=3600)` para refrescar datos cada hora cuando la app recibe trafico.

Archivos necesarios para Streamlit Cloud:

- `streamlit_app.py`
- `requirements.txt`
- `README.md`

Pasos:

1. Crear un repositorio en GitHub.
2. Subir los archivos del proyecto.
3. En Streamlit Community Cloud, crear una app nueva desde ese repositorio.
4. Seleccionar `streamlit_app.py` como main file.
5. Desplegar.

Nota: Streamlit Community Cloud instala dependencias Python desde `requirements.txt`. El modo Docker/PostGIS no corre dentro de Community Cloud; por eso existe `streamlit_app.py` como version lista para despliegue cloud.

## Que subir a GitHub

Para que el repositorio tenga funcionamiento completo, subir estos archivos y carpetas:

```text
.streamlit/
api/
dashboard/
ingestor/
.dockerignore
.env.example
.gitignore
Dockerfile
README.md
docker-compose.yml
init.sql
open_meteo_diario.csv
open_meteo_horario.csv
refresh_open_meteo_data.py
requirements.txt
streamlit_app.py
ETAPA_03_README.md
GUIA_DEMO_EN_VIVO.md
GUIA_PRESENTACION_FINAL.md
LAB_FASTAPI_README.md
open_meteo_spatial.ipynb
spatial.ipynb
schema_open_meteo_postgis.sql
trello_tareas_etapa_01.md
arquitectura_open_meteo_drawio.png
Etapa_01_Proyecto_Final_OpenMeteo.docx
```

No subir:

```text
.env
.git/
.agents/
__pycache__/
panama_corregimientos.geojson
overture_pois.csv
spatial.executed.ipynb
open_meteo_spatial.executed.ipynb
```

Los archivos pesados del taller original no son necesarios para desplegar el dashboard. El stack Docker usa los CSV de Open-Meteo incluidos y luego el ingestor actualiza la informacion desde la API.

## Ejecucion local completa con Docker

Este modo levanta todo el stack del proyecto:

- PostgreSQL/PostGIS
- pgAdmin
- FastAPI
- Streamlit
- Ingestor automatico de Open-Meteo cada hora

Comando:

```bash
docker compose up -d --build
```

URLs:

- Dashboard: http://localhost:8501
- API FastAPI: http://localhost:8000/docs
- pgAdmin: http://localhost:5051
- PostgreSQL local: `localhost:5433`

Credenciales por defecto:

- Base de datos: `d_movility`
- Usuario DB: `postgres`
- Password DB: `super_sc@@@`
- pgAdmin email: `admin@admin.com`
- pgAdmin password: `admin`

El archivo `.env` es opcional. Si se quiere personalizar credenciales, copiar `.env.example` a `.env` y editarlo.

## Verificacion rapida

```bash
docker compose ps
```

```bash
curl http://localhost:8000/health
```

```bash
curl http://localhost:8000/metadata
```

El endpoint `/metadata` debe mostrar la fuente Open-Meteo, el numero de ubicaciones cargadas, las fechas del pronostico y la ultima ingesta.

## Endpoints clave para la demo

- `GET /metadata`: estado de la ingesta y rango de fechas.
- `GET /locations`: ubicaciones con coordenadas.
- `GET /locations/radius?lat=8.9824&lon=-79.5199&dist_km=50`: consulta espacial por radio.
- `GET /weather/risk/locations`: riesgo climatico por ubicacion.
- `GET /weather/risk/provinces`: riesgo promedio por provincia.
- `GET /weather/alerts`: alertas automaticas.
- `GET /weather/insights`: resumen inteligente.
- `GET /weather/locations/{location}/best-hours`: mejores horarios para actividades exteriores.
- `GET /weather/map/geojson`: salida GeoJSON para mapas.

## Indice de riesgo climatico

El riesgo es un indicador propio del proyecto en escala de 0 a 100. Trabaja sobre el pronostico de cada ubicacion y combina:

- Lluvia acumulada: hasta 30 puntos.
- Probabilidad de lluvia: hasta 20 puntos.
- Temperatura elevada: hasta 15 puntos.
- Humedad alta: hasta 15 puntos.
- Viento: hasta 20 puntos.

Niveles:

- Bajo: condiciones estables.
- Moderado: requiere atencion.
- Alto: posible afectacion.
- Critico: prioridad operativa.

## Demostracion espacial

La parte espacial se muestra en dos lugares:

- API: `/locations/radius` usa PostGIS con `ST_DWithin` y `ST_Distance`.
- Dashboard: la pestana de mapa permite elegir un centro, definir un radio y visualizar las ubicaciones cercanas.

Esto demuestra que el proyecto no solo usa tablas climaticas, sino datos georreferenciados con consultas espaciales reales.

## Estructura del repositorio

```text
.
|-- api/
|   |-- main.py
|   |-- Dockerfile
|   |-- requirements.txt
|-- dashboard/
|   |-- app.py
|   |-- Dockerfile
|   |-- requirements.txt
|-- ingestor/
|   |-- Dockerfile
|   |-- requirements.txt
|-- init.sql
|-- refresh_open_meteo_data.py
|-- docker-compose.yml
|-- streamlit_app.py
|-- requirements.txt
|-- .env.example
|-- README.md
|-- GUIA_PRESENTACION_FINAL.md
|-- ETAPA_03_README.md
```

## Flujo recomendado para presentar

1. Abrir el dashboard en http://localhost:8501.
2. Mostrar el panorama: KPIs, ubicaciones, alertas e insights.
3. Explicar el indice de riesgo y sus variables.
4. Comparar dos o mas ciudades.
5. Mostrar la recomendacion de mejor horario.
6. Abrir el mapa y explicar color, tamano y riesgo.
7. Ejecutar la busqueda espacial por radio.
8. Abrir FastAPI en http://localhost:8000/docs y probar `/metadata`, `/weather/risk/locations` y `/locations/radius`.
9. Cerrar explicando la arquitectura: Open-Meteo, ingestor, PostGIS, FastAPI y Streamlit.
