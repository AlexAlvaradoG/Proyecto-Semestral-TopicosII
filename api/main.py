import os
from datetime import date, datetime
from decimal import Decimal

import psycopg2
from fastapi import FastAPI, HTTPException, Query
from psycopg2.extras import RealDictCursor


app = FastAPI(
    title="Open-Meteo Geospatial API",
    description=(
        "API REST del proyecto semestral para exponer pronosticos meteorologicos "
        "georreferenciados de Panama usando PostgreSQL/PostGIS."
    ),
    version="2.0.0",
)


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "d_movility"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", "super_sc@@@"),
        cursor_factory=RealDictCursor,
    )


def serialize(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def serialize_rows(rows):
    return [{key: serialize(value) for key, value in row.items()} for row in rows]


def run_query(query, params=None, fetch_one=False):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                if fetch_one:
                    row = cur.fetchone()
                    return serialize_rows([row])[0] if row else None
                return serialize_rows(cur.fetchall())
    except psycopg2.Error as exc:
        raise HTTPException(status_code=500, detail=f"Database query error: {exc}") from exc


def collection_response(data, **metadata):
    return {"count": len(data), **metadata, "data": data}


def risk_level(score):
    if score >= 75:
        return "Critico"
    if score >= 55:
        return "Alto"
    if score >= 30:
        return "Moderado"
    return "Bajo"


def risk_color(level):
    return {
        "Bajo": "#16a34a",
        "Moderado": "#f59e0b",
        "Alto": "#ea580c",
        "Critico": "#dc2626",
    }[level]


def calculate_climate_risk(row):
    precipitation = float(row.get("total_precipitation") or 0)
    rain_probability = float(row.get("max_precipitation_probability") or 0)
    temperature = float(row.get("max_temperature") or 0)
    humidity = float(row.get("avg_humidity") or 0)
    wind = float(row.get("max_wind_speed") or 0)

    precipitation_score = min(30, (precipitation / 50) * 30)
    probability_score = min(20, (rain_probability / 100) * 20)
    temperature_score = min(15, max(0, temperature - 32) * 5)
    humidity_score = min(15, max(0, humidity - 75) * 0.6)
    wind_score = min(20, (wind / 50) * 20)

    score = round(
        min(
            100,
            precipitation_score
            + probability_score
            + temperature_score
            + humidity_score
            + wind_score,
        ),
        1,
    )
    level = risk_level(score)

    reasons = []
    if precipitation >= 30:
        reasons.append("lluvia acumulada alta")
    elif precipitation >= 15:
        reasons.append("lluvia acumulada moderada")
    if rain_probability >= 70:
        reasons.append("alta probabilidad de lluvia")
    if temperature >= 34:
        reasons.append("temperatura extrema")
    elif temperature >= 32:
        reasons.append("temperatura elevada")
    if humidity >= 85:
        reasons.append("humedad muy alta")
    if wind >= 35:
        reasons.append("viento elevado")

    if not reasons:
        reasons.append("condiciones mayormente estables")

    enriched = dict(row)
    enriched.update(
        {
            "risk_score": score,
            "risk_level": level,
            "risk_color": risk_color(level),
            "risk_reasons": reasons,
            "risk_formula": (
                "0-30 lluvia acumulada, 0-20 probabilidad de lluvia, "
                "0-15 temperatura, 0-15 humedad, 0-20 viento"
            ),
        }
    )
    return enriched


def get_location_risk_rows():
    query = """
        WITH daily AS (
            SELECT
                location_id,
                ROUND(SUM(precipitation_sum), 2) AS total_precipitation,
                ROUND(MAX(temperature_2m_max), 2) AS max_temperature,
                ROUND(AVG(temperature_2m_max), 2) AS avg_temperature_max,
                ROUND(MAX(wind_speed_10m_max), 2) AS max_wind_speed,
                MIN(forecast_date) AS forecast_start,
                MAX(forecast_date) AS forecast_end
            FROM weather_daily_forecasts
            GROUP BY location_id
        ),
        hourly AS (
            SELECT
                location_id,
                ROUND(MAX(precipitation_probability), 2) AS max_precipitation_probability,
                ROUND(AVG(relative_humidity_2m), 2) AS avg_humidity
            FROM weather_hourly_forecasts
            GROUP BY location_id
        )
        SELECT
            l.location_id,
            l.name AS location,
            l.province,
            l.latitude,
            l.longitude,
            d.total_precipitation,
            d.max_temperature,
            d.avg_temperature_max,
            d.max_wind_speed,
            h.max_precipitation_probability,
            h.avg_humidity,
            d.forecast_start,
            d.forecast_end,
            ST_AsGeoJSON(l.geom)::json AS geometry
        FROM locations l
        JOIN daily d
            ON d.location_id = l.location_id
        JOIN hourly h
            ON h.location_id = l.location_id
        ORDER BY l.name;
    """
    return [calculate_climate_risk(row) for row in run_query(query)]


@app.get("/", tags=["Sistema"])
def root():
    return {
        "message": "Open-Meteo Geospatial API",
        "docs": "/docs",
        "version": app.version,
        "main_endpoints": [
            "/metadata",
            "/locations",
            "/locations/radius?lat=8.9824&lon=-79.5199&dist_km=50",
            "/weather/locations/summary",
            "/weather/provinces/summary",
            "/weather/extremes",
            "/weather/risk/locations",
            "/weather/risk/provinces",
            "/weather/alerts",
            "/weather/insights",
            "/weather/locations/{location_name}/best-hours",
            "/weather/locations/{location_name}/daily",
            "/weather/locations/{location_name}/hourly",
            "/weather/map/geojson",
        ],
    }


@app.get("/health", tags=["Sistema"])
def health_check():
    row = run_query("SELECT 1 AS ok;", fetch_one=True)
    return {"status": "ok", "database": row["ok"] == 1}


@app.get("/metadata", tags=["Sistema"])
def get_metadata():
    query = """
        SELECT
            ds.name AS source_name,
            ds.provider,
            ds.base_url,
            ds.update_frequency,
            ir.started_at,
            ir.finished_at,
            ir.status,
            ir.records_daily,
            ir.records_hourly,
            (SELECT COUNT(*) FROM locations) AS locations_count,
            (SELECT MIN(forecast_date) FROM weather_daily_forecasts) AS daily_start,
            (SELECT MAX(forecast_date) FROM weather_daily_forecasts) AS daily_end,
            (SELECT MIN(forecast_time) FROM weather_hourly_forecasts) AS hourly_start,
            (SELECT MAX(forecast_time) FROM weather_hourly_forecasts) AS hourly_end
        FROM data_sources ds
        LEFT JOIN ingestion_runs ir
            ON ir.source_id = ds.source_id
        ORDER BY ir.started_at DESC
        LIMIT 1;
    """
    row = run_query(query, fetch_one=True)
    if not row:
        raise HTTPException(status_code=404, detail="No hay metadata de ingesta disponible.")
    return row


@app.get("/locations", tags=["Ubicaciones"])
def get_locations(
    province: str | None = Query(default=None, description="Filtrar por provincia."),
):
    query = """
        SELECT
            location_id,
            name,
            province,
            latitude,
            longitude,
            ST_AsGeoJSON(geom)::json AS geometry
        FROM locations
        WHERE (%s IS NULL OR LOWER(province) = LOWER(%s))
        ORDER BY province, name;
    """
    rows = run_query(query, (province, province))
    return collection_response(rows, province=province)


@app.get("/locations/radius", tags=["Ubicaciones"])
def get_locations_by_radius(
    lat: float = Query(..., ge=-90, le=90, description="Latitud del punto central."),
    lon: float = Query(..., ge=-180, le=180, description="Longitud del punto central."),
    dist_km: float = Query(default=50, gt=0, le=500, description="Radio de busqueda en kilometros."),
):
    query = """
        WITH center_point AS (
            SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography AS geog
        )
        SELECT
            l.location_id,
            l.name,
            l.province,
            l.latitude,
            l.longitude,
            ROUND((ST_Distance(l.geom::geography, cp.geog) / 1000)::numeric, 2) AS distance_km,
            m.avg_temperature_max,
            m.total_precipitation,
            m.max_wind_speed,
            ST_AsGeoJSON(l.geom)::json AS geometry
        FROM locations l
        CROSS JOIN center_point cp
        LEFT JOIN weather_location_metrics m
            ON m.location_id = l.location_id
        WHERE ST_DWithin(l.geom::geography, cp.geog, %s)
        ORDER BY ST_Distance(l.geom::geography, cp.geog), l.name;
    """
    rows = run_query(query, (lon, lat, dist_km * 1000))
    return collection_response(rows, center={"latitude": lat, "longitude": lon}, radius_km=dist_km)


@app.get("/locations/{location_name}", tags=["Ubicaciones"])
def get_location_detail(location_name: str):
    query = """
        SELECT
            l.location_id,
            l.name,
            l.province,
            l.latitude,
            l.longitude,
            ST_AsGeoJSON(l.geom)::json AS geometry,
            m.avg_temperature_max,
            m.avg_temperature_min,
            m.total_precipitation,
            m.max_wind_speed,
            m.forecast_days,
            m.calculated_at
        FROM locations l
        LEFT JOIN weather_location_metrics m
            ON m.location_id = l.location_id
        WHERE LOWER(l.name) = LOWER(%s);
    """
    row = run_query(query, (location_name,), fetch_one=True)
    if not row:
        raise HTTPException(status_code=404, detail=f"No existe la ubicacion '{location_name}'.")
    return row


@app.get("/weather/locations/summary", tags=["Clima"])
def get_weather_summary(
    limit: int = Query(default=20, ge=1, le=100, description="Cantidad maxima de ubicaciones a mostrar."),
    order_by: str = Query(
        default="precipitation",
        pattern="^(precipitation|temperature|wind|location)$",
        description="Orden: precipitation, temperature, wind o location.",
    ),
):
    order_options = {
        "precipitation": "m.total_precipitation DESC, l.name",
        "temperature": "m.avg_temperature_max DESC, l.name",
        "wind": "m.max_wind_speed DESC, l.name",
        "location": "l.name ASC",
    }
    query = f"""
        SELECT
            l.location_id,
            l.name AS location,
            l.province,
            l.latitude,
            l.longitude,
            ST_AsGeoJSON(l.geom)::json AS geometry,
            m.avg_temperature_max,
            m.avg_temperature_min,
            m.total_precipitation,
            m.max_wind_speed,
            m.forecast_days,
            m.calculated_at
        FROM weather_location_metrics m
        JOIN locations l
            ON l.location_id = m.location_id
        ORDER BY {order_options[order_by]}
        LIMIT %s;
    """
    rows = run_query(query, (limit,))
    return collection_response(rows, source="Open-Meteo API", order_by=order_by)


@app.get("/weather/provinces/summary", tags=["Clima"])
def get_province_summary():
    query = """
        SELECT
            l.province,
            COUNT(*) AS locations_count,
            ROUND(AVG(m.avg_temperature_max), 2) AS avg_temperature_max,
            ROUND(AVG(m.avg_temperature_min), 2) AS avg_temperature_min,
            ROUND(AVG(m.total_precipitation), 2) AS avg_total_precipitation,
            ROUND(MAX(m.total_precipitation), 2) AS max_total_precipitation,
            ROUND(MAX(m.max_wind_speed), 2) AS max_wind_speed
        FROM weather_location_metrics m
        JOIN locations l
            ON l.location_id = m.location_id
        GROUP BY l.province
        ORDER BY avg_total_precipitation DESC, l.province;
    """
    rows = run_query(query)
    return collection_response(rows, source="Open-Meteo API")


@app.get("/weather/extremes", tags=["Clima"])
def get_weather_extremes():
    query = """
        WITH hottest AS (
            SELECT l.name, l.province, d.forecast_date, d.temperature_2m_max AS value
            FROM weather_daily_forecasts d
            JOIN locations l ON l.location_id = d.location_id
            ORDER BY d.temperature_2m_max DESC
            LIMIT 1
        ),
        rainiest AS (
            SELECT l.name, l.province, d.forecast_date, d.precipitation_sum AS value
            FROM weather_daily_forecasts d
            JOIN locations l ON l.location_id = d.location_id
            ORDER BY d.precipitation_sum DESC
            LIMIT 1
        ),
        windiest AS (
            SELECT l.name, l.province, d.forecast_date, d.wind_speed_10m_max AS value
            FROM weather_daily_forecasts d
            JOIN locations l ON l.location_id = d.location_id
            ORDER BY d.wind_speed_10m_max DESC
            LIMIT 1
        )
        SELECT 'hottest_day' AS metric, * FROM hottest
        UNION ALL
        SELECT 'rainiest_day' AS metric, * FROM rainiest
        UNION ALL
        SELECT 'windiest_day' AS metric, * FROM windiest;
    """
    rows = run_query(query)
    return collection_response(rows, source="Open-Meteo API")


@app.get("/weather/risk/locations", tags=["Riesgo"])
def get_location_risk(
    min_level: str | None = Query(
        default=None,
        pattern="^(Bajo|Moderado|Alto|Critico)$",
        description="Filtrar por nivel minimo exacto: Bajo, Moderado, Alto o Critico.",
    )
):
    rows = get_location_risk_rows()
    if min_level:
        rows = [row for row in rows if row["risk_level"] == min_level]
    rows = sorted(rows, key=lambda row: row["risk_score"], reverse=True)
    return collection_response(rows, source="Open-Meteo API")


@app.get("/weather/risk/provinces", tags=["Riesgo"])
def get_province_risk():
    location_rows = get_location_risk_rows()
    grouped = {}
    for row in location_rows:
        province = row["province"] or "Sin provincia"
        grouped.setdefault(province, []).append(row)

    province_rows = []
    for province, rows in grouped.items():
        avg_score = round(sum(row["risk_score"] for row in rows) / len(rows), 1)
        max_row = max(rows, key=lambda row: row["risk_score"])
        level = risk_level(avg_score)
        province_rows.append(
            {
                "province": province,
                "locations_count": len(rows),
                "avg_risk_score": avg_score,
                "risk_level": level,
                "risk_color": risk_color(level),
                "highest_risk_location": max_row["location"],
                "highest_risk_score": max_row["risk_score"],
                "avg_total_precipitation": round(
                    sum(float(row["total_precipitation"] or 0) for row in rows) / len(rows),
                    2,
                ),
                "avg_max_temperature": round(
                    sum(float(row["max_temperature"] or 0) for row in rows) / len(rows),
                    2,
                ),
                "avg_humidity": round(sum(float(row["avg_humidity"] or 0) for row in rows) / len(rows), 2),
                "max_wind_speed": max(float(row["max_wind_speed"] or 0) for row in rows),
            }
        )

    province_rows = sorted(province_rows, key=lambda row: row["avg_risk_score"], reverse=True)
    return collection_response(province_rows, source="Open-Meteo API")


@app.get("/weather/alerts", tags=["Riesgo"])
def get_weather_alerts():
    rows = get_location_risk_rows()
    alerts = []

    for row in rows:
        checks = [
            (
                row["total_precipitation"] >= 30,
                "Lluvia alta",
                "Alto",
                f"Se esperan {row['total_precipitation']} mm acumulados en el periodo.",
            ),
            (
                row["max_precipitation_probability"] >= 75,
                "Probabilidad alta de lluvia",
                "Moderado",
                f"La probabilidad de lluvia llega a {row['max_precipitation_probability']}%.",
            ),
            (
                row["max_temperature"] >= 34,
                "Temperatura extrema",
                "Alto",
                f"La temperatura maxima alcanza {row['max_temperature']} C.",
            ),
            (
                row["avg_humidity"] >= 85,
                "Humedad muy alta",
                "Moderado",
                f"La humedad promedio llega a {row['avg_humidity']}%.",
            ),
            (
                row["max_wind_speed"] >= 35,
                "Viento elevado",
                "Alto",
                f"El viento maximo alcanza {row['max_wind_speed']} km/h.",
            ),
            (
                row["risk_score"] >= 75,
                "Riesgo climatico critico",
                "Critico",
                f"El indice compuesto de riesgo es {row['risk_score']}/100.",
            ),
        ]

        for condition, alert_type, severity, message in checks:
            if condition:
                alerts.append(
                    {
                        "location": row["location"],
                        "province": row["province"],
                        "alert_type": alert_type,
                        "severity": severity,
                        "message": message,
                        "risk_score": row["risk_score"],
                        "risk_level": row["risk_level"],
                    }
                )

    severity_order = {"Critico": 0, "Alto": 1, "Moderado": 2, "Bajo": 3}
    alerts = sorted(alerts, key=lambda row: (severity_order[row["severity"]], -row["risk_score"], row["location"]))
    return collection_response(alerts, source="Open-Meteo API")


@app.get("/weather/insights", tags=["Riesgo"])
def get_weather_insights():
    risk_rows = get_location_risk_rows()
    alerts = get_weather_alerts()["data"]
    province_rows = get_province_risk()["data"]

    highest_risk = max(risk_rows, key=lambda row: row["risk_score"])
    rainiest = max(risk_rows, key=lambda row: float(row["total_precipitation"] or 0))
    hottest = max(risk_rows, key=lambda row: float(row["max_temperature"] or 0))
    windiest = max(risk_rows, key=lambda row: float(row["max_wind_speed"] or 0))
    highest_province = province_rows[0] if province_rows else None

    headlines = [
        f"Mayor riesgo: {highest_risk['location']} con nivel {highest_risk['risk_level']} ({highest_risk['risk_score']}/100).",
        f"Mayor lluvia acumulada: {rainiest['location']} con {rainiest['total_precipitation']} mm.",
        f"Temperatura mas alta: {hottest['location']} con {hottest['max_temperature']} C.",
        f"Viento mas elevado: {windiest['location']} con {windiest['max_wind_speed']} km/h.",
    ]
    if highest_province:
        headlines.append(
            f"Provincia con mayor riesgo promedio: {highest_province['province']} "
            f"({highest_province['avg_risk_score']}/100)."
        )
    if alerts:
        headlines.append(f"Hay {len(alerts)} alertas automaticas activas segun las reglas definidas.")
    else:
        headlines.append("No se detectan alertas automaticas activas con los umbrales actuales.")

    return {
        "source": "Open-Meteo API",
        "summary": " ".join(headlines),
        "headlines": headlines,
        "top_risk_location": highest_risk,
        "alerts_count": len(alerts),
    }


@app.get("/weather/locations/{location_name}/best-hours", tags=["Riesgo"])
def get_best_outdoor_hours(
    location_name: str,
    hours: int = Query(default=48, ge=6, le=168, description="Cantidad de horas futuras a evaluar."),
):
    query = """
        SELECT
            l.name AS location,
            l.province,
            h.forecast_time,
            h.temperature_2m,
            h.relative_humidity_2m,
            h.precipitation_probability,
            h.precipitation
        FROM weather_hourly_forecasts h
        JOIN locations l
            ON l.location_id = h.location_id
        WHERE LOWER(l.name) = LOWER(%s)
            AND h.forecast_time >= NOW()
        ORDER BY h.forecast_time
        LIMIT %s;
    """
    rows = run_query(query, (location_name, hours))
    if not rows:
        raise HTTPException(status_code=404, detail=f"No hay datos horarios para '{location_name}'.")

    scored = []
    for row in rows:
        temperature = float(row["temperature_2m"] or 0)
        humidity = float(row["relative_humidity_2m"] or 0)
        rain_probability = float(row["precipitation_probability"] or 0)
        precipitation = float(row["precipitation"] or 0)

        temperature_penalty = abs(temperature - 27) * 3
        humidity_penalty = max(0, humidity - 75) * 0.6
        rain_penalty = rain_probability * 0.55 + precipitation * 25
        outdoor_score = round(max(0, 100 - temperature_penalty - humidity_penalty - rain_penalty), 1)

        if outdoor_score >= 80:
            recommendation = "Excelente"
        elif outdoor_score >= 65:
            recommendation = "Buena"
        elif outdoor_score >= 45:
            recommendation = "Aceptable"
        else:
            recommendation = "Evitar"

        reasons = []
        if rain_probability >= 60 or precipitation > 0:
            reasons.append("posible lluvia")
        if temperature >= 32:
            reasons.append("calor elevado")
        if humidity >= 85:
            reasons.append("humedad alta")
        if not reasons:
            reasons.append("condiciones favorables")

        scored.append(
            {
                **row,
                "outdoor_score": outdoor_score,
                "recommendation": recommendation,
                "reasons": reasons,
            }
        )

    scored = sorted(scored, key=lambda row: row["outdoor_score"], reverse=True)
    return collection_response(scored[:10], source="Open-Meteo API", location=location_name)


@app.get("/weather/locations/{location_name}/daily", tags=["Clima"])
def get_daily_forecast(
    location_name: str,
    days: int = Query(default=7, ge=1, le=14, description="Cantidad de dias de pronostico a mostrar."),
):
    query = """
        SELECT
            l.name AS location,
            l.province,
            d.forecast_date,
            d.temperature_2m_max,
            d.temperature_2m_min,
            ROUND((d.temperature_2m_max + d.temperature_2m_min) / 2, 2) AS temperature_2m_avg,
            d.precipitation_sum,
            d.wind_speed_10m_max,
            d.source_label
        FROM weather_daily_forecasts d
        JOIN locations l
            ON l.location_id = d.location_id
        WHERE LOWER(l.name) = LOWER(%s)
        ORDER BY d.forecast_date
        LIMIT %s;
    """
    rows = run_query(query, (location_name, days))
    if not rows:
        raise HTTPException(status_code=404, detail=f"No hay pronosticos para '{location_name}'.")
    return collection_response(rows, source="Open-Meteo API", location=location_name)


@app.get("/weather/locations/{location_name}/hourly", tags=["Clima"])
def get_hourly_forecast(
    location_name: str,
    hours: int = Query(default=24, ge=1, le=168, description="Cantidad de horas a mostrar."),
):
    query = """
        SELECT
            l.name AS location,
            l.province,
            h.forecast_time,
            h.temperature_2m,
            h.relative_humidity_2m,
            h.precipitation_probability,
            h.precipitation,
            h.source_label
        FROM weather_hourly_forecasts h
        JOIN locations l
            ON l.location_id = h.location_id
        WHERE LOWER(l.name) = LOWER(%s)
        ORDER BY h.forecast_time
        LIMIT %s;
    """
    rows = run_query(query, (location_name, hours))
    if not rows:
        raise HTTPException(status_code=404, detail=f"No hay datos horarios para '{location_name}'.")
    return collection_response(rows, source="Open-Meteo API", location=location_name)


@app.get("/weather/map/geojson", tags=["Mapa"])
def get_weather_geojson(
    metric: str = Query(
        default="total_precipitation",
        pattern="^(total_precipitation|avg_temperature_max|avg_temperature_min|max_wind_speed)$",
        description="Metrica a incluir en las propiedades GeoJSON.",
    )
):
    query = """
        SELECT
            json_build_object(
                'type', 'FeatureCollection',
                'features', COALESCE(json_agg(
                    json_build_object(
                        'type', 'Feature',
                        'geometry', ST_AsGeoJSON(l.geom)::json,
                        'properties', json_build_object(
                            'location_id', l.location_id,
                            'location', l.name,
                            'province', l.province,
                            'latitude', l.latitude,
                            'longitude', l.longitude,
                            'avg_temperature_max', m.avg_temperature_max,
                            'avg_temperature_min', m.avg_temperature_min,
                            'total_precipitation', m.total_precipitation,
                            'max_wind_speed', m.max_wind_speed,
                            'selected_metric', %s,
                            'selected_value',
                                CASE
                                    WHEN %s = 'avg_temperature_max' THEN m.avg_temperature_max
                                    WHEN %s = 'avg_temperature_min' THEN m.avg_temperature_min
                                    WHEN %s = 'max_wind_speed' THEN m.max_wind_speed
                                    ELSE m.total_precipitation
                                END
                        )
                    )
                ), '[]'::json)
            ) AS geojson
        FROM locations l
        LEFT JOIN weather_location_metrics m
            ON m.location_id = l.location_id;
    """
    row = run_query(query, (metric, metric, metric, metric), fetch_one=True)
    return row["geojson"]
