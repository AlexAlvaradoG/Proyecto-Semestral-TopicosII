# Guia de demo en vivo

Esta guia sirve para presentar el proyecto de forma rapida y segura.

## Antes de presentar

Ejecutar:

```bash
docker compose up -d --build
```

Verificar:

```bash
docker compose ps
```

Abrir:

- Dashboard: http://localhost:8501
- API: http://localhost:8000/docs

## Guion corto

"Nuestro proyecto toma pronosticos de Open-Meteo API usando coordenadas de ubicaciones de Panama. Esos datos se cargan automaticamente cada hora en PostgreSQL con PostGIS. Encima de la base construimos una API con FastAPI, y finalmente un dashboard en Streamlit para visualizar riesgo, alertas, comparaciones, mejores horarios y analisis espacial."

"Lo importante es que no estamos mostrando solamente datos crudos del clima. Creamos un indice de riesgo climatico de 0 a 100 que combina lluvia acumulada, probabilidad de lluvia, temperatura, humedad y viento. Eso permite priorizar lugares donde las condiciones pueden afectar actividades, movilidad o decisiones operativas."

"La parte geoespacial se ve en dos niveles. Primero, cada ubicacion tiene latitud y longitud almacenada en PostGIS. Segundo, tenemos consultas espaciales reales, por ejemplo buscar ubicaciones dentro de un radio usando distancia geografica. En el dashboard esto se ve como un centro de busqueda, un radio y los puntos cercanos."

## Orden recomendado

1. Dashboard, pestana Panorama: explicar estado general.
2. Pestana Riesgo y alertas: explicar formula y niveles.
3. Pestana Comparar: seleccionar ciudades y comparar variables.
4. Pestana Mejor horario: mostrar recomendacion para actividades exteriores.
5. Pestana Mapa: explicar colores, tamanos y radio espacial.
6. Pestana Metodologia: cerrar con arquitectura.
7. FastAPI docs: probar endpoints.

## Endpoints para probar frente al profesor

```text
/metadata
/locations
/weather/risk/locations
/weather/alerts
/weather/insights
/weather/locations/Ciudad de Panama/best-hours
/locations/radius?lat=8.9824&lon=-79.5199&dist_km=50
```

## Mensaje para cerrar

"Con esto mostramos el ciclo completo que vimos durante el semestre: consumo de una API externa, procesamiento con Python, persistencia en PostgreSQL/PostGIS, exposicion mediante FastAPI, visualizacion con Streamlit, Docker para despliegue reproducible y una capa geoespacial funcional."
