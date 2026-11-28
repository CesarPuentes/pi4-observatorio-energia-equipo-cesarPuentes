"""
Los DATOS y los CALCULOS del dashboard.

Lee las tablas de la capa oro (data/gold/*.parquet) y calcula lo que necesitan
las 6 preguntas de negocio del reto (incluida la Pregunta 6 propia del equipo).
Esta separado de app.py para poder PROBARLO con pytest (tests/test_dashboard.py)
sin abrir la pagina web.
"""
from pathlib import Path

import pandas as pd

# La carpeta de la capa oro: dos niveles arriba de este archivo (la raiz) + data/gold
CARPETA_ORO = Path(__file__).resolve().parent.parent / "data" / "gold"


def cargar(tabla: str, carpeta: Path | None = None) -> pd.DataFrame:
    """Lee una tabla de la capa oro. Ejemplo: cargar("fact_mercado_mensual")."""
    base = carpeta if carpeta is not None else CARPETA_ORO
    df = pd.read_parquet(base / f"{tabla}.parquet")
    for columna in ("mes", "fecha"):
        if columna in df.columns:
            df[columna] = pd.to_datetime(df[columna])
    return df


def ventas_con_nombres(carpeta: Path | None = None) -> pd.DataFrame:
    """Las ventas con el nombre del municipio y del segmento (une el hecho con sus dimensiones)."""
    ventas = cargar("fact_ventas_mensual", carpeta)
    municipios = cargar("dim_municipio", carpeta)[["municipio_id", "municipio", "departamento"]]
    segmentos = cargar("dim_segmento", carpeta)[["segmento_id", "segmento"]]
    return (
        ventas.merge(municipios, on="municipio_id", how="left")
        .merge(segmentos, on="segmento_id", how="left")
    )


def costos_de_compra(ventas: pd.DataFrame, mercado: pd.DataFrame) -> pd.DataFrame:
    """
    Pregunta 5: cuanto cuesta la energia de cada venta si se compra en BOLSA
    o por CONTRATO, con los precios reales de XM del mismo mes.

    ventas:  necesita mes_id, tipo_compra y energia_kwh
    mercado: necesita mes_id, precio_bolsa_cop_kwh y precio_contrato_cop_kwh
    Devuelve las ventas con 3 columnas nuevas, en pesos:
      costo_bolsa:    la energia x el precio de bolsa del mes
      costo_contrato: la energia x el precio de contrato del mes
      sobrecosto:     costo_bolsa - costo_contrato (positivo = la bolsa salio mas cara)
    """
    df = ventas.merge(
        mercado[["mes_id", "precio_bolsa_cop_kwh", "precio_contrato_cop_kwh"]],
        on="mes_id",
        how="left",
    )
    df["costo_bolsa"] = df["energia_kwh"] * df["precio_bolsa_cop_kwh"]
    df["costo_contrato"] = df["energia_kwh"] * df["precio_contrato_cop_kwh"]
    df["sobrecosto"] = df["costo_bolsa"] - df["costo_contrato"]
    return df


def correlacion_por_rezago(
    df: pd.DataFrame,
    causa: str,
    efecto: str,
    max_meses: int = 6,
) -> pd.DataFrame:
    """
    Pregunta 2: con cuantos meses de rezago se nota la CAUSA (por ejemplo, el ONI)
    en el EFECTO (por ejemplo, el precio de bolsa).

    Para cada rezago k = 0, 1, ..., max_meses compara la causa de hace k meses
    con el efecto de hoy. La correlacion va de -1 a 1: cerca de 1 = suben juntos.
    df debe estar ordenado por mes, una fila por mes.
    """
    filas = []
    for k in range(max_meses + 1):
        r = df[causa].shift(k).corr(df[efecto])
        filas.append({"rezago_meses": k, "correlacion": round(float(r), 2)})
    return pd.DataFrame(filas)


def demanda_por(df: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Pregunta 4: la demanda promedio por hora, por dia de la semana o por mes, en MWh."""
    col_demanda = "demanda_kwh" if "demanda_kwh" in df.columns else "demanda_real_kwh"
    resultado = df.groupby(columna, as_index=False)[col_demanda].mean()
    resultado["demanda_mwh"] = (resultado[col_demanda] / 1000.0).round(0)
    return resultado[[columna, "demanda_mwh"]]


def comparar_episodios_nino(mensual: pd.DataFrame) -> pd.DataFrame:
    """
    Pregunta 1: compara el nivel promedio y minimo de los embalses (%) y el ONI maximo
    durante los tres episodios de El Niño (2015-2016, 2023-2024 y 2026).
    """
    df = mensual.copy()
    df["mes"] = pd.to_datetime(df["mes"])
    episodios = {
        "El Niño 2015-2016": ("2015-09-01", "2016-04-30"),
        "El Niño 2023-2024": ("2023-10-01", "2024-04-30"),
        "El Niño 2026 (actual)": ("2026-01-01", "2026-09-30"),
    }
    filas = []
    for nombre, (ini, fin) in episodios.items():
        tramo = df[(df["mes"] >= ini) & (df["mes"] <= fin)]
        filas.append(
            {
                "Episodio": nombre,
                "Embalses promedio (%)": round(float(tramo["embalses_pct"].mean()), 1),
                "Embalses mínimo (%)": round(float(tramo["embalses_pct"].min()), 1),
                "ONI máximo (°C)": round(float(tramo["oni"].max()), 2) if "oni" in tramo else None,
            }
        )
    return pd.DataFrame(filas)


def resumen_clima_y_exposicion_municipio(clima_ventas: pd.DataFrame) -> pd.DataFrame:
    """
    Pregunta 6 (Pregunta propia del equipo): resume por municipio de Antioquia la lluvia
    mensual promedio (mm), la temperatura media (°C), la energia total vendida (GWh),
    la energia expuesta en bolsa (GWh y %) y el sobrecosto neto en bolsa (millones COP).
    """
    agrupado = (
        clima_ventas.groupby(["municipio_id", "municipio"], as_index=False)
        .agg(
            meses_observados=("mes_id", "count"),
            energia_total_gwh=("energia_total_gwh", "sum"),
            energia_bolsa_gwh=("energia_bolsa_gwh", "sum"),
            facturacion_millones_cop=("facturacion_millones_cop", "sum"),
            sobrecosto_bolsa_millones_cop=("sobrecosto_bolsa_millones_cop", "sum"),
            lluvia_mensual_mm=("lluvia_mensual_mm", "mean"),
            temp_media_c=("temp_media_c", "mean"),
        )
    )
    agrupado["pct_exposicion_bolsa"] = (
        100.0 * agrupado["energia_bolsa_gwh"] / agrupado["energia_total_gwh"].replace(0, pd.NA)
    ).astype(float).round(1)
    agrupado["energia_total_gwh"] = agrupado["energia_total_gwh"].round(2)
    agrupado["energia_bolsa_gwh"] = agrupado["energia_bolsa_gwh"].round(2)
    agrupado["facturacion_millones_cop"] = agrupado["facturacion_millones_cop"].round(1)
    agrupado["sobrecosto_bolsa_millones_cop"] = agrupado["sobrecosto_bolsa_millones_cop"].round(1)
    agrupado["lluvia_mensual_mm"] = agrupado["lluvia_mensual_mm"].round(1)
    agrupado["temp_media_c"] = agrupado["temp_media_c"].round(2)
    return agrupado.sort_values("energia_total_gwh", ascending=False).reset_index(drop=True)
