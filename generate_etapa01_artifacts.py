from pathlib import Path
import textwrap

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
ARCH_IMAGE = ROOT / "arquitectura_open_meteo_drawio.png"
DOCX_PATH = ROOT / "Etapa_01_Proyecto_Final_OpenMeteo.docx"
SQL_PATH = ROOT / "schema_open_meteo_postgis.sql"
TRELLO_PATH = ROOT / "trello_tareas_etapa_01.md"


def font(size=18, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_wrapped_text(draw, xy, text, max_width, fill, fnt, line_spacing=5):
    x, y = xy
    paragraphs = text.splitlines() or [text]
    for paragraph in paragraphs:
        words = paragraph.split()
        lines = []
        line = ""
        for word in words:
            test = f"{line} {word}".strip()
            bbox = draw.textbbox((0, 0), test, font=fnt)
            if bbox[2] - bbox[0] <= max_width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)

        for line in lines:
            draw.text((x, y), line, fill=fill, font=fnt)
            bbox = draw.textbbox((0, 0), line, font=fnt)
            y += (bbox[3] - bbox[1]) + line_spacing
        y += line_spacing


def rounded_box(draw, xy, title, body, fill, outline):
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=10, fill=fill, outline=outline, width=3)
    draw.rounded_rectangle((x1, y1, x2, y1 + 42), radius=10, fill=outline, outline=outline)
    draw.rectangle((x1, y1 + 26, x2, y1 + 42), fill=outline)
    draw.text((x1 + 16, y1 + 10), title, fill="white", font=font(18, bold=True))
    draw_wrapped_text(draw, (x1 + 16, y1 + 58), body, x2 - x1 - 32, "#1f2937", font(15))


def arrow(draw, start, end, color="#334155"):
    draw.line((start, end), fill=color, width=4)
    ex, ey = end
    sx, sy = start
    if ex >= sx:
        head = [(ex, ey), (ex - 14, ey - 8), (ex - 14, ey + 8)]
    else:
        head = [(ex, ey), (ex + 14, ey - 8), (ex + 14, ey + 8)]
    draw.polygon(head, fill=color)


def create_architecture_image():
    width, height = 1800, 1200
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    # draw.io-like grid
    for x in range(0, width, 25):
        draw.line((x, 0, x, height), fill="#edf2f7", width=1)
    for y in range(0, height, 25):
        draw.line((0, y, width, y), fill="#edf2f7", width=1)

    draw.text((50, 35), "Arquitectura End-to-End - Open-Meteo API + Datos Geoespaciales", fill="#0f172a", font=font(34, True))
    draw.text((52, 82), "Etapa 01 - Blueprint de diseno y modelado de datos", fill="#475569", font=font(20))

    boxes = {
        "source": (70, 180, 370, 360),
        "orchestration": (500, 180, 820, 360),
        "raw": (950, 180, 1270, 360),
        "warehouse": (1400, 180, 1720, 360),
        "processing": (500, 640, 820, 850),
        "backend": (950, 640, 1270, 850),
        "dashboard": (1400, 640, 1720, 850),
        "docker": (70, 980, 1720, 1110),
    }

    rounded_box(
        draw,
        boxes["source"],
        "Fuente externa",
        "Open-Meteo Forecast API\nLatitud/longitud\nVariables horarias y diarias",
        "#eef6ff",
        "#2563eb",
    )
    rounded_box(
        draw,
        boxes["orchestration"],
        "Ingesta",
        "Mage AI ejecuta pipelines programados\nConsulta endpoint /v1/forecast\nRegistra parametros y estado",
        "#f0fdf4",
        "#16a34a",
    )
    rounded_box(
        draw,
        boxes["raw"],
        "Zona raw",
        "CSV/JSON generados por ejecucion\nDatos diarios y horarios\nTrazabilidad api_url",
        "#fff7ed",
        "#ea580c",
    )
    rounded_box(
        draw,
        boxes["warehouse"],
        "Almacenamiento",
        "PostgreSQL + PostGIS\nTablas normalizadas\nPOINT y MULTIPOLYGON",
        "#fdf2f8",
        "#db2777",
    )
    rounded_box(
        draw,
        boxes["processing"],
        "Procesamiento",
        "Pandas + GeoPandas\nLimpieza, normalizacion\nSpatial join con corregimientos",
        "#f8fafc",
        "#475569",
    )
    rounded_box(
        draw,
        boxes["backend"],
        "Exposicion",
        "FastAPI publica endpoints\nPronostico por ubicacion\nMetricas por corregimiento",
        "#f5f3ff",
        "#7c3aed",
    )
    rounded_box(
        draw,
        boxes["dashboard"],
        "Consumo",
        "Streamlit dashboard\nMapas coropleticos\nSeries de tiempo y ranking",
        "#ecfeff",
        "#0891b2",
    )
    rounded_box(
        draw,
        boxes["docker"],
        "Infraestructura",
        "Docker Compose orquesta Mage AI, PostgreSQL/PostGIS, FastAPI y Streamlit para reproducibilidad del ambiente.",
        "#f8fafc",
        "#0f172a",
    )

    arrow(draw, (370, 270), (500, 270))
    arrow(draw, (820, 270), (950, 270))
    arrow(draw, (1270, 270), (1400, 270))
    arrow(draw, (1110, 360), (1110, 640))
    arrow(draw, (950, 745), (820, 745))
    arrow(draw, (1270, 745), (1400, 745))
    arrow(draw, (660, 850), (660, 980))
    arrow(draw, (1110, 850), (1110, 980))
    arrow(draw, (1560, 850), (1560, 980))

    draw.text((80, 440), "Fases del ciclo del dato:", fill="#0f172a", font=font(22, True))
    phases = [
        ("1. Ingesta", "Mage AI consulta Open-Meteo por ubicacion."),
        ("2. Almacenamiento", "PostGIS persiste datos y geometria."),
        ("3. Procesamiento", "GeoPandas transforma y cruza espacialmente."),
        ("4. Consumo", "FastAPI y Streamlit exponen informacion."),
    ]
    y = 480
    for title, body in phases:
        draw.text((90, y), title, fill="#0f172a", font=font(18, True))
        draw.text((320, y), body, fill="#334155", font=font(18))
        y += 38

    image.save(ARCH_IMAGE)


def add_bullets(document, items):
    for item in items:
        document.add_paragraph(item, style="List Bullet")


def add_numbered(document, items):
    for item in items:
        document.add_paragraph(item, style="List Number")


def create_docx():
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    styles = document.styles
    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(10.5)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Etapa 01 - Proyecto Final\n")
    run.bold = True
    run.font.size = Pt(18)
    subtitle = title.add_run("Blueprint de Diseno y Modelado de Datos\nOpen-Meteo API + Datos Geoespaciales")
    subtitle.font.size = Pt(13)

    document.add_heading("1. Seleccion del Caso de Uso", level=1)
    document.add_paragraph(
        "El proyecto semestral propone disenar un flujo de datos end-to-end para monitorear, "
        "almacenar, procesar y visualizar pronosticos meteorologicos georreferenciados de Panama "
        "utilizando Open-Meteo Forecast API como fuente externa dinamica."
    )
    document.add_paragraph("Fuente de datos seleccionada:")
    add_bullets(
        document,
        [
            "Nombre: Open-Meteo Forecast API.",
            "Endpoint principal: https://api.open-meteo.com/v1/forecast.",
            "Atributos geograficos: latitude y longitude para cada ubicacion consultada.",
            "Frecuencia de actualizacion: datos horarios y diarios de pronostico.",
            "Variables iniciales: temperatura, humedad relativa, probabilidad de precipitacion, precipitacion acumulada y velocidad maxima del viento.",
        ],
    )

    document.add_paragraph("Objetivo del caso de uso:")
    document.add_paragraph(
        "Construir una plataforma geoespacial que permita consultar pronosticos meteorologicos "
        "por ubicacion, asociarlos a corregimientos mediante PostGIS/GeoPandas y exponer "
        "indicadores climaticos en mapas y dashboards."
    )

    document.add_heading("2. Requerimientos", level=1)
    document.add_paragraph("Requerimientos funcionales:")
    add_bullets(
        document,
        [
            "Consultar periodicamente Open-Meteo API para ubicaciones seleccionadas de Panama.",
            "Guardar pronosticos diarios y horarios con trazabilidad de la consulta realizada.",
            "Relacionar cada ubicacion meteorologica con su corregimiento mediante operaciones espaciales.",
            "Visualizar temperatura maxima promedio, precipitacion acumulada y series horarias.",
            "Exponer datos procesados mediante una API y un dashboard geoespacial.",
        ],
    )
    document.add_paragraph("Requerimientos tecnicos:")
    add_bullets(
        document,
        [
            "Orquestacion con Mage AI.",
            "Almacenamiento relacional y espacial en PostgreSQL + PostGIS.",
            "Procesamiento con Pandas y GeoPandas.",
            "Backend con FastAPI.",
            "Visualizacion con Streamlit.",
            "Contenerizacion con Docker Compose.",
        ],
    )

    document.add_heading("3. Diagrama de Arquitectura", level=1)
    document.add_paragraph(
        "La arquitectura contempla las cuatro fases principales del ciclo de vida del dato: "
        "ingesta, almacenamiento, procesamiento y consumo. El diseno se plantea como un "
        "blueprint modular para facilitar el despliegue incremental durante las siguientes etapas."
    )
    document.add_picture(str(ARCH_IMAGE), width=Inches(7.1))

    document.add_heading("4. Modelado Entidad-Relacion (ERD)", level=1)
    document.add_paragraph(
        "El modelo relacional se normaliza separando la fuente de datos, las ubicaciones, "
        "las consultas a la API, los pronosticos diarios, los pronosticos horarios y los "
        "poligonos de corregimientos. Los tipos espaciales se integran con PostGIS usando "
        "POINT para ubicaciones y MULTIPOLYGON para limites administrativos."
    )

    table = document.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Entidad"
    hdr[1].text = "Proposito"
    hdr[2].text = "Campos clave"
    hdr[3].text = "Relacion"

    rows = [
        (
            "data_source",
            "Registra la fuente externa.",
            "source_id, name, base_url, update_frequency",
            "1:N con api_request",
        ),
        (
            "location",
            "Almacena puntos de consulta meteorologica.",
            "location_id, latitude, longitude, geom POINT",
            "1:N con forecasts y api_request",
        ),
        (
            "corregimiento_boundary",
            "Guarda poligonos administrativos.",
            "corregimiento_id, province, corregimiento, geom MULTIPOLYGON",
            "Spatial join con location",
        ),
        (
            "api_request",
            "Audita cada llamada a Open-Meteo API.",
            "request_id, source_id, location_id, query_params, requested_at",
            "1:N con daily/hourly forecast",
        ),
        (
            "weather_daily_forecast",
            "Guarda metricas diarias.",
            "forecast_date, temp max/min, precipitation, wind",
            "N:1 con location y api_request",
        ),
        (
            "weather_hourly_forecast",
            "Guarda metricas horarias.",
            "forecast_timestamp, temperature, humidity, precipitation",
            "N:1 con location y api_request",
        ),
    ]
    for values in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(values):
            cells[idx].text = value

    document.add_paragraph(
        f"El script DDL inicial se entrega en el archivo: {SQL_PATH.name}. "
        "Incluye extension PostGIS, llaves primarias, llaves foraneas, restricciones, "
        "indices espaciales GIST y una vista para consultar pronosticos por corregimiento."
    )

    document.add_heading("5. Decisiones de Diseno", level=1)
    add_numbered(
        document,
        [
            "Se separan datos horarios y diarios porque tienen granularidades distintas.",
            "Cada consulta a la API queda auditada para rastrear parametros, endpoint y momento de extraccion.",
            "Las geometras administrativas se almacenan en una tabla independiente para reutilizar el mapa en multiples analisis.",
            "El cruce entre ubicaciones y corregimientos se realiza con funciones espaciales como ST_Within.",
            "El despliegue se plantea con Docker para mantener reproducibilidad entre maquinas del equipo.",
        ],
    )

    document.add_heading("6. Plan de Trello", level=1)
    document.add_paragraph(
        f"Las tareas recomendadas para Trello se entregan tambien en: {TRELLO_PATH.name}. "
        "Se sugieren listas por flujo de trabajo: Backlog, Por hacer, En progreso, Revision y Hecho."
    )
    trello_text = TRELLO_PATH.read_text(encoding="utf-8")
    for line in trello_text.splitlines():
        if line.startswith("## "):
            document.add_heading(line.replace("## ", ""), level=2)
        elif line.startswith("- "):
            document.add_paragraph(line.replace("- ", ""), style="List Bullet")

    document.add_heading("7. Entregables de la Etapa 01", level=1)
    add_bullets(
        document,
        [
            f"Documento de especificacion tecnica en formato DOCX: {DOCX_PATH.name}.",
            f"Diagrama de arquitectura estilo draw.io en formato PNG: {ARCH_IMAGE.name}.",
            f"Script SQL inicial para PostgreSQL + PostGIS: {SQL_PATH.name}.",
            f"Lista de tareas para Trello: {TRELLO_PATH.name}.",
        ],
    )

    document.save(DOCX_PATH)


if __name__ == "__main__":
    create_architecture_image()
    create_docx()
    print(ARCH_IMAGE)
    print(DOCX_PATH)
