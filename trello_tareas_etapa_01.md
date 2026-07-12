# Tareas sugeridas para Trello - Etapa 01

## Lista: Backlog

- Definir alcance del caso de uso con Open-Meteo API.
- Validar variables meteorologicas requeridas: temperatura, precipitacion, humedad y viento.
- Definir ubicaciones iniciales de Panama para consultar en la API.
- Revisar documentacion de Open-Meteo Forecast API.
- Confirmar archivo geoespacial base de corregimientos de Panama.

## Lista: Por hacer

- Redactar requerimientos funcionales del sistema.
- Redactar requerimientos tecnicos del sistema.
- Disenar arquitectura con las fases: ingesta, almacenamiento, procesamiento y consumo.
- Modelar entidades principales del ERD.
- Definir tipos espaciales PostGIS para ubicaciones y corregimientos.
- Crear script SQL DDL inicial.
- Revisar normalizacion de tablas del modelo.
- Documentar decisiones de diseno y supuestos del proyecto.

## Lista: En progreso

- Implementar notebook de consulta a Open-Meteo API.
- Generar dataset diario y horario desde Open-Meteo API.
- Construir visualizaciones geoespaciales preliminares.
- Integrar diagrama de arquitectura al documento tecnico.
- Preparar entregable final en formato DOCX.

## Lista: Revision

- Validar que la fuente de datos tenga atributos geograficos.
- Validar que la fuente se actualice con frecuencia diaria u horaria.
- Revisar que el diagrama incluya ingesta, almacenamiento, procesamiento y consumo.
- Revisar que el SQL use PostgreSQL y PostGIS.
- Verificar ortografia, formato y coherencia del documento.
- Confirmar que todos los miembros tengan tareas asignadas en Trello.

## Lista: Hecho

- Seleccion del caso de uso: monitoreo geoespacial de pronostico meteorologico en Panama.
- Seleccion de fuente externa: Open-Meteo API.
- Generacion de entregables de Etapa 01.

## Etiquetas recomendadas

- Documentacion
- Arquitectura
- Base de Datos
- API
- Geoespacial
- Visualizacion
- Revision

## Reparto sugerido por rol

- Responsable de datos: Open-Meteo API, variables, ubicaciones y validacion de datos.
- Responsable de arquitectura: diagrama, flujo end-to-end y decisiones de stack.
- Responsable de base de datos: ERD, normalizacion, PostGIS y SQL DDL.
- Responsable de documentacion: documento tecnico DOCX, revision final y carga de entregables.
