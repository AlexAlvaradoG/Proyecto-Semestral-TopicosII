import json
from urllib.parse import urlencode

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st


API_URL = "https://api.open-meteo.com/v1/forecast"
TIMEZONE = "America/Panama"
FORECAST_DAYS = 7

LOCATIONS = [
    {"location": "Ciudad de Panama", "province": "Panama", "latitude": 8.9824, "longitude": -79.5199},
    {"location": "San Miguelito", "province": "Panama", "latitude": 9.0330, "longitude": -79.5000},
    {"location": "Chepo", "province": "Panama", "latitude": 9.1702, "longitude": -79.1008},
    {"location": "Taboga", "province": "Panama", "latitude": 8.7940, "longitude": -79.5547},
    {"location": "La Chorrera", "province": "Panama Oeste", "latitude": 8.8796, "longitude": -79.7833},
    {"location": "Arraijan", "province": "Panama Oeste", "latitude": 8.9519, "longitude": -79.6601},
    {"location": "Capira", "province": "Panama Oeste", "latitude": 8.7561, "longitude": -79.8796},
    {"location": "Colon", "province": "Colon", "latitude": 9.3592, "longitude": -79.9014},
    {"location": "Portobelo", "province": "Colon", "latitude": 9.5530, "longitude": -79.6542},
    {"location": "David", "province": "Chiriqui", "latitude": 8.4273, "longitude": -82.4309},
    {"location": "Boquete", "province": "Chiriqui", "latitude": 8.7802, "longitude": -82.4414},
    {"location": "Volcan", "province": "Chiriqui", "latitude": 8.7716, "longitude": -82.6384},
    {"location": "Santiago", "province": "Veraguas", "latitude": 8.1004, "longitude": -80.9832},
    {"location": "Sona", "province": "Veraguas", "latitude": 8.0122, "longitude": -81.3216},
    {"location": "Chitre", "province": "Herrera", "latitude": 7.9608, "longitude": -80.4294},
    {"location": "Ocu", "province": "Herrera", "latitude": 7.9441, "longitude": -80.7790},
    {"location": "Penonome", "province": "Cocle", "latitude": 8.5189, "longitude": -80.3573},
    {"location": "El Valle de Anton", "province": "Cocle", "latitude": 8.6005, "longitude": -80.1310},
    {"location": "Las Tablas", "province": "Los Santos", "latitude": 7.7647, "longitude": -80.2748},
    {"location": "Pedasi", "province": "Los Santos", "latitude": 7.5303, "longitude": -80.0260},
    {"location": "Bocas del Toro", "province": "Bocas del Toro", "latitude": 9.3403, "longitude": -82.2420},
    {"location": "Changuinola", "province": "Bocas del Toro", "latitude": 9.4300, "longitude": -82.5200},
    {"location": "Meteti", "province": "Darien", "latitude": 8.4991, "longitude": -77.9787},
    {"location": "Yaviza", "province": "Darien", "latitude": 8.1586, "longitude": -77.6922},
    {"location": "Guna Yala", "province": "Guna Yala", "latitude": 9.5550, "longitude": -78.9470},
]

RISK_RGB = {
    "Bajo": [22, 163, 74],
    "Moderado": [245, 158, 11],
    "Alto": [234, 88, 12],
    "Critico": [220, 38, 38],
}

COLUMN_LABELS = {
    "location": "Ubicacion",
    "province": "Provincia",
    "risk_score": "Riesgo (0-100)",
    "risk_level": "Nivel",
    "risk_reasons": "Motivos",
    "total_precipitation": "Lluvia total (mm)",
    "max_precipitation_probability": "Prob. lluvia max. (%)",
    "max_temperature": "Temp. maxima (C)",
    "avg_temperature_max": "Temp. maxima prom. (C)",
    "avg_humidity": "Humedad prom. (%)",
    "max_wind_speed": "Viento max. (km/h)",
    "forecast_time": "Fecha y hora",
    "temperature_2m": "Temperatura (C)",
    "relative_humidity_2m": "Humedad (%)",
    "precipitation_probability": "Prob. lluvia (%)",
    "precipitation": "Lluvia horaria (mm)",
    "outdoor_score": "Puntaje exterior",
    "recommendation": "Recomendacion",
    "distance_km": "Distancia (km)",
}


st.set_page_config(page_title="Dashboard climatico geoespacial de Panama", layout="wide")


def friendly_df(df):
    return df.rename(columns={column: COLUMN_LABELS.get(column, column) for column in df.columns})


def stringify_lists(df):
    result = df.copy()
    for column in result.columns:
        result[column] = result[column].apply(lambda value: ", ".join(value) if isinstance(value, list) else value)
    return result


def risk_level(score):
    if score >= 75:
        return "Critico"
    if score >= 55:
        return "Alto"
    if score >= 30:
        return "Moderado"
    return "Bajo"


def calculate_risk(row):
    precipitation = float(row["total_precipitation"] or 0)
    rain_probability = float(row["max_precipitation_probability"] or 0)
    temperature = float(row["max_temperature"] or 0)
    humidity = float(row["avg_humidity"] or 0)
    wind = float(row["max_wind_speed"] or 0)

    score = min(
        100,
        min(30, (precipitation / 50) * 30)
        + min(20, (rain_probability / 100) * 20)
        + min(15, max(0, temperature - 32) * 5)
        + min(15, max(0, humidity - 75) * 0.6)
        + min(20, (wind / 50) * 20),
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

    return round(score, 1), level, reasons


@st.cache_data(ttl=3600, show_spinner="Consultando Open-Meteo API y actualizando pronosticos...")
def load_open_meteo_data():
    daily_frames = []
    hourly_frames = []

    for location in LOCATIONS:
        params = {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "hourly": "temperature_2m,relative_humidity_2m,precipitation_probability,precipitation",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
            "timezone": TIMEZONE,
            "forecast_days": FORECAST_DAYS,
        }
        url = f"{API_URL}?{urlencode(params)}"
        response = requests.get(url, timeout=30, headers={"User-Agent": "Taller-Geospatial-Streamlit/1.0"})
        response.raise_for_status()
        payload = response.json()
        if payload.get("error"):
            raise RuntimeError(payload.get("reason", "Open-Meteo devolvio un error sin detalle."))

        daily = pd.DataFrame(payload["daily"])
        daily["forecast_date"] = pd.to_datetime(daily["time"])
        hourly = pd.DataFrame(payload["hourly"])
        hourly["forecast_time"] = pd.to_datetime(hourly["time"])

        for frame in (daily, hourly):
            frame["location"] = location["location"]
            frame["province"] = location["province"]
            frame["latitude"] = location["latitude"]
            frame["longitude"] = location["longitude"]

        daily_frames.append(daily)
        hourly_frames.append(hourly)

    daily_df = pd.concat(daily_frames, ignore_index=True)
    hourly_df = pd.concat(hourly_frames, ignore_index=True)

    daily_summary = (
        daily_df.groupby(["location", "province", "latitude", "longitude"], as_index=False)
        .agg(
            total_precipitation=("precipitation_sum", "sum"),
            max_temperature=("temperature_2m_max", "max"),
            avg_temperature_max=("temperature_2m_max", "mean"),
            max_wind_speed=("wind_speed_10m_max", "max"),
            forecast_start=("forecast_date", "min"),
            forecast_end=("forecast_date", "max"),
        )
    )
    hourly_summary = (
        hourly_df.groupby(["location"], as_index=False)
        .agg(
            max_precipitation_probability=("precipitation_probability", "max"),
            avg_humidity=("relative_humidity_2m", "mean"),
        )
    )
    risk_df = daily_summary.merge(hourly_summary, on="location", how="left")
    risk_scores = risk_df.apply(calculate_risk, axis=1)
    risk_df["risk_score"] = [item[0] for item in risk_scores]
    risk_df["risk_level"] = [item[1] for item in risk_scores]
    risk_df["risk_reasons"] = [item[2] for item in risk_scores]

    for column in [
        "total_precipitation",
        "max_temperature",
        "avg_temperature_max",
        "max_wind_speed",
        "max_precipitation_probability",
        "avg_humidity",
    ]:
        risk_df[column] = risk_df[column].round(2)

    loaded_at = pd.Timestamp.now(tz=TIMEZONE)
    return risk_df, daily_df, hourly_df, loaded_at


def generate_alerts(risk_df):
    alerts = []
    for row in risk_df.to_dict("records"):
        checks = [
            (row["total_precipitation"] >= 30, "Lluvia alta", "Alto", f"Se esperan {row['total_precipitation']} mm acumulados."),
            (row["max_precipitation_probability"] >= 75, "Probabilidad alta de lluvia", "Moderado", f"La probabilidad llega a {row['max_precipitation_probability']}%."),
            (row["max_temperature"] >= 34, "Temperatura extrema", "Alto", f"La temperatura maxima alcanza {row['max_temperature']} C."),
            (row["avg_humidity"] >= 85, "Humedad muy alta", "Moderado", f"La humedad promedio llega a {row['avg_humidity']}%."),
            (row["max_wind_speed"] >= 35, "Viento elevado", "Alto", f"El viento maximo alcanza {row['max_wind_speed']} km/h."),
            (row["risk_score"] >= 75, "Riesgo climatico critico", "Critico", f"Indice compuesto de {row['risk_score']}/100."),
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
                    }
                )
    return pd.DataFrame(alerts)


def best_hours(hourly_df, location_name, hours):
    now_local = pd.Timestamp.now(tz=TIMEZONE).tz_localize(None).floor("h")
    subset = (
        hourly_df[hourly_df["location"].eq(location_name) & hourly_df["forecast_time"].ge(now_local)]
        .sort_values("forecast_time")
        .head(hours)
        .copy()
    )
    if subset.empty:
        subset = hourly_df[hourly_df["location"].eq(location_name)].sort_values("forecast_time").tail(hours).copy()
    temp_penalty = (subset["temperature_2m"] - 27).abs() * 3
    humidity_penalty = (subset["relative_humidity_2m"] - 75).clip(lower=0) * 0.6
    rain_penalty = subset["precipitation_probability"] * 0.55 + subset["precipitation"] * 25
    subset["outdoor_score"] = (100 - temp_penalty - humidity_penalty - rain_penalty).clip(lower=0).round(1)
    subset["recommendation"] = pd.cut(
        subset["outdoor_score"],
        bins=[-1, 44.9, 64.9, 79.9, 100],
        labels=["Evitar", "Aceptable", "Buena", "Excelente"],
    ).astype(str)
    return subset.sort_values("outdoor_score", ascending=False).head(10)


def haversine_km(lat1, lon1, lat2, lon2):
    import math

    radius = 6371
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def nearby_locations(risk_df, lat, lon, dist_km):
    result = risk_df.copy()
    result["distance_km"] = result.apply(lambda row: haversine_km(lat, lon, row["latitude"], row["longitude"]), axis=1)
    return result[result["distance_km"].le(dist_km)].sort_values("distance_km")


def build_map(df, metric_field):
    map_df = df.rename(columns={"latitude": "lat", "longitude": "lon"}).copy()
    max_value = max(float(map_df[metric_field].max()), 1.0)
    map_df["radius"] = map_df[metric_field].apply(lambda value: 5000 + (float(value or 0) / max_value) * 18000)
    colors = map_df["risk_level"].map(RISK_RGB)
    map_df["r"] = colors.apply(lambda value: value[0])
    map_df["g"] = colors.apply(lambda value: value[1])
    map_df["b"] = colors.apply(lambda value: value[2])

    point_layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position="[lon, lat]",
        get_radius="radius",
        get_fill_color="[r, g, b, 185]",
        get_line_color=[255, 255, 255],
        line_width_min_pixels=1,
        pickable=True,
        opacity=0.82,
    )
    text_layer = pdk.Layer(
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
    return pdk.Deck(
        layers=[point_layer, text_layer],
        initial_view_state=pdk.ViewState(latitude=float(map_df["lat"].mean()), longitude=float(map_df["lon"].mean()), zoom=6.55),
        map_style=None,
        tooltip={
            "html": "<b>{location}</b><br/>Riesgo: {risk_level} ({risk_score}/100)<br/>Lluvia: {total_precipitation} mm<br/>Prob. lluvia: {max_precipitation_probability}%<br/>Viento: {max_wind_speed} km/h",
            "style": {"backgroundColor": "#111827", "color": "white"},
        },
    )


def build_spatial_demo_map(nearby_df, center_lat, center_lon, radius_km):
    points = nearby_df.rename(columns={"latitude": "lat", "longitude": "lon"}).copy()
    points["radius"] = 9000
    points_layer = pdk.Layer(
        "ScatterplotLayer",
        data=points,
        get_position="[longitude, latitude]",
        get_radius="radius",
        get_fill_color=[37, 99, 235, 190],
        get_line_color=[255, 255, 255],
        pickable=True,
    )
    center_df = pd.DataFrame([{"latitude": center_lat, "longitude": center_lon, "label": "Centro", "radius_m": radius_km * 1000}])
    radius_layer = pdk.Layer(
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
    return pdk.Deck(
        layers=[radius_layer, points_layer, center_layer],
        initial_view_state=pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=7.0),
        map_style=None,
        tooltip={"html": "<b>{location}</b><br/>Distancia: {distance_km} km"},
    )


risk_df, daily_df, hourly_df, loaded_at = load_open_meteo_data()
alerts_df = generate_alerts(risk_df)

st.title("Sistema de monitoreo climatico geoespacial de Panama")
st.caption("Version Streamlit Cloud: datos vivos desde Open-Meteo API, cache con refresco cada hora.")
st.write(
    "Este tablero convierte pronosticos meteorologicos en decisiones practicas: riesgo climatico, alertas, "
    "comparaciones entre ciudades, mejores horarios y mapas geoespaciales."
)

location_names = risk_df["location"].sort_values().tolist()
with st.sidebar:
    st.header("Demo rapida")
    selected_location = st.selectbox("Ubicacion principal", location_names, index=location_names.index("Ciudad de Panama"))
    compare_locations = st.multiselect("Comparar ubicaciones", location_names, default=location_names[:4])
    metric_field = st.selectbox(
        "Tamano de puntos del mapa",
        ["risk_score", "total_precipitation", "max_temperature", "max_wind_speed"],
        format_func=lambda item: COLUMN_LABELS.get(item, item),
    )
    hours = st.slider("Horas para actividad exterior", 6, 168, 48, step=6)
    radius_km = st.slider("Radio espacial (km)", 5, 500, 50, step=5)
    st.caption(f"Ultima actualizacion de cache: {loaded_at.strftime('%Y-%m-%d %H:%M')}")

tabs = st.tabs(["Panorama", "Riesgo y alertas", "Comparar", "Mejor horario", "Mapa y espacial", "Metodologia", "Datos"])

with tabs[0]:
    top_risk = risk_df.sort_values("risk_score", ascending=False).iloc[0]
    top_rain = risk_df.sort_values("total_precipitation", ascending=False).iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Ubicaciones", len(risk_df))
    c2.metric("Riesgo mas alto", f"{top_risk['location']} ({top_risk['risk_score']}/100)")
    c3.metric("Alertas activas", len(alerts_df))
    c4.metric("Mayor lluvia", f"{top_rain['location']} ({top_rain['total_precipitation']} mm)")

    st.success(
        f"Mayor riesgo: {top_risk['location']} con nivel {top_risk['risk_level']} ({top_risk['risk_score']}/100). "
        f"Mayor lluvia acumulada: {top_rain['location']} con {top_rain['total_precipitation']} mm. "
        f"El tablero se actualiza cada hora mediante cache TTL en Streamlit Cloud."
    )
    province_summary = (
        risk_df.groupby("province", as_index=False)
        .agg(avg_risk_score=("risk_score", "mean"), locations=("location", "count"), max_precipitation=("total_precipitation", "max"))
        .sort_values("avg_risk_score", ascending=False)
    )
    province_summary["avg_risk_score"] = province_summary["avg_risk_score"].round(1)
    st.dataframe(friendly_df(province_summary), hide_index=True, use_container_width=True)

with tabs[1]:
    st.info(
        "El indice de riesgo (0-100) resume lluvia, probabilidad de lluvia, temperatura, humedad y viento. "
        "Sirve para priorizar ubicaciones que requieren mas atencion operativa."
    )
    l1, l2, l3, l4 = st.columns(4)
    l1.success("Bajo: estable")
    l2.warning("Moderado: atencion")
    l3.warning("Alto: posible afectacion")
    l4.error("Critico: prioridad")
    risk_table = risk_df[
        ["location", "province", "risk_score", "risk_level", "risk_reasons", "total_precipitation", "max_precipitation_probability", "max_temperature", "avg_humidity", "max_wind_speed"]
    ].sort_values("risk_score", ascending=False)
    st.dataframe(friendly_df(stringify_lists(risk_table)), hide_index=True, use_container_width=True)
    st.subheader("Alertas automaticas")
    if alerts_df.empty:
        st.success("No hay alertas activas.")
    else:
        st.dataframe(friendly_df(alerts_df), hide_index=True, use_container_width=True)

with tabs[2]:
    comparison_df = risk_df[risk_df["location"].isin(compare_locations)]
    st.bar_chart(comparison_df.set_index("location")[["risk_score", "total_precipitation", "max_temperature", "avg_humidity", "max_wind_speed"]])
    st.dataframe(friendly_df(comparison_df), hide_index=True, use_container_width=True)

with tabs[3]:
    st.info("El mejor horario prioriza poca lluvia, baja probabilidad de lluvia, temperatura comoda y humedad moderada.")
    best_df = best_hours(hourly_df, selected_location, hours)
    best = best_df.iloc[0]
    st.success(
        f"Mejor ventana recomendada: {best['forecast_time'].strftime('%Y-%m-%d')} "
        f"a las {best['forecast_time'].strftime('%H:%M')}."
    )
    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Fecha", best["forecast_time"].strftime("%Y-%m-%d"))
    b2.metric("Hora", best["forecast_time"].strftime("%H:%M"))
    b3.metric("Puntaje", f"{best['outdoor_score']}/100")
    b4.metric("Prob. lluvia", f"{best['precipitation_probability']}%")
    st.line_chart(best_df.sort_values("forecast_time").set_index("forecast_time")[["outdoor_score", "temperature_2m", "precipitation_probability"]])
    best_display = best_df.copy()
    best_display["forecast_time"] = best_display["forecast_time"].dt.strftime("%Y-%m-%d %H:%M")
    st.dataframe(friendly_df(best_display), hide_index=True, use_container_width=True)

with tabs[4]:
    st.info("Color = nivel de riesgo. Tamano = variable seleccionada. La consulta espacial busca ubicaciones dentro de un radio.")
    st.pydeck_chart(build_map(risk_df, metric_field), use_container_width=True)
    center = risk_df[risk_df["location"].eq(selected_location)].iloc[0]
    nearby_df = nearby_locations(risk_df, float(center["latitude"]), float(center["longitude"]), radius_km).copy()
    nearby_df["distance_km"] = nearby_df["distance_km"].round(2)
    st.subheader("Demostracion espacial: busqueda por radio")
    st.pydeck_chart(build_spatial_demo_map(nearby_df, float(center["latitude"]), float(center["longitude"]), radius_km), use_container_width=True)
    st.dataframe(friendly_df(nearby_df[["location", "province", "distance_km", "risk_score", "risk_level", "total_precipitation"]]), hide_index=True, use_container_width=True)

with tabs[5]:
    st.markdown(
        """
        **Fuente:** Open-Meteo API, consultada por coordenadas.

        **Procesamiento:** el dashboard transforma datos diarios y horarios en metricas de riesgo, alertas y recomendaciones.

        **Actualizacion en Streamlit Cloud:** `st.cache_data(ttl=3600)` refresca la consulta a Open-Meteo cada hora cuando la app recibe trafico.

        **Riesgo climatico:** indicador propio del proyecto. Resume lluvia acumulada, probabilidad de lluvia, temperatura, humedad y viento en una escala 0-100.

        **Demostracion espacial:** el mapa usa coordenadas latitud/longitud y la busqueda por radio calcula distancias geograficas para encontrar puntos cercanos.
        """
    )

with tabs[6]:
    st.download_button("Descargar riesgo CSV", stringify_lists(risk_df).to_csv(index=False).encode("utf-8"), "riesgo_climatico.csv", "text/csv")
    st.dataframe(friendly_df(stringify_lists(risk_df)), hide_index=True, use_container_width=True)
