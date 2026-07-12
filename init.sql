CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE data_sources (
    source_id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    provider VARCHAR(120) NOT NULL,
    base_url TEXT NOT NULL,
    update_frequency VARCHAR(80) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ingestion_runs (
    run_id SERIAL PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES data_sources(source_id),
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status VARCHAR(40) NOT NULL DEFAULT 'loaded',
    records_daily INTEGER NOT NULL DEFAULT 0,
    records_hourly INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE locations (
    location_id SERIAL PRIMARY KEY,
    name VARCHAR(160) NOT NULL,
    province VARCHAR(120),
    latitude NUMERIC(9, 6) NOT NULL,
    longitude NUMERIC(9, 6) NOT NULL,
    geom GEOMETRY(POINT, 4326) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT locations_unique UNIQUE (name, latitude, longitude)
);

CREATE TABLE corregimiento_boundaries (
    corregimiento_id SERIAL PRIMARY KEY,
    province VARCHAR(120) NOT NULL,
    district VARCHAR(120),
    corregimiento VARCHAR(120) NOT NULL,
    geom GEOMETRY(MULTIPOLYGON, 4326),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE api_requests (
    request_id SERIAL PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES data_sources(source_id),
    location_id INTEGER NOT NULL REFERENCES locations(location_id),
    api_url TEXT NOT NULL,
    query_params JSONB,
    status_code INTEGER NOT NULL DEFAULT 200,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT api_requests_unique UNIQUE (location_id, api_url)
);

CREATE TABLE weather_daily_forecasts (
    daily_forecast_id SERIAL PRIMARY KEY,
    location_id INTEGER NOT NULL REFERENCES locations(location_id),
    request_id INTEGER NOT NULL REFERENCES api_requests(request_id),
    forecast_date DATE NOT NULL,
    temperature_2m_max NUMERIC(5, 2),
    temperature_2m_min NUMERIC(5, 2),
    precipitation_sum NUMERIC(8, 2),
    wind_speed_10m_max NUMERIC(8, 2),
    source_label VARCHAR(120) NOT NULL DEFAULT 'Open-Meteo API',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT daily_forecasts_unique UNIQUE (location_id, request_id, forecast_date)
);

CREATE TABLE weather_hourly_forecasts (
    hourly_forecast_id SERIAL PRIMARY KEY,
    location_id INTEGER NOT NULL REFERENCES locations(location_id),
    request_id INTEGER NOT NULL REFERENCES api_requests(request_id),
    forecast_time TIMESTAMPTZ NOT NULL,
    temperature_2m NUMERIC(5, 2),
    relative_humidity_2m NUMERIC(5, 2),
    precipitation_probability NUMERIC(5, 2),
    precipitation NUMERIC(8, 2),
    source_label VARCHAR(120) NOT NULL DEFAULT 'Open-Meteo API',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT hourly_forecasts_unique UNIQUE (location_id, request_id, forecast_time)
);

CREATE TABLE weather_location_metrics (
    metric_id SERIAL PRIMARY KEY,
    location_id INTEGER NOT NULL REFERENCES locations(location_id),
    avg_temperature_max NUMERIC(5, 2),
    avg_temperature_min NUMERIC(5, 2),
    total_precipitation NUMERIC(8, 2),
    max_wind_speed NUMERIC(8, 2),
    forecast_days INTEGER NOT NULL,
    calculated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT weather_location_metrics_unique UNIQUE (location_id)
);

CREATE INDEX idx_locations_geom ON locations USING GIST (geom);
CREATE INDEX idx_corregimiento_boundaries_geom ON corregimiento_boundaries USING GIST (geom);
CREATE INDEX idx_daily_location_date ON weather_daily_forecasts (location_id, forecast_date);
CREATE INDEX idx_hourly_location_time ON weather_hourly_forecasts (location_id, forecast_time);

CREATE TEMP TABLE staging_daily (
    time TEXT,
    temperature_2m_max NUMERIC,
    temperature_2m_min NUMERIC,
    precipitation_sum NUMERIC,
    wind_speed_10m_max NUMERIC,
    fecha DATE,
    fuente TEXT,
    api_url TEXT,
    lugar TEXT,
    provincia TEXT,
    latitud NUMERIC,
    longitud NUMERIC
);

CREATE TEMP TABLE staging_hourly (
    time TEXT,
    temperature_2m NUMERIC,
    relative_humidity_2m NUMERIC,
    precipitation_probability NUMERIC,
    precipitation NUMERIC,
    fecha_hora TIMESTAMP,
    fuente TEXT,
    api_url TEXT,
    lugar TEXT,
    provincia TEXT,
    latitud NUMERIC,
    longitud NUMERIC
);

COPY staging_daily
FROM '/docker-entrypoint-initdb.d/open_meteo_diario.csv'
WITH (FORMAT csv, HEADER true);

COPY staging_hourly
FROM '/docker-entrypoint-initdb.d/open_meteo_horario.csv'
WITH (FORMAT csv, HEADER true);

INSERT INTO data_sources (name, provider, base_url, update_frequency)
VALUES (
    'Open-Meteo Forecast API',
    'Open-Meteo',
    'https://api.open-meteo.com/v1/forecast',
    'Hourly and daily forecast updates'
);

INSERT INTO locations (name, province, latitude, longitude, geom)
SELECT DISTINCT
    lugar,
    provincia,
    latitud,
    longitud,
    ST_SetSRID(ST_MakePoint(longitud, latitud), 4326)
FROM staging_daily;

INSERT INTO api_requests (source_id, location_id, api_url, query_params)
SELECT DISTINCT
    ds.source_id,
    l.location_id,
    sd.api_url,
    jsonb_build_object(
        'latitude', l.latitude,
        'longitude', l.longitude,
        'source', sd.fuente
    )
FROM staging_daily sd
JOIN locations l
    ON l.name = sd.lugar
   AND l.latitude = sd.latitud
   AND l.longitude = sd.longitud
CROSS JOIN data_sources ds
WHERE ds.name = 'Open-Meteo Forecast API';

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
SELECT
    l.location_id,
    ar.request_id,
    sd.fecha,
    sd.temperature_2m_max,
    sd.temperature_2m_min,
    sd.precipitation_sum,
    sd.wind_speed_10m_max,
    sd.fuente
FROM staging_daily sd
JOIN locations l
    ON l.name = sd.lugar
   AND l.latitude = sd.latitud
   AND l.longitude = sd.longitud
JOIN api_requests ar
    ON ar.location_id = l.location_id
   AND ar.api_url = sd.api_url;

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
SELECT
    l.location_id,
    ar.request_id,
    sh.fecha_hora AT TIME ZONE 'America/Panama',
    sh.temperature_2m,
    sh.relative_humidity_2m,
    sh.precipitation_probability,
    sh.precipitation,
    sh.fuente
FROM staging_hourly sh
JOIN locations l
    ON l.name = sh.lugar
   AND l.latitude = sh.latitud
   AND l.longitude = sh.longitud
JOIN api_requests ar
    ON ar.location_id = l.location_id
   AND ar.api_url = sh.api_url;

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

INSERT INTO ingestion_runs (
    source_id,
    finished_at,
    records_daily,
    records_hourly
)
SELECT
    ds.source_id,
    NOW(),
    (SELECT COUNT(*) FROM weather_daily_forecasts),
    (SELECT COUNT(*) FROM weather_hourly_forecasts)
FROM data_sources ds
WHERE ds.name = 'Open-Meteo Forecast API';
