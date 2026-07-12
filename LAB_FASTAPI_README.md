# Lab FastAPI - Proyecto Open-Meteo

Este laboratorio implementa una API con FastAPI conectada a PostgreSQL + PostGIS usando Docker. Los datos cargados corresponden al proyecto semestral basado en Open-Meteo API.

## Estructura creada

```text
Taller-Geospatial/
├── .env
├── docker-compose.yml
├── Dockerfile
├── init.sql
├── open_meteo_diario.csv
├── open_meteo_horario.csv
└── api/
    ├── Dockerfile
    ├── main.py
    └── requirements.txt
```

## Servicios

- PostgreSQL + PostGIS: `localhost:5433`
- pgAdmin: `http://localhost:5051`
- FastAPI Swagger UI: `http://localhost:8000/docs`

Nota: el PDF indica usar los puertos `5432` y `5050`, pero en esta maquina ya estaban ocupados. Por eso se publicaron como `5433` y `5051`. Dentro de Docker, PostgreSQL sigue usando `5432`.

## Credenciales

PostgreSQL:

- Database: `d_movility`
- User: `postgres`
- Password: `super_sc@@@`

pgAdmin:

- Email: `admin@admin.com`
- Password: `admin`

Para registrar el servidor en pgAdmin:

- Host: `db`
- Port: `5432`
- Maintenance database: `d_movility`
- Username: `postgres`
- Password: `super_sc@@@`

## Comandos

Levantar el laboratorio:

```bash
docker compose up -d --build
```

Ver estado:

```bash
docker compose ps
```

Detener servicios:

```bash
docker compose down
```

## Endpoints principales

Resumen meteorologico por ubicacion:

```text
GET http://localhost:8000/weather/locations/summary?limit=10
```

Pronostico diario por ubicacion:

```text
GET http://localhost:8000/weather/locations/Ciudad%20de%20Panama/daily?days=7
```

Endpoint de salud:

```text
GET http://localhost:8000/health
```

## Datos cargados

La base se inicializa automaticamente desde:

- `open_meteo_diario.csv`
- `open_meteo_horario.csv`

Conteos validados:

- `locations`: 11 registros
- `weather_daily_forecasts`: 77 registros
- `weather_hourly_forecasts`: 1848 registros
