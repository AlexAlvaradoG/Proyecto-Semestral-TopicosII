# Guia de Presentacion Final - Proyecto Semestral

## Objetivo del proyecto

El proyecto implementa un flujo de datos end-to-end para monitoreo climatico geoespacial en Panama. La solucion toma datos dinamicos desde Open-Meteo API, los almacena en PostgreSQL/PostGIS, los expone mediante FastAPI y los convierte en informacion de negocio en un dashboard de Streamlit.

## Orden recomendado para la demo de 8 minutos

### 1. Gestion del proyecto

Mostrar Trello brevemente.

Mensaje sugerido:

> Dividimos el proyecto por capas: arquitectura, base de datos, ingesta, API, dashboard y validacion. Cada tarea esta asociada al flujo end-to-end del dato.

### 2. Arquitectura

Mostrar `arquitectura_open_meteo_drawio.png`.

Mensaje sugerido:

> La arquitectura parte de Open-Meteo API. Luego el servicio de ingesta consulta los datos, PostgreSQL/PostGIS los almacena con componente espacial, FastAPI los expone y Streamlit los presenta al usuario final.

### 3. Infraestructura Docker

Comando:

```bash
docker compose ps
```

Servicios a mencionar:

- `postgres_postgis_db`: almacenamiento relacional y espacial.
- `fastapi_app`: API REST y Swagger.
- `streamlit_dashboard`: dashboard de negocio.
- `pgadmin_lab`: inspeccion de la base.
- `open_meteo_ingestor`: refresco automatico cada hora.

### 4. Ingesta y actualizacion

Mostrar logs:

```bash
docker compose logs --tail=50 ingestor
```

Mensaje sugerido:

> El ingestor consulta Open-Meteo al iniciar y luego cada hora. Actualmente tenemos 25 ubicaciones, 175 registros diarios y 4200 registros horarios para el rango de pronostico activo.

### 5. API FastAPI

Abrir:

```text
http://localhost:8000/docs
```

Endpoints recomendados para mostrar:

```text
/metadata
/weather/risk/locations
/weather/alerts
/weather/insights
/weather/locations/Ciudad%20de%20Panama/best-hours?hours=48
/locations/radius?lat=8.9824&lon=-79.5199&dist_km=50
```

Mensaje sugerido:

> La API no solo devuelve datos crudos. Tambien calcula riesgo climatico, alertas, insights y mejores horarios para actividades exteriores.

### 6. Dashboard Streamlit

Abrir:

```text
http://localhost:8501
```

Orden de pestañas:

1. Panorama: explicar objetivo, KPIs e insights.
2. Riesgo y alertas: explicar formula 0-100.
3. Comparar: comparar ciudades seleccionadas.
4. Mejor horario: mostrar recomendacion para actividades exteriores.
5. Mapa: demostrar colores por riesgo y puntos geoespaciales.
6. Metodologia: explicar fuente, almacenamiento, procesamiento y visualizacion.
7. Datos: mostrar trazabilidad y descargas.

## Explicacion del indice de riesgo

El indice de riesgo es un indicador propio del proyecto. No viene directamente de Open-Meteo. Se calcula en FastAPI usando datos diarios y horarios almacenados en PostGIS.

Variables usadas:

- Lluvia acumulada.
- Probabilidad maxima de lluvia.
- Temperatura maxima.
- Humedad promedio.
- Velocidad maxima del viento.

Escala:

- Bajo: menor de 30.
- Moderado: 30 a 54.9.
- Alto: 55 a 74.9.
- Critico: 75 o mas.

Mensaje sugerido:

> El riesgo sirve para priorizar ubicaciones. En vez de que el usuario tenga que interpretar cinco variables por separado, el sistema resume la condicion climatica en un puntaje y explica los motivos.

## Cierre sugerido

> El valor del proyecto es que integra todo el ciclo del dato: extraccion desde una API externa, almacenamiento geoespacial, procesamiento, exposicion por API, visualizacion interactiva y actualizacion automatica. El dashboard no solo muestra datos, sino que ayuda a tomar decisiones con riesgo, alertas, comparaciones e intervalos recomendados.
