"""
Pruebas de los calculos del dashboard (dashboard/datos.py) y del asistente IA (src/asistente_ia.py).

Incluye:
  - Las 3 pruebas de la Clase 06 (costos_de_compra, correlacion_por_rezago, demanda_por).
  - 3 pruebas adicionales del equipo sobre lo construido en la Evidencia 3:
      4. test_comparar_episodios_nino_calcula_promedio_y_minimo (Pregunta 1)
      5. test_resumen_clima_y_exposicion_municipio_pregunta_propia (Pregunta 6 propia)
      6. test_asistente_ia_genera_sql_seguro_y_bloquea_ddl (Reto Extra +0,3)

Usan datos de EJEMPLO pequenos, escritos a mano: no necesitan la capa oro ni internet.
Se ejecutan con: python -m pytest -v
"""
import pandas as pd
import pytest

from dashboard.datos import (
    comparar_episodios_nino,
    correlacion_por_rezago,
    costos_de_compra,
    demanda_por,
    resumen_clima_y_exposicion_municipio,
)
from src.asistente_ia import responder_pregunta, validar_sql_seguro


# ---------------------------------------------------------------------------
# PRUEBAS DE LA CLASE 06 (3 pruebas)
# ---------------------------------------------------------------------------
def test_costos_de_compra_calcula_bolsa_contrato_y_sobrecosto():
    # Una venta de 1.000 kWh en enero de 2023
    ventas = pd.DataFrame({"mes_id": [202301], "tipo_compra": ["Bolsa"], "energia_kwh": [1000]})
    # Ese mes la bolsa costo 500 y el contrato 300 COP/kWh
    mercado = pd.DataFrame(
        {
            "mes_id": [202301],
            "precio_bolsa_cop_kwh": [500.0],
            "precio_contrato_cop_kwh": [300.0],
        }
    )
    fila = costos_de_compra(ventas, mercado).iloc[0]
    # 1.000 x 500 = 500.000; 1.000 x 300 = 300.000; la diferencia = 200.000
    assert fila["costo_bolsa"] == 500_000
    assert fila["costo_contrato"] == 300_000
    assert fila["sobrecosto"] == 200_000


def test_correlacion_por_rezago_encuentra_el_rezago_correcto():
    # El efecto repite la causa 2 meses despues: el rezago correcto es 2
    causa = [0, 1, 5, 2, 8, 3, 9, 1, 4, 7]
    efecto = [0, 0] + causa[:-2]
    df = pd.DataFrame({"oni": causa, "precio": efecto})
    rezagos = correlacion_por_rezago(df, "oni", "precio", max_meses=4)
    # La fila con la correlacion mas alta debe ser la del rezago 2, con correlacion 1
    mejor = rezagos.loc[rezagos["correlacion"].idxmax()]
    assert mejor["rezago_meses"] == 2
    assert mejor["correlacion"] == 1.0


def test_demanda_por_hora_promedia_y_pasa_a_mwh():
    # Dos dias: a las 19 h la demanda es 9.000 y 11.000 kWh; a las 3 h, 4.000 y 6.000
    horario = pd.DataFrame({"hora": [19, 19, 3, 3], "demanda_kwh": [9000, 11000, 4000, 6000]})
    resultado = demanda_por(horario, "hora").set_index("hora")
    # Promedios: 10.000 kWh = 10 MWh a las 19 h; 5.000 kWh = 5 MWh a las 3 h
    assert resultado.loc[19, "demanda_mwh"] == 10
    assert resultado.loc[3, "demanda_mwh"] == 5


# ---------------------------------------------------------------------------
# PRUEBAS NUEVAS DEL EQUIPO (3 pruebas sobre la Evidencia 3)
# ---------------------------------------------------------------------------
def test_comparar_episodios_nino_calcula_promedio_y_minimo():
    """Verifica el calculo comparativo de embalses y ONI en los 3 episodios de El Niño (P1)."""
    mensual = pd.DataFrame(
        {
            "mes": pd.to_datetime(
                ["2015-11-01", "2016-03-01", "2023-11-01", "2024-04-01", "2026-04-01", "2026-09-01"]
            ),
            "embalses_pct": [60.0, 40.0, 70.0, 30.0, 62.0, 78.0],
            "oni": [2.4, 2.6, 1.8, 2.0, 1.2, 2.16],
        }
    )
    tabla = comparar_episodios_nino(mensual).set_index("Episodio")

    assert tabla.loc["El Niño 2015-2016", "Embalses promedio (%)"] == 50.0
    assert tabla.loc["El Niño 2015-2016", "Embalses mínimo (%)"] == 40.0
    assert tabla.loc["El Niño 2023-2024", "Embalses mínimo (%)"] == 30.0
    assert tabla.loc["El Niño 2026 (actual)", "Embalses promedio (%)"] == 70.0
    assert tabla.loc["El Niño 2026 (actual)", "ONI máximo (°C)"] == 2.16


def test_resumen_clima_y_exposicion_municipio_pregunta_propia():
    """Verifica el resumen municipal de la Pregunta 6 que integra clima IDEAM, DIVIPOLA y exposicion EnerAndes."""
    df_ejemplo = pd.DataFrame(
        {
            "mes_id": [202601, 202602, 202601],
            "municipio_id": ["05001", "05001", "05837"],
            "municipio": ["MEDELLÍN", "MEDELLÍN", "TURBO"],
            "energia_total_gwh": [30.0, 20.0, 10.0],
            "energia_bolsa_gwh": [6.0, 4.0, 2.5],
            "facturacion_millones_cop": [30000.0, 20000.0, 10000.0],
            "sobrecosto_bolsa_millones_cop": [1200.0, 800.0, 500.0],
            "lluvia_mensual_mm": [100.0, 200.0, 250.0],
            "temp_media_c": [18.0, 19.0, 27.5],
        }
    )
    resumen = resumen_clima_y_exposicion_municipio(df_ejemplo).set_index("municipio")

    # Medellin: 50 GWh total, 10 GWh bolsa -> 20.0 % exposicion, lluvia media 150 mm, sobrecosto 2000 MM
    assert resumen.loc["MEDELLÍN", "energia_total_gwh"] == 50.0
    assert resumen.loc["MEDELLÍN", "energia_bolsa_gwh"] == 10.0
    assert resumen.loc["MEDELLÍN", "pct_exposicion_bolsa"] == 20.0
    assert resumen.loc["MEDELLÍN", "lluvia_mensual_mm"] == 150.0
    assert resumen.loc["MEDELLÍN", "sobrecosto_bolsa_millones_cop"] == 2000.0
    assert resumen.loc["TURBO", "pct_exposicion_bolsa"] == 25.0


def test_asistente_ia_genera_sql_seguro_y_bloquea_ddl(tmp_path, monkeypatch):
    """Verifica que el asistente Text-to-SQL responda con datos de ejemplo y bloquee sentencias destructivas."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    # 1. Bloqueo de sentencias DDL/DML
    with pytest.raises(ValueError):
        validar_sql_seguro("DROP TABLE fact_mercado_mensual")
    with pytest.raises(ValueError):
        validar_sql_seguro("SELECT * FROM fact_mercado_mensual; DELETE FROM fact_mercado_mensual")

    # 2. Ejecucion sobre un Parquet de ejemplo en carpeta temporal
    pd.DataFrame(
        {
            "mes_id": [202608],
            "periodo": ["2026-08"],
            "precio_bolsa_cop_kwh": [654.2],
            "precio_contrato_cop_kwh": [315.0],
            "embalses_pct": [76.5],
            "aportes_pct": [88.0],
            "oni": [2.16],
            "fase_enso": ["El Niño"],
        }
    ).to_parquet(tmp_path / "fact_mercado_mensual.parquet")

    resp = responder_pregunta(
        "¿Cuál fue el precio de bolsa promedio en agosto de 2026?",
        carpeta_oro=tmp_path,
    )
    assert "SELECT" in resp["sql"].upper()
    assert len(resp["resultado"]) == 1
    assert resp["resultado"].iloc[0]["precio_bolsa_cop_kwh"] == 654.2
