"""
Configuracion central del pipeline.
Todo lo que puede cambiar (fechas, URLs, rutas) vive AQUI y no regado en el codigo.
Si hay que cambiar una fecha o una URL, se cambia en este archivo y en ningun otro.
"""
# ---------------------------------------------------------------------------
# IMPORTS (traer codigo que ya existe)
# ---------------------------------------------------------------------------
from datetime import date   # datetime: libreria de Python para fechas y horas.
                            # date sirve para escribir una fecha: date(2026, 1, 1)
from pathlib import Path    # pathlib: libreria de Python para manejar rutas de
                            # carpetas y archivos sin preocuparse por / o \

# --- Rango de fechas a extraer --------------------------------------------
# Ampliado a mas de 2 anios (desde el 1 de enero de 2024 hasta el 30 de septiembre de 2026).
FECHA_INICIO = date(2024, 1, 1)     # primer dia que se descarga
FECHA_FIN = date(2026, 9, 30)       # ultimo dia que se descarga

# --- Rutas (relativas a la raiz del proyecto) ------------------------------
# __file__ es la ruta de ESTE archivo (src/config.py).
# .resolve() la vuelve ruta completa; .parent sube una carpeta.
# Dos veces .parent: de src/config.py sube a src/ y luego a la raiz del proyecto.
RAIZ = Path(__file__).resolve().parent.parent
DIR_INSUMOS = RAIZ / "data" / "insumos"     # el operador / une partes de una ruta
DIR_BRONZE = RAIZ / "data" / "bronze"       # aqui se guardan los datos descargados (capa bronce)
DIR_SILVER = RAIZ / "data" / "silver"       # capa plata: los datos ya limpios
DIR_DOCS = RAIZ / "docs"                    # documentacion: perfilamiento, reporte de calidad
DIR_GOLD = RAIZ / "data" / "gold"           # carpeta donde exportar_oro.py guarda los Parquet de capa oro
DIR_SAMPLE = RAIZ / "data" / "sample"       # muestras de las primeras 200 filas en CSV
SAMPLE_FILAS = 200                          # cantidad de filas por archivo de muestra
DUCKDB_ORO = RAIZ / "data" / "observatorio.duckdb"
DIR_DBT = RAIZ / "dbt"
DIR_CONSULTAS_ORO = RAIZ / "consultas" / "oro"
REPORTE_CALIDAD = DIR_DOCS / "reporte_calidad.md"


# --- Fuente 1: API de XM (mercado electrico) -------------------------------
XM_URL = "https://servapibi.xm.com.co/{periodo}"   # periodo: hourly | daily | lists
XM_MAX_DIAS = 30                                    # la API no acepta rangos mas largos
# Historia desde 2015 para los embalses: permite comparar 2026 con El Nino 2015-2016 y 2023-2024 (Pregunta 1)
FECHA_HISTORIA = date(2015, 1, 1)
# Desde 2023 para precios diarios y aportes: cubre todo el periodo de ventas de EnerAndes 2023-2026 (Preguntas 2 y 5)
FECHA_PRECIO = date(2023, 1, 1)
XM_METRICAS = [
    # Lista de tuplas. Cada tupla define una metrica a descargar:
    # (MetricId, Entity, periodo, nombre del archivo en bronce, fecha_inicio)
    # --- Por HORA (2024-01-01 a 2026-09-30) ---
    ("PrecBolsNaci", "Sistema", "hourly", "xm_precio_bolsa", FECHA_INICIO),             # precio de bolsa por hora
    ("DemaReal", "Sistema", "hourly", "xm_demanda", FECHA_INICIO),                      # demanda real por hora
    ("Gene", "Recurso", "hourly", "xm_generacion_recurso", FECHA_INICIO),               # generacion por planta (recurso)
    # --- Por DIA (1 fila por dia, rapidas: desde 2015 o 2023) ---
    ("PorcVoluUtilDiar", "Sistema", "daily", "xm_embalses", FECHA_HISTORIA),            # % de embalses por dia (desde 2015)
    ("PPPrecBolsNaci", "Sistema", "daily", "xm_precio_bolsa_diario", FECHA_PRECIO),     # precio de bolsa diario ponderado (desde 2023)
    ("PrecPromCont", "Sistema", "daily", "xm_precio_contrato", FECHA_PRECIO),           # precio promedio de contratos (desde 2023)
    ("AporEner", "Sistema", "daily", "xm_aportes", FECHA_PRECIO),                       # aportes hidricos en energia kWh (desde 2023)
    ("AporEnerMediHist", "Sistema", "daily", "xm_aportes_media", FECHA_PRECIO),         # media historica de aportes kWh (desde 2023)
    # --- Catalogos (lists, sin rango de fechas) ---
    ("ListadoRecursos", "Sistema", "lists", "xm_listado_recursos", FECHA_FIN),          # catalogo de plantas
]
XM_LISTAS = [
    ("ListadoRecursos", "Sistema", "xm_listado_recursos"),
]

# --- Fuente 2: IDEAM en datos.gov.co (API Socrata / SoQL) ------------------
IDEAM_URL = "https://www.datos.gov.co/resource/s54a-sgyg.json"              # precipitacion
IDEAM_TEMPERATURA_URL = "https://www.datos.gov.co/resource/sbwg-7ju4.json"  # temperatura del aire
IDEAM_DEPARTAMENTO = "ANTIOQUIA"
IDEAM_DIAS_VENTANA = 15         # bloques de 15 dias reducen a la mitad las consultas SoQL sin provocar timeout
# Ampliado a minimo 1 anio (desde el 1 de enero de 2025 hasta FECHA_FIN).
IDEAM_FECHA_INICIO = date(2025, 1, 1)

# --- Fuente 3: NOAA, indice de El Nino (archivo de texto) ------------------
NOAA_ONI_URL = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"

# --- Fuente 4: archivo interno de EnerAndes (Excel) ------------------------
ENERANDES_EXCEL = DIR_INSUMOS / "ventas_enerandes_2023_2026.xlsx"

# --- Fuente 5 (propia): DIVIPOLA - DANE en datos.gov.co --------------------
DIVIPOLA_URL = "https://www.datos.gov.co/resource/gdxc-w37w.json"

# --- Comportamiento HTTP ---------------------------------------------------
HTTP_TIMEOUT = 60       # segundos que se espera una respuesta antes de reintentar
HTTP_REINTENTOS = 4     # intentos ante fallas de red o del servidor
