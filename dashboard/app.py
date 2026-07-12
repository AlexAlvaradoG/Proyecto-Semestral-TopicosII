import os

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st


API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")

RISK_RGB = {
    "Bajo": [22, 163, 74],
    "Moderado": [245, 158, 11],
    "Alto": [234, 88, 12],
    "Critico": [220, 38, 38],
}

METRIC_CONFIG = {
    "Riesgo climatico": {
        "field": "risk_score",
        "label": "Indice de riesgo",
        "unit": "/100",
        "color": [220, 38, 38, 180],
    },
    "Precipitacion total": {
        "field": "total_precipitation",
        "label": "Lluvia total",
        "unit": "mm",
        "color": [37, 99, 235, 170],
    },
    "Temperatura maxima promedio": {
        "field": "avg_temperature_max",
        "label": "Temp. maxima promedio",
        "unit": "C",
        "color": [220, 38, 38, 170],
    },
    "Viento maximo": {
        "field": "max_wind_speed",
        "label": "Viento maximo",
        "unit": "km/h",
        "color": [15, 118, 110, 170],
    },
}

COLUMN_LABELS = {
    "location": "Ubicacion",
    "name": "Ubicacion",
    "province": "Provincia",
    "latitude": "Latitud",
    "longitude": "Longitud",
    "risk_score": "Riesgo (0-100)",
    "risk_level": "Nivel de riesgo",
    "risk_reasons": "Motivos",
    "alert_type": "Tipo de alerta",
    "severity": "Severidad",
    "message": "Mensaje",
    "recommendation": "Recomendacion",
    "outdoor_score": "Puntaje exterior",
    "reasons": "Motivos",
    "distance_km": "Distancia (km)",
    "avg_temperature_max": "Temp. maxima prom. (C)",
    "avg_temperature_min": "Temp. minima prom. (C)",
    "max_temperature": "Temp. maxima (C)",
    "total_precipitation": "Lluvia total (mm)",
    "avg_total_precipitation": "Lluvia prom. (mm)",
    "max_precipitation_probability": "Prob. lluvia max. (%)",
    "avg_humidity": "Humedad prom. (%)",
    "max_wind_speed": "Viento max. (km/h)",
    "forecast_days": "Dias pronosticados",
    "forecast_date": "Fecha",
    "forecast_time": "Fecha y hora",
    "temperature_2m_max": "Temp. maxima (C)",
    "temperature_2m_min": "Temp. minima (C)",
    "temperature_2m_avg": "Temp. promedio (C)",
    "temperature_2m": "Temperatura (C)",
    "relative_humidity_2m": "Humedad relativa (%)",
    "precipitation_probability": "Prob. lluvia (%)",
    "precipitation_sum": "Lluvia diaria (mm)",
    "precipitation": "Lluvia horaria (mm)",
    "wind_speed_10m_max": "Viento max. (km/h)",
    "locations_count": "Ubicaciones",
    "avg_risk_score": "Riesgo promedio",
    "highest_risk_location": "Ubicacion de mayor riesgo",
    "highest_risk_score": "Mayor riesgo",
}


st.set_page_config(page_title="Dashboard climatico de Panama", layout="wide")


@st.cache_data(ttl=300)
def fetch_json(path, params=None):
    response = requests.get(f"{API_BASE_URL}{path}", params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def dataframe_from_payload(payload):
    return pd.DataFrame(payload.get("data", []))


def friendly_df(df):
    if df.empty:
        return df
    return df.rename(columns={column: COLUMN_LABELS.get(column, column) for column in df.columns})


def stringify_lists(df):
    result = df.copy()
    for column in result.columns:
        result[column] = result[column].apply(lambda value: ", ".join(value) if isinstance(value, list) else value)
    return result


def section_help(text):
    st.info(text)


def metric_card(column, title, value, help_text=None):
    column.metric(title, value, help=help_text)


def build_point_map(df, metric_field, metric_label, unit, use_risk_colors=True):
    map_df = df.rename(columns={"latitude": "lat", "longitude": "lon"}).copy()
    values = map_df[metric_field].fillna(0)
    max_value = max(float(values.max()), 1.0)
    map_df["radius"] = values.apply(lambda value: 5000 + (float(value or 0) / max_value) * 18000)
    map_df["selected_value"] = values

    if use_risk_colors and "risk_level" in map_df.columns:
        colors = map_df["risk_level"].map(RISK_RGB).apply(lambda value: value if isinstance(value, list) else [75, 85, 99])
        map_df["risk_r"] = colors.apply(lambda value: value[0])
        map_df["risk_g"] = colors.apply(lambda value: value[1])
        map_df["risk_b"] = colors.apply(lambda value: value[2])
        fill_color = "[risk_r, risk_g, risk_b, 185]"
    else:
        fill_color = METRIC_CONFIG["Precipitacion total"]["color"]

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position="[lon, lat]",
        get_radius="radius",
        get_fill_color=fill_color,
        get_line_color=[255, 255, 255],
        line_width_min_pixels=1,
        pickable=True,
        opacity=0.82,
    )

    label_layer = pdk.Layer(
        "TextLayer",
        data=map_df,
        get_position="[lon, lat]",
        get_text="location",
        get_size=11,
        get_color=[17, 24, 39],
        get_text_anchor="'start'",
        get_alignment_baseline="'center'",
        get_pixel_offset=[8, -8],
    )

    view_state = pdk.ViewState(
        latitude=float(map_df["lat"].mean()),
        longitude=float(map_df["lon"].mean()),
        zoom=6.55,
        pitch=0,
    )

    return pdk.Deck(
        layers=[layer, label_layer],
        initial_view_state=view_state,
        map_style=None,
        tooltip={
            "html": (
                "<b>{location}</b><br/>"
                "Provincia: {province}<br/>"
                "Riesgo: {risk_level} ({risk_score}/100)<br/>"
                f"{metric_label}: " + "{selected_value} " + unit + "<br/>"
                "Lluvia: {total_precipitation} mm<br/>"
                "Prob. lluvia max: {max_precipitation_probability}%<br/>"
                "Viento: {max_wind_speed} km/h"
            ),
            "style": {"backgroundColor": "#111827", "color": "white"},
        },
    )


def build_radius_demo_map(radius_df, center_lat, center_lon, radius_km):
    points = radius_df.rename(columns={"latitude": "lat", "longitude": "lon"}).copy()
    points["point_radius"] = 9000
    center_df = pd.DataFrame(
        [{"latitude": center_lat, "longitude": center_lon, "label": "Centro de busqueda", "radius_m": radius_km * 1000}]
    )

    search_area_layer = pdk.Layer(
        "ScatterplotLayer",
        data=center_df,
        get_position="[longitude, latitude]",
        get_radius="radius_m",
        get_fill_color=[220, 38, 38, 35],
        get_line_color=[220, 38, 38],
        line_width_min_pixels=2,
        stroked=True,
        filled=True,
        pickable=True,
    )
    center_layer = pdk.Layer(
        "ScatterplotLayer",
        data=center_df,
        get_position="[longitude, latitude]",
        get_radius=12000,
        get_fill_color=[220, 38, 38, 220],
        pickable=True,
    )
    points_layer = pdk.Layer(
        "ScatterplotLayer",
        data=points,
        get_position="[longitude, latitude]",
        get_radius="point_radius",
        get_fill_color=[37, 99, 235, 190],
        get_line_color=[255, 255, 255],
        line_width_min_pixels=1,
        pickable=True,
    )

    return pdk.Deck(
        layers=[search_area_layer, points_layer, center_layer],
        initial_view_state=pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=7.0),
        map_style=None,
        tooltip={
            "html": "<b>{name}</b><br/>Provincia: {province}<br/>Distancia: {distance_km} km",
            "style": {"backgroundColor": "#111827", "color": "white"},
        },
    )


st.title("Sistema de monitoreo climatico geoespacial de Panama")
st.caption("Open-Meteo API + PostgreSQL/PostGIS + FastAPI + Streamlit")
st.write(
    "Este dashboard convierte pronosticos meteorologicos en decisiones practicas. Permite identificar "
    "zonas con mayor riesgo, detectar alertas, comparar ciudades, elegir horarios adecuados para actividades "
    "exteriores y demostrar el flujo completo desde una API externa hasta una capa de consumo geoespacial."
)

try:
    health = fetch_json("/health")
    metadata = fetch_json("/metadata")
    risk_payload = fetch_json("/weather/risk/locations")
    province_risk_payload = fetch_json("/weather/risk/provinces")
    alerts_payload = fetch_json("/weather/alerts")
    insights_payload = fetch_json("/weather/insights")
    summary_payload = fetch_json("/weather/locations/summary", params={"limit": 100, "order_by": "location"})
    locations_payload = fetch_json("/locations")
except requests.RequestException as exc:
    st.error(f"No se pudo conectar con la API en {API_BASE_URL}: {exc}")
    st.stop()

risk_df = dataframe_from_payload(risk_payload)
province_risk_df = dataframe_from_payload(province_risk_payload)
alerts_df = dataframe_from_payload(alerts_payload)
summary_df = dataframe_from_payload(summary_payload)
locations_df = dataframe_from_payload(locations_payload)

if risk_df.empty:
    st.warning("La API respondio, pero no hay datos de riesgo disponibles.")
    st.stop()

location_names = risk_df["location"].sort_values().tolist()
default_index = location_names.index("Ciudad de Panama") if "Ciudad de Panama" in location_names else 0

with st.sidebar:
    st.header("Guia rapida")
    st.write(
        "1. Mira el panorama para entender la situacion general.\n"
        "2. Revisa riesgo y alertas para identificar zonas sensibles.\n"
        "3. Compara ciudades o provincias.\n"
        "4. Consulta el mejor horario antes de planificar actividades."
    )
    st.caption("Los datos se refrescan automaticamente cada hora mediante el servicio de ingesta.")
    st.divider()
    st.header("Filtros")
    selected_location = st.selectbox("Ubicacion principal", location_names, index=default_index)
    compare_locations = st.multiselect(
        "Comparar ubicaciones",
        location_names,
        default=location_names[: min(4, len(location_names))],
    )
    selected_metric_name = st.selectbox("Variable principal del mapa", list(METRIC_CONFIG.keys()))
    hours = st.slider("Horas para recomendacion", min_value=6, max_value=168, value=48, step=6)
    radius_km = st.slider("Radio cercano (km)", min_value=5, max_value=500, value=50, step=5)
    st.divider()
    st.caption(f"Fuente: {metadata.get('source_name', 'Open-Meteo API')}")
    st.caption(f"Fechas: {metadata.get('daily_start')} a {metadata.get('daily_end')}")
    st.caption(f"Ultima ingesta: {metadata.get('finished_at', 'N/D')}")

metric = METRIC_CONFIG[selected_metric_name]
selected_row = risk_df[risk_df["location"].eq(selected_location)].iloc[0]

tabs = st.tabs(
    [
        "1. Panorama",
        "2. Riesgo y alertas",
        "3. Comparar",
        "4. Mejor horario",
        "5. Mapa",
        "6. Metodologia",
        "7. Datos",
    ]
)

with tabs[0]:
    st.subheader("Panorama general")
    section_help(
        "Esta vista resume que esta pasando en el pronostico actual. Es la seccion ideal para explicar "
        "el estado general sin entrar en detalles tecnicos."
    )

    p1, p2, p3 = st.columns(3)
    p1.info("Monitorear: muestra ubicaciones climaticas distribuidas geograficamente en Panama.")
    p2.info("Anticipar: convierte variables meteorologicas en riesgo, alertas e insights.")
    p3.info("Decidir: recomienda horarios y permite comparar lugares antes de actuar.")

    top_risk = risk_df.sort_values("risk_score", ascending=False).iloc[0]
    top_rain = risk_df.sort_values("total_precipitation", ascending=False).iloc[0]
    top_temp = risk_df.sort_values("max_temperature", ascending=False).iloc[0]

    c1, c2, c3, c4, c5 = st.columns(5)
    metric_card(c1, "Puntos monitoreados", len(locations_df), "Ubicaciones con coordenadas consultadas.")
    metric_card(c2, "Riesgo mas alto", f"{top_risk['location']} ({top_risk['risk_score']}/100)")
    metric_card(c3, "Alertas activas", len(alerts_df), "Alertas generadas por reglas automaticas.")
    metric_card(c4, "Mayor lluvia", f"{top_rain['location']} ({top_rain['total_precipitation']} mm)")
    metric_card(c5, "Actualizacion", "Cada hora", "El servicio ingestor refresca Open-Meteo automaticamente.")

    st.markdown("**Resumen inteligente**")
    st.success(insights_payload.get("summary", "No hay resumen disponible."))

    left, right = st.columns([1, 1])
    with left:
        st.markdown("**Hallazgos principales**")
        for headline in insights_payload.get("headlines", []):
            st.write(f"- {headline}")
    with right:
        st.markdown("**Riesgo por provincia**")
        st.dataframe(
            friendly_df(
                province_risk_df[
                    [
                        "province",
                        "avg_risk_score",
                        "risk_level",
                        "highest_risk_location",
                        "avg_total_precipitation",
                        "max_wind_speed",
                    ]
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )

with tabs[1]:
    st.subheader("Riesgo climatico y alertas")
    section_help(
        "El indice de riesgo va de 0 a 100. Combina lluvia acumulada, probabilidad de lluvia, "
        "temperatura, humedad y viento. Las alertas aparecen cuando una variable supera umbrales relevantes."
    )

    l1, l2, l3, l4 = st.columns(4)
    l1.success("Bajo: condiciones estables")
    l2.warning("Moderado: prestar atencion")
    l3.warning("Alto: posible afectacion")
    l4.error("Critico: prioridad operativa")

    with st.expander("Como se calcula el riesgo"):
        st.write(
            "El riesgo trabaja sobre el pronostico de cada ciudad. No es un dato crudo de Open-Meteo: "
            "es un indicador calculado por la API para resumir varias variables en una escala unica. "
            "Sirve para priorizar lugares donde conviene prestar mas atencion."
        )
        st.markdown(
            """
            - Lluvia acumulada: hasta 30 puntos.
            - Probabilidad maxima de lluvia: hasta 20 puntos.
            - Temperatura elevada: hasta 15 puntos.
            - Humedad alta: hasta 15 puntos.
            - Viento: hasta 20 puntos.
            """
        )

    risk_table = risk_df[
        [
            "location",
            "province",
            "risk_score",
            "risk_level",
            "risk_reasons",
            "total_precipitation",
            "max_precipitation_probability",
            "max_temperature",
            "avg_humidity",
            "max_wind_speed",
        ]
    ].sort_values("risk_score", ascending=False)
    st.dataframe(friendly_df(stringify_lists(risk_table)), hide_index=True, use_container_width=True)

    st.markdown("**Alertas automaticas**")
    if alerts_df.empty:
        st.success("No hay alertas activas con los umbrales actuales.")
    else:
        st.dataframe(
            friendly_df(alerts_df[["location", "province", "alert_type", "severity", "message", "risk_score"]]),
            hide_index=True,
            use_container_width=True,
        )

with tabs[2]:
    st.subheader("Comparar ciudades o provincias")
    section_help(
        "Selecciona varias ubicaciones en la barra lateral para comparar riesgo, lluvia, temperatura, humedad y viento."
    )
    comparison_df = risk_df[risk_df["location"].isin(compare_locations)].copy()
    if comparison_df.empty:
        st.info("Selecciona al menos una ubicacion para comparar.")
    else:
        comparison_chart = comparison_df.set_index("location")[
            ["risk_score", "total_precipitation", "max_temperature", "avg_humidity", "max_wind_speed"]
        ]
        st.bar_chart(comparison_chart)
        st.dataframe(
            friendly_df(
                comparison_df[
                    [
                        "location",
                        "province",
                        "risk_score",
                        "risk_level",
                        "total_precipitation",
                        "max_temperature",
                        "avg_humidity",
                        "max_wind_speed",
                    ]
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )

with tabs[3]:
    st.subheader(f"Mejor horario para actividades exteriores: {selected_location}")
    section_help(
        "El puntaje exterior prioriza horas con baja probabilidad de lluvia, poca precipitacion, temperatura comoda "
        "y humedad moderada. Mientras mas alto el puntaje, mejor la ventana horaria."
    )
    best_hours_payload = fetch_json(f"/weather/locations/{selected_location}/best-hours", params={"hours": hours})
    best_hours_df = dataframe_from_payload(best_hours_payload)
    best_hours_df["forecast_time"] = pd.to_datetime(best_hours_df["forecast_time"])

    best = best_hours_df.iloc[0]
    st.success(
        f"Mejor ventana recomendada: {best['forecast_time'].strftime('%Y-%m-%d')} "
        f"a las {best['forecast_time'].strftime('%H:%M')}."
    )
    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Fecha", best["forecast_time"].strftime("%Y-%m-%d"))
    b2.metric("Hora", best["forecast_time"].strftime("%H:%M"))
    b3.metric("Puntaje", f"{best['outdoor_score']}/100")
    b4.metric("Prob. lluvia", f"{best['precipitation_probability']}%")

    chart_df = best_hours_df.sort_values("forecast_time").set_index("forecast_time")[
        ["outdoor_score", "temperature_2m", "precipitation_probability"]
    ]
    st.line_chart(chart_df)
    best_hours_display = best_hours_df.copy()
    best_hours_display["forecast_time"] = best_hours_display["forecast_time"].dt.strftime("%Y-%m-%d %H:%M")
    st.dataframe(
        friendly_df(
            stringify_lists(
                best_hours_display[
                    [
                        "forecast_time",
                        "recommendation",
                        "outdoor_score",
                        "temperature_2m",
                        "relative_humidity_2m",
                        "precipitation_probability",
                        "precipitation",
                        "reasons",
                    ]
                ]
            )
        ),
        hide_index=True,
        use_container_width=True,
    )

with tabs[4]:
    st.subheader("Mapa por riesgo o variable climatica")
    section_help(
        "El color del punto indica nivel de riesgo: verde bajo, amarillo moderado, naranja alto y rojo critico. "
        "El tamano cambia segun la variable seleccionada."
    )
    lg1, lg2, lg3, lg4 = st.columns(4)
    lg1.success("Verde: riesgo bajo")
    lg2.warning("Amarillo: riesgo moderado")
    lg3.warning("Naranja: riesgo alto")
    lg4.error("Rojo: riesgo critico")
    st.pydeck_chart(
        build_point_map(risk_df, metric["field"], metric["label"], metric["unit"], use_risk_colors=True),
        use_container_width=True,
    )

    st.markdown("**Buscar puntos cercanos**")
    r1, r2, r3 = st.columns(3)
    lat = r1.number_input("Latitud centro", value=float(selected_row["latitude"]), format="%.6f")
    lon = r2.number_input("Longitud centro", value=float(selected_row["longitude"]), format="%.6f")
    dist = r3.number_input("Radio en km", value=float(radius_km), min_value=1.0, max_value=500.0, step=5.0)
    radius_payload = fetch_json("/locations/radius", params={"lat": lat, "lon": lon, "dist_km": dist})
    radius_df = dataframe_from_payload(radius_payload)
    if radius_df.empty:
        st.info("No se encontraron ubicaciones dentro del radio seleccionado.")
    else:
        st.caption(
            "Esta demostracion usa la API espacial sobre PostGIS: el centro rojo representa la coordenada "
            "consultada, el circulo muestra el radio y los puntos azules son ubicaciones encontradas dentro "
            "del area."
        )
        st.pydeck_chart(build_radius_demo_map(radius_df, lat, lon, dist), use_container_width=True)
        st.dataframe(
            friendly_df(radius_df[["name", "province", "distance_km", "total_precipitation", "max_wind_speed"]]),
            hide_index=True,
            use_container_width=True,
        )

with tabs[5]:
    st.subheader("Metodologia y arquitectura")
    section_help(
        "Esta seccion explica de donde vienen los datos, como se procesan y como llegan al dashboard."
    )
    st.markdown(
        """
        **1. Fuente de datos**

        Los datos vienen de Open-Meteo API. Para cada ubicacion se consulta latitud y longitud, junto con variables
        horarias y diarias.

        **2. Almacenamiento**

        PostgreSQL con PostGIS guarda ubicaciones como puntos geograficos y mantiene tablas de pronostico diario,
        pronostico horario, solicitudes a la API y metricas agregadas.

        **3. Procesamiento**

        FastAPI consulta la base y calcula indicadores derivados: riesgo climatico, alertas, insights y mejores
        horarios para actividades exteriores.

        **4. Actualizacion automatica**

        Un servicio de ingesta dentro de Docker consulta Open-Meteo al iniciar y luego repite el refresco cada hora.
        Esto mantiene la base actualizada sin tener que ejecutar scripts manualmente durante la demostracion.

        **5. Visualizacion**

        Streamlit consume la API y muestra KPIs, tablas, graficas y mapas interactivos con PyDeck.

        **Formula de riesgo**

        El puntaje de riesgo es una suma ponderada de cinco componentes:

        - 0 a 30 puntos: lluvia acumulada
        - 0 a 20 puntos: probabilidad de lluvia
        - 0 a 15 puntos: temperatura elevada
        - 0 a 15 puntos: humedad alta
        - 0 a 20 puntos: viento

        Niveles: Bajo, Moderado, Alto y Critico.
        """
    )
    with st.expander("Ver metadata tecnica"):
        st.json(metadata)

with tabs[6]:
    st.subheader("Datos y descargas")
    section_help("Tablas utilizadas por el dashboard para auditoria y descarga.")
    st.markdown("**Riesgo por ubicacion**")
    st.dataframe(friendly_df(stringify_lists(risk_df)), hide_index=True, use_container_width=True)
    st.download_button(
        "Descargar riesgo CSV",
        stringify_lists(risk_df).to_csv(index=False).encode("utf-8"),
        file_name="riesgo_climatico_ubicaciones.csv",
        mime="text/csv",
    )

    st.markdown("**Resumen original por ubicacion**")
    st.dataframe(friendly_df(summary_df), hide_index=True, use_container_width=True)
