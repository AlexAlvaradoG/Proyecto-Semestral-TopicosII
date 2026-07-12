-- Etapa 01 - Proyecto Final
-- Caso de uso: Arquitectura y exposicion de datos geoespaciales de Open-Meteo API
-- Motor objetivo: PostgreSQL + PostGIS

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE SCHEMA IF NOT EXISTS weather_geo;
SET search_path TO weather_geo, public;

CREATE TABLE IF NOT EXISTS data_source (
    source_id BIGSERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    provider VARCHAR(120) NOT NULL,
    base_url TEXT NOT NULL,
    update_frequency VARCHAR(80) NOT NULL,
    license_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS location (
    location_id BIGSERIAL PRIMARY KEY,
    name VARCHAR(160) NOT NULL,
    province VARCHAR(120),
    district VARCHAR(120),
    corregimiento VARCHAR(120),
    latitude NUMERIC(9, 6) NOT NULL,
    longitude NUMERIC(9, 6) NOT NULL,
    geom GEOMETRY(POINT, 4326) NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT location_latitude_chk CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT location_longitude_chk CHECK (longitude BETWEEN -180 AND 180),
    CONSTRAINT location_unique_name_coords UNIQUE (name, latitude, longitude)
);

CREATE TABLE IF NOT EXISTS corregimiento_boundary (
    corregimiento_id BIGSERIAL PRIMARY KEY,
    province VARCHAR(120) NOT NULL,
    district VARCHAR(120),
    corregimiento VARCHAR(120) NOT NULL,
    geom GEOMETRY(MULTIPOLYGON, 4326) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT corregimiento_boundary_unique UNIQUE (province, district, corregimiento)
);

CREATE TABLE IF NOT EXISTS api_request (
    request_id BIGSERIAL PRIMARY KEY,
    source_id BIGINT NOT NULL REFERENCES data_source(source_id),
    location_id BIGINT NOT NULL REFERENCES location(location_id),
    endpoint TEXT NOT NULL,
    query_params JSONB NOT NULL,
    status_code INTEGER,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS weather_daily_forecast (
    daily_forecast_id BIGSERIAL PRIMARY KEY,
    location_id BIGINT NOT NULL REFERENCES location(location_id),
    request_id BIGINT NOT NULL REFERENCES api_request(request_id),
    forecast_date DATE NOT NULL,
    temperature_2m_max_c NUMERIC(5, 2),
    temperature_2m_min_c NUMERIC(5, 2),
    precipitation_sum_mm NUMERIC(8, 2),
    wind_speed_10m_max_kmh NUMERIC(8, 2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT weather_daily_forecast_unique UNIQUE (location_id, request_id, forecast_date)
);

CREATE TABLE IF NOT EXISTS weather_hourly_forecast (
    hourly_forecast_id BIGSERIAL PRIMARY KEY,
    location_id BIGINT NOT NULL REFERENCES location(location_id),
    request_id BIGINT NOT NULL REFERENCES api_request(request_id),
    forecast_timestamp TIMESTAMPTZ NOT NULL,
    temperature_2m_c NUMERIC(5, 2),
    relative_humidity_2m_pct NUMERIC(5, 2),
    precipitation_probability_pct NUMERIC(5, 2),
    precipitation_mm NUMERIC(8, 2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT weather_hourly_forecast_unique UNIQUE (location_id, request_id, forecast_timestamp)
);

CREATE INDEX IF NOT EXISTS idx_location_geom
    ON location USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_corregimiento_boundary_geom
    ON corregimiento_boundary USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_weather_daily_location_date
    ON weather_daily_forecast (location_id, forecast_date);

CREATE INDEX IF NOT EXISTS idx_weather_hourly_location_timestamp
    ON weather_hourly_forecast (location_id, forecast_timestamp);

CREATE INDEX IF NOT EXISTS idx_api_request_requested_at
    ON api_request (requested_at);

CREATE OR REPLACE VIEW vw_daily_forecast_by_corregimiento AS
SELECT
    cb.province,
    cb.district,
    cb.corregimiento,
    l.location_id,
    l.name AS location_name,
    d.forecast_date,
    d.temperature_2m_max_c,
    d.temperature_2m_min_c,
    d.precipitation_sum_mm,
    d.wind_speed_10m_max_kmh,
    l.geom AS location_geom,
    cb.geom AS corregimiento_geom
FROM weather_daily_forecast d
JOIN location l
    ON d.location_id = l.location_id
LEFT JOIN corregimiento_boundary cb
    ON ST_Within(l.geom, cb.geom);

INSERT INTO data_source (name, provider, base_url, update_frequency, license_url)
VALUES (
    'Open-Meteo Forecast API',
    'Open-Meteo',
    'https://api.open-meteo.com/v1/forecast',
    'Hourly and daily forecast updates',
    'https://open-meteo.com/en/license'
)
ON CONFLICT (name) DO NOTHING;
