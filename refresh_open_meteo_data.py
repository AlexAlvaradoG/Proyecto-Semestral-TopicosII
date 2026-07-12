import json
import os
import time
import argparse
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd
import psycopg2
from psycopg2.extras import Json, execute_values


API_URL = "https://api.open-meteo.com/v1/forecast"
ZONA_HORARIA = "America/Panama"
DIAS_PRONOSTICO = 7

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "dbname": os.getenv("POSTGRES_DB", "d_movility"),
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASSWORD", "super_sc@@@"),
}

UBICACIONES = [
    {"lugar": "Ciudad de Panama", "provincia": "Panama", "latitud": 8.9824, "longitud": -79.5199},
    {"lugar": "San Miguelito", "provincia": "Panama", "latitud": 9.0330, "longitud": -79.5000},
    {"lugar": "La Chorrera", "provincia": "Panama Oeste", "latitud": 8.8796, "longitud": -79.7833},
    {"lugar": "Arraijan", "provincia": "Panama Oeste", "latitud": 8.9519, "longitud": -79.6601},
    {"lugar": "Capira", "provincia": "Panama Oeste", "latitud": 8.7561, "longitud": -79.8796},
    {"lugar": "Colon", "provincia": "Colon", "latitud": 9.3592, "longitud": -79.9014},
    {"lugar": "Portobelo", "provincia": "Colon", "latitud": 9.5530, "longitud": -79.6542},
    {"lugar": "David", "provincia": "Chiriqui", "latitud": 8.4273, "longitud": -82.4309},
    {"lugar": "Boquete", "provincia": "Chiriqui", "latitud": 8.7802, "longitud": -82.4414},
    {"lugar": "Volcan", "provincia": "Chiriqui", "latitud": 8.7716, "longitud": -82.6384},
    {"lugar": "Santiago", "provincia": "Veraguas", "latitud": 8.1004, "longitud": -80.9832},
    {"lugar": "Sona", "provincia": "Veraguas", "latitud": 8.0122, "longitud": -81.3216},
    {"lugar": "Chitre", "provincia": "Herrera", "latitud": 7.9608, "longitud": -80.4294},
    {"lugar": "Ocu", "provincia": "Herrera", "latitud": 7.9441, "longitud": -80.7790},
    {"lugar": "Penonome", "provincia": "Cocle", "latitud": 8.5189, "longitud": -80.3573},
    {"lugar": "El Valle de Anton", "provincia": "Cocle", "latitud": 8.6005, "longitud": -80.1310},
    {"lugar": "Las Tablas", "provincia": "Los Santos", "latitud": 7.7647, "longitud": -80.2748},
    {"lugar": "Pedasi", "provincia": "Los Santos", "latitud": 7.5303, "longitud": -80.0260},
    {"lugar": "Bocas del Toro", "provincia": "Bocas del Toro", "latitud": 9.3403, "longitud": -82.2420},
    {"lugar": "Changuinola", "provincia": "Bocas del Toro", "latitud": 9.4300, "longitud": -82.5200},
    {"lugar": "Meteti", "provincia": "Darien", "latitud": 8.4991, "longitud": -77.9787},
    {"lugar": "Yaviza", "provincia": "Darien", "latitud": 8.1586, "longitud": -77.6922},
    {"lugar": "Chepo", "provincia": "Panama", "latitud": 9.1702, "longitud": -79.1008},
    {"lugar": "Taboga", "provincia": "Panama", "latitud": 8.7940, "longitud": -79.5547},
    {"lugar": "Guna Yala", "provincia": "Guna Yala", "latitud": 9.5550, "longitud": -78.9470},
]


def consultar_open_meteo(ubicacion):
    params = {
        "latitude": ubicacion["latitud"],
        "longitude": ubicacion["longitud"],
        "hourly": "temperature_2m,relative_humidity_2m,precipitation_probability,precipitation",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
        "timezone": ZONA_HORARIA,
        "forecast_days": DIAS_PRONOSTICO,
    }
    url = f"{API_URL}?{urlencode(params)}"

    data = None
    last_error = None
    for attempt in range(1, 5):
        try:
            request = Request(url, headers={"User-Agent": "Taller-Geospatial-OpenMeteo/1.0"})
            with urlopen(request, timeout=30) as respuesta:
                data = json.loads(respuesta.read().decode("utf-8"))
            break
        except Exception as exc:
            last_error = exc
            wait_seconds = min(5 * attempt, 20)
            print(
                f"Intento {attempt}/4 fallido para {ubicacion['lugar']}: {exc}. "
                f"Reintentando en {wait_seconds}s...",
                flush=True,
            )
            time.sleep(wait_seconds)

    if data is None:
        raise RuntimeError(f"No se pudo consultar Open-Meteo para {ubicacion['lugar']}: {last_error}")

    if data.get("error"):
        raise RuntimeError(data.get("reason", "Open-Meteo devolvio un error sin detalle"))

    diario = pd.DataFrame(data["daily"])
    diario["fecha"] = pd.to_datetime(diario["time"]).dt.date

    horario = pd.DataFrame(data["hourly"])
    horario["fecha_hora"] = pd.to_datetime(horario["time"])

    for tabla in (diario, horario):
        tabla["fuente"] = "Open-Meteo API"
        tabla["api_url"] = url
        tabla["lugar"] = ubicacion["lugar"]
        tabla["provincia"] = ubicacion["provincia"]
        tabla["latitud"] = ubicacion["latitud"]
        tabla["longitud"] = ubicacion["longitud"]

    return diario, horario, url


def obtener_datos_actuales():
    diarios = []
    horarios = []
    urls = {}

    for ubicacion in UBICACIONES:
        diario, horario, url = consultar_open_meteo(ubicacion)
        diarios.append(diario)
        horarios.append(horario)
        urls[ubicacion["lugar"]] = url
        time.sleep(0.5)

    df_diario = pd.concat(diarios, ignore_index=True)
    df_horario = pd.concat(horarios, ignore_index=True)

    df_diario.to_csv("open_meteo_diario.csv", index=False)
    df_horario.to_csv("open_meteo_horario.csv", index=False)

    return df_diario, df_horario, urls


def refrescar_postgres(df_diario, df_horario, urls):
    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO data_sources (name, provider, base_url, update_frequency)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (name) DO UPDATE
                SET provider = EXCLUDED.provider,
                    base_url = EXCLUDED.base_url,
                    update_frequency = EXCLUDED.update_frequency
                RETURNING source_id;
                """,
                (
                    "Open-Meteo Forecast API",
                    "Open-Meteo",
                    API_URL,
                    "Hourly and daily forecast updates",
                ),
            )
            source_id = cur.fetchone()[0]

            cur.execute(
                """
                TRUNCATE TABLE
                    ingestion_runs,
                    weather_location_metrics,
                    weather_hourly_forecasts,
                    weather_daily_forecasts,
                    api_requests,
                    locations
                RESTART IDENTITY CASCADE;
                """
            )

            location_rows = [
                (
                    item["lugar"],
                    item["provincia"],
                    item["latitud"],
                    item["longitud"],
                    item["longitud"],
                    item["latitud"],
                )
                for item in UBICACIONES
            ]
            execute_values(
                cur,
                """
                INSERT INTO locations (name, province, latitude, longitude, geom)
                VALUES %s
                RETURNING location_id, name;
                """,
                location_rows,
                template="(%s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))",
            )
            location_ids = {name: location_id for location_id, name in cur.fetchall()}

            request_rows = [
                (
                    source_id,
                    location_ids[item["lugar"]],
                    urls[item["lugar"]],
                    Json(
                        {
                            "latitude": item["latitud"],
                            "longitude": item["longitud"],
                            "timezone": ZONA_HORARIA,
                            "forecast_days": DIAS_PRONOSTICO,
                        }
                    ),
                )
                for item in UBICACIONES
            ]
            execute_values(
                cur,
                """
                INSERT INTO api_requests (source_id, location_id, api_url, query_params)
                VALUES %s
                RETURNING request_id, location_id;
                """,
                request_rows,
            )
            request_ids = {location_id: request_id for request_id, location_id in cur.fetchall()}

            daily_rows = []
            for row in df_diario.itertuples(index=False):
                location_id = location_ids[row.lugar]
                daily_rows.append(
                    (
                        location_id,
                        request_ids[location_id],
                        row.fecha,
                        row.temperature_2m_max,
                        row.temperature_2m_min,
                        row.precipitation_sum,
                        row.wind_speed_10m_max,
                        row.fuente,
                    )
                )
            execute_values(
                cur,
                """
                INSERT INTO weather_daily_forecasts (
                    location_id,
                    request_id,
                    forecast_date,
                    temperature_2m_max,
                    temperature_2m_min,
                    precipitation_sum,
                    wind_speed_10m_max,
                    source_label
                )
                VALUES %s;
                """,
                daily_rows,
            )

            hourly_rows = []
            for row in df_horario.itertuples(index=False):
                location_id = location_ids[row.lugar]
                hourly_rows.append(
                    (
                        location_id,
                        request_ids[location_id],
                        row.fecha_hora.to_pydatetime(),
                        row.temperature_2m,
                        row.relative_humidity_2m,
                        row.precipitation_probability,
                        row.precipitation,
                        row.fuente,
                    )
                )
            execute_values(
                cur,
                """
                INSERT INTO weather_hourly_forecasts (
                    location_id,
                    request_id,
                    forecast_time,
                    temperature_2m,
                    relative_humidity_2m,
                    precipitation_probability,
                    precipitation,
                    source_label
                )
                VALUES %s;
                """,
                hourly_rows,
            )

            cur.execute(
                """
                INSERT INTO weather_location_metrics (
                    location_id,
                    avg_temperature_max,
                    avg_temperature_min,
                    total_precipitation,
                    max_wind_speed,
                    forecast_days
                )
                SELECT
                    location_id,
                    ROUND(AVG(temperature_2m_max), 2),
                    ROUND(AVG(temperature_2m_min), 2),
                    ROUND(SUM(precipitation_sum), 2),
                    ROUND(MAX(wind_speed_10m_max), 2),
                    COUNT(*)
                FROM weather_daily_forecasts
                GROUP BY location_id;
                """
            )

            cur.execute(
                """
                INSERT INTO ingestion_runs (
                    source_id,
                    started_at,
                    finished_at,
                    status,
                    records_daily,
                    records_hourly
                )
                VALUES (%s, %s, NOW(), %s, %s, %s);
                """,
                (
                    source_id,
                    datetime.now(),
                    "refreshed",
                    len(df_diario),
                    len(df_horario),
                ),
            )


def run_refresh():
    diario, horario, api_urls = obtener_datos_actuales()
    refrescar_postgres(diario, horario, api_urls)
    print(f"CSV diario actualizado: {diario['fecha'].min()} a {diario['fecha'].max()} ({len(diario)} registros)")
    print(
        "CSV horario actualizado: "
        f"{horario['fecha_hora'].min()} a {horario['fecha_hora'].max()} ({len(horario)} registros)"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Refresca datos de Open-Meteo en PostgreSQL/PostGIS.")
    parser.add_argument("--loop", action="store_true", help="Ejecuta el refresco de forma continua.")
    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=3600,
        help="Intervalo entre refrescos cuando se usa --loop.",
    )
    args = parser.parse_args()

    if args.loop:
        while True:
            try:
                run_refresh()
            except Exception as exc:
                print(f"Error durante refresco Open-Meteo: {exc}", flush=True)
                retry_wait = min(300, args.interval_seconds)
                print(f"Reintentando ciclo completo en {retry_wait} segundos...", flush=True)
                time.sleep(retry_wait)
                continue
            print(f"Esperando {args.interval_seconds} segundos para el siguiente refresco...", flush=True)
            time.sleep(args.interval_seconds)
    else:
        run_refresh()
