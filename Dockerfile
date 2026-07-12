FROM postgis/postgis:16-3.4

COPY init.sql /docker-entrypoint-initdb.d/01-init.sql
COPY open_meteo_diario.csv /docker-entrypoint-initdb.d/open_meteo_diario.csv
COPY open_meteo_horario.csv /docker-entrypoint-initdb.d/open_meteo_horario.csv
