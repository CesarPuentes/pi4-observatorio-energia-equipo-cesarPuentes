"""
Pruebas automaticas de la exportacion de la capa oro y resumen de GitHub Actions.

Incluye:
  1. test_exporta_un_parquet_por_tabla (de la Clase 05): crea una base DuckDB
     pequena en una carpeta temporal, la exporta y comprueba que quede un Parquet
     por tabla con sus filas.
  2. test_tablas_oro_coincide_con_modelos_marts_dbt (del equipo): verifica que la
     lista TABLAS_ORO coincida exactamente con los modelos .sql de dbt/models/marts/.
  3. test_resumen_actions_escribe_markdown_en_step_summary (del equipo): verifica que
     src/resumen_actions.py escriba la tabla Markdown en el archivo indicado por
     GITHUB_STEP_SUMMARY.

Uso:
    python -m pytest -v
"""
# ---------------------------------------------------------------------------
# IMPORTS
# ---------------------------------------------------------------------------
import duckdb
import pandas as pd

from src import config
from src.exportar_oro import TABLAS_ORO, exportar
from src.resumen_actions import main as ejecutar_resumen_actions


def test_exporta_un_parquet_por_tabla(tmp_path):
    # --- 1. Preparar: una base con dos tablas de ejemplo ---
    ruta_db = tmp_path / "ejemplo.duckdb"
    con = duckdb.connect(str(ruta_db))
    con.execute("CREATE TABLE dim_mes AS SELECT * FROM range(3) t(mes_id)")
    con.execute(
        "CREATE TABLE dim_segmento AS SELECT 'Residencial' AS segmento "
        "UNION ALL SELECT 'Industrial'"
    )
    con.close()

    # --- 2. Ejecutar: exportar las dos tablas a la carpeta gold ---
    archivos = exportar(ruta_db, tmp_path / "gold", ["dim_mes", "dim_segmento"])

    # --- 3. Comprobar ---
    assert [a.name for a in archivos] == ["dim_mes.parquet", "dim_segmento.parquet"]
    assert len(pd.read_parquet(tmp_path / "gold" / "dim_mes.parquet")) == 3
    assert len(pd.read_parquet(tmp_path / "gold" / "dim_segmento.parquet")) == 2


def test_tablas_oro_coincide_con_modelos_marts_dbt():
    """Verifica que TABLAS_ORO incluya todos los modelos .sql de dbt/models/marts/."""
    carpeta_marts = config.DIR_DBT / "models" / "marts"
    modelos_sql = {archivo.stem for archivo in carpeta_marts.glob("*.sql")}
    assert set(TABLAS_ORO) == modelos_sql
    assert len(TABLAS_ORO) == len(modelos_sql)


def test_resumen_actions_escribe_markdown_en_step_summary(tmp_path, monkeypatch):
    """Verifica que resumen_actions genere la tabla Markdown con el conteo de filas en GITHUB_STEP_SUMMARY."""
    carpeta_oro = tmp_path / "gold"
    carpeta_oro.mkdir()
    pd.DataFrame({"mes_id": [202601, 202602, 202603]}).to_parquet(carpeta_oro / "dim_mes.parquet")
    pd.DataFrame({"segmento": ["Residencial", "Industrial"]}).to_parquet(
        carpeta_oro / "dim_segmento.parquet"
    )

    archivo_summary = tmp_path / "step_summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(archivo_summary))

    ejecutar_resumen_actions(carpeta=carpeta_oro)

    contenido = archivo_summary.read_text(encoding="utf-8")
    assert "| Tabla | Filas |" in contenido
    assert "| dim_mes | 3 |" in contenido
    assert "| dim_segmento | 2 |" in contenido
