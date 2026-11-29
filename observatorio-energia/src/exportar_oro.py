"""
Exporta las tablas de la capa ORO a archivos Parquet.

Lee data/observatorio.duckdb (lo crea dbt build) y guarda cada tabla del
esquema estrella en data/gold/<tabla>.parquet. Esos archivos los usa el
dashboard, y en GitHub Actions se publican como artefacto de la ejecucion.

Uso:
    python -m src.exportar_oro
"""
# ---------------------------------------------------------------------------
# IMPORTS
# ---------------------------------------------------------------------------
from pathlib import Path    # Path: rutas de archivos y carpetas que sirven en Windows y en Linux

import duckdb               # duckdb: la base de datos donde dbt dejo la capa oro

from src import config      # config: las rutas del proyecto (config.RAIZ es la carpeta raiz)
from src.utils import log   # log: escribe un mensaje con la hora al inicio

# Lista con los nombres de las 15 tablas del esquema estrella que crea dbt
# (coincide 1 a 1 con los archivos .sql de dbt/models/marts/). Se exporta una por una.
TABLAS_ORO = [
    # --- 7 Dimensiones conformadas ---
    "dim_mes",
    "dim_fecha",
    "dim_hora",
    "dim_municipio",
    "dim_segmento",
    "dim_recurso",
    "dim_estacion",
    # --- 8 Tablas de hechos (EA2 + Dashboard y Pregunta Propia EA3) ---
    "fact_ventas_mensual",
    "fact_mercado_mensual",
    "fact_mercado_horario",
    "fact_generacion_mensual",
    "fact_generacion_recurso",
    "fact_hidrologia_diaria",
    "fact_clima_diario",
    "fact_clima_ventas_mensual",
]


# ---------------------------------------------------------------------------
# EXPORTAR
# ---------------------------------------------------------------------------
def exportar(ruta_db: Path, carpeta: Path, tablas: list[str]) -> list[Path]:
    """Guarda cada tabla de la base ruta_db en carpeta/<tabla>.parquet.
    Devuelve la lista de archivos creados."""
    carpeta.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(ruta_db), read_only=True)
    archivos = []
    for tabla in tablas:
        archivo = carpeta / f"{tabla}.parquet"
        con.execute(f"COPY {tabla} TO '{archivo.as_posix()}' (FORMAT parquet)")
        filas = con.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
        log(f"   {archivo.name:<34}{filas:>10,} filas")
        archivos.append(archivo)
    con.close()
    return archivos


# ---------------------------------------------------------------------------
# PROGRAMA PRINCIPAL
# ---------------------------------------------------------------------------
def main() -> None:
    log("Exportando la capa oro a Parquet")
    archivos = exportar(
        config.RAIZ / "data" / "observatorio.duckdb",
        config.RAIZ / "data" / "gold",
        TABLAS_ORO,
    )
    log(f"Listo: {len(archivos)} archivos en data/gold/")


if __name__ == "__main__":
    main()
