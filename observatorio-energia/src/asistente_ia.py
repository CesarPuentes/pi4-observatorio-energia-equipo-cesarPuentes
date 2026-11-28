"""
Reto Extra (+0,3): Asistente de Datos con IA (Text-to-SQL sobre la Capa Oro).

Recibe una pregunta en lenguaje natural (ej. "¿cual fue el precio de bolsa promedio en agosto de 2026?"),
genera la consulta SQL contra las tablas de la Capa Oro usando un modelo de lenguaje (Gemini u OpenAI
mediante API REST sin exponer claves en el repositorio, leidas desde variables de entorno o .env)
con un motor semantico de respaldo (fallback determinista) cuando no se configura una clave de API,
valida que el SQL sea estrictamente de solo lectura (SELECT / WITH) y devuelve la respuesta tabular.

Limites y errores documentados:
  1. Seguridad (Guardrails): bloquea cualquier sentencia DDL/DML (DROP, DELETE, UPDATE, INSERT, ALTER, COPY).
  2. Alcance temporal: precios horarios y generacion por recurso cubren 2024-01 a 2026-09; precios diarios
     y ventas cubren 2023-01 a 2026-09; embalses cubren 2015-01 a 2026-09; clima IDEAM cubre 2025-01 a 2026-07.
  3. Ambigüedad semantica: preguntas fuera del dominio energetico/climatico o sobre tablas inexistentes
     se rechazan o se redirigen a una consulta explicativa segura.
  4. Disponibilidad de API: si la clave GEMINI_API_KEY / OPENAI_API_KEY no esta definida o falla la red,
     el asistente informa el estado y utiliza el traductor semantico determinista local sobre el esquema oro.

Uso desde terminal:
    python -m src.asistente_ia "¿Cuál fue el precio de bolsa promedio en agosto de 2026?"
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd
import requests
from dotenv import load_dotenv

from src import config

# Carga variables desde .env si existe localmente (nunca se sube a GitHub: esta en .gitignore)
load_dotenv(config.RAIZ / ".env")

PALABRAS_PROHIBIDAS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|REPLACE|GRANT|REVOKE|ATTACH|DETACH|COPY|EXPORT|IMPORT|PRAGMA|INSTALL|LOAD)\b",
    re.IGNORECASE,
)

ESQUEMA_ORO_PROMPT = """
Eres un asistente experto en DuckDB SQL para el Observatorio de Energia y Clima de EnerAndes.
Responde UNICAMENTE con una consulta SQL valida en DuckDB (solo SELECT o WITH, sin bloques markdown) usando estas tablas de la capa oro:
- fact_mercado_mensual(mes_id, mes, periodo, embalses_pct, aportes_pct, aportes_gwh_dia, precio_bolsa_cop_kwh, precio_contrato_cop_kwh, oni, fase_enso)
- fact_generacion_mensual(generacion_mensual_id, mes_id, mes, tipo, energia_gwh, participacion_pct, oni, fase_enso)
- fact_mercado_horario(mercado_horario_id, fecha, hora, dia_semana, dia_nombre, mes, precio_bolsa_cop_kwh, precio_cop_kwh, demanda_real_kwh, demanda_kwh, demanda_real_mwh, costo_horario_bolsa_cop)
- fact_ventas_mensual(venta_id, mes_id, fecha, municipio_id, cod_mpio, segmento_id, tipo_compra, energia_kwh, valor_cop, clientes, precio_unitario_cop_kwh)
- fact_clima_ventas_mensual(clima_ventas_id, mes_id, mes, municipio_id, cod_mpio, municipio, energia_total_gwh, energia_bolsa_gwh, energia_contrato_gwh, pct_exposicion_bolsa, facturacion_millones_cop, clientes_totales, lluvia_mensual_mm, temp_media_c, precio_bolsa_cop_kwh, precio_contrato_cop_kwh, sobrecosto_bolsa_millones_cop, oni, fase_enso)
- dim_municipio(municipio_id, cod_mpio, municipio, departamento, latitud, longitud)
- dim_segmento(segmento_id, segmento)
- dim_mes(mes_id, periodo, anio, mes, trimestre, oni, fase_enso)
"""

MESES_ES = {
    "enero": "01",
    "febrero": "02",
    "marzo": "03",
    "abril": "04",
    "mayo": "05",
    "junio": "06",
    "julio": "07",
    "agosto": "08",
    "septiembre": "09",
    "octubre": "10",
    "noviembre": "11",
    "diciembre": "12",
}


def validar_sql_seguro(sql: str) -> str:
    """
    Verifica que el SQL generado sea una unica sentencia SELECT o WITH de solo lectura.
    Lanza ValueError si contiene instrucciones DDL/DML o multiples sentencias.
    """
    limpio = sql.strip()
    limpio = re.sub(r"^```(?:sql)?\s*", "", limpio, flags=re.IGNORECASE)
    limpio = re.sub(r"\s*```$", "", limpio)
    limpio = limpio.strip().rstrip(";").strip()

    if not limpio:
        raise ValueError("La consulta SQL generada esta vacia.")
    if ";" in limpio:
        raise ValueError("Por seguridad solo se permite ejecutar una unica sentencia SQL.")
    if PALABRAS_PROHIBIDAS.search(limpio):
        raise ValueError("Consulta bloqueada por seguridad: contiene palabras reservadas DDL/DML no permitidas.")
    if not re.match(r"^(SELECT|WITH)\b", limpio, flags=re.IGNORECASE):
        raise ValueError("Solo se permiten consultas de lectura que inicien con SELECT o WITH.")
    return limpio


def _generar_sql_con_llm(pregunta: str) -> tuple[str | None, str]:
    """
    Intenta generar el SQL usando GEMINI_API_KEY o OPENAI_API_KEY desde variables de entorno.
    Devuelve (sql, proveedor) o (None, motivo_fallback).
    """
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    if gemini_key:
        try:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash:generateContent?key={gemini_key}"
            )
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": f"{ESQUEMA_ORO_PROMPT}\n\nPregunta del usuario: {pregunta}\nSQL:"
                            }
                        ]
                    }
                ]
            }
            resp = requests.post(url, json=payload, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            texto = data["candidates"][0]["content"]["parts"][0]["text"]
            return validar_sql_seguro(texto), "Gemini API (LLM)"
        except Exception as exc:
            return None, f"Fallback local (error en Gemini API: {exc})"

    if openai_key:
        try:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"}
            payload = {
                "model": "gpt-4o-mini",
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": ESQUEMA_ORO_PROMPT},
                    {"role": "user", "content": pregunta},
                ],
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=20)
            resp.raise_for_status()
            texto = resp.json()["choices"][0]["message"]["content"]
            return validar_sql_seguro(texto), "OpenAI API (LLM)"
        except Exception as exc:
            return None, f"Fallback local (error en OpenAI API: {exc})"

    return None, "Motor semántico Text-to-SQL local (sin clave API en .env)"


def generar_sql_determinista(pregunta: str) -> str:
    """
    Traductor Text-to-SQL determinista basado en patrones semanticos del dominio
    para responder preguntas en lenguaje natural sobre la capa oro sin depender de red.
    """
    p = pregunta.lower().strip()

    # Si el usuario intenta inyectar comandos destructivos en su pregunta
    if re.search(r"\b(drop\s+table|delete\s+from|truncate\s+table|update\s+\w+\s+set)\b", p):
        raise ValueError("Solicitud rechazada por seguridad: intento de operacion destructiva (DDL/DML).")

    # Detectar mes y anio especificos (ej. "agosto de 2026" o "2026-08")
    periodo_match = re.search(r"\b(20\d{2})-(0[1-9]|1[0-2])\b", p)
    periodo_filtro = periodo_match.group(0) if periodo_match else None
    if not periodo_filtro:
        for nombre_mes, num_mes in MESES_ES.items():
            m = re.search(rf"\b{nombre_mes}\s+(?:de\s+|del\s+)?(20\d{{2}})\b", p)
            if m:
                periodo_filtro = f"{m.group(1)}-{num_mes}"
                break

    # 1. Precio de bolsa en un mes especifico o por fase ENSO
    if "precio" in p and ("bolsa" in p or "contrato" in p):
        if periodo_filtro:
            mes_id = int(periodo_filtro.replace("-", ""))
            return (
                "SELECT periodo, precio_bolsa_cop_kwh, precio_contrato_cop_kwh, "
                "embalses_pct, aportes_pct, oni, fase_enso "
                f"FROM fact_mercado_mensual WHERE mes_id = {mes_id}"
            )
        if "fase" in p or "niño" in p or "nino" in p or "niña" in p or "enso" in p:
            return (
                "SELECT fase_enso, COUNT(*) AS meses, "
                "ROUND(AVG(precio_bolsa_cop_kwh), 1) AS precio_bolsa_promedio_cop_kwh, "
                "ROUND(AVG(precio_contrato_cop_kwh), 1) AS precio_contrato_promedio_cop_kwh, "
                "ROUND(AVG(embalses_pct), 1) AS embalses_promedio_pct "
                "FROM fact_mercado_mensual "
                "WHERE precio_bolsa_cop_kwh IS NOT NULL "
                "GROUP BY fase_enso ORDER BY precio_bolsa_promedio_cop_kwh DESC"
            )
        return (
            "SELECT periodo, precio_bolsa_cop_kwh, precio_contrato_cop_kwh, embalses_pct, fase_enso "
            "FROM fact_mercado_mensual WHERE precio_bolsa_cop_kwh IS NOT NULL "
            "ORDER BY mes_id DESC LIMIT 12"
        )

    # 2. Embalses / riesgo hidrico
    if "embalse" in p or "volumen" in p or "hídrico" in p or "hidrico" in p:
        return (
            "SELECT fase_enso, COUNT(*) AS meses_observados, "
            "ROUND(AVG(embalses_pct), 1) AS embalses_promedio_pct, "
            "ROUND(MIN(embalses_pct), 1) AS embalses_minimo_pct, "
            "ROUND(AVG(aportes_pct), 1) AS aportes_promedio_pct "
            "FROM fact_mercado_mensual GROUP BY fase_enso ORDER BY embalses_minimo_pct ASC"
        )

    # 3. Generacion por tipo / matriz energetica
    if "generaci" in p or "térmica" in p or "termica" in p or "hidráulica" in p or "solar" in p:
        return (
            "SELECT fase_enso, tipo, ROUND(SUM(energia_gwh), 1) AS energia_total_gwh, "
            "ROUND(AVG(participacion_pct), 1) AS participacion_media_pct "
            "FROM fact_generacion_mensual GROUP BY fase_enso, tipo "
            "ORDER BY fase_enso, energia_total_gwh DESC"
        )

    # 4. Hora pico / demanda horaria
    if "hora" in p or "pico" in p or "demanda" in p:
        return (
            "SELECT hora, ROUND(AVG(demanda_kwh) / 1000.0, 1) AS demanda_media_mwh, "
            "ROUND(AVG(precio_cop_kwh), 1) AS precio_medio_cop_kwh "
            "FROM fact_mercado_horario GROUP BY hora ORDER BY demanda_media_mwh DESC LIMIT 10"
        )

    # 5. Clima / lluvia / temperatura por municipio (Pregunta 6)
    if "lluvia" in p or "precipitaci" in p or "temperatura" in p or "clima" in p:
        return (
            "SELECT municipio, COUNT(*) AS meses, "
            "ROUND(AVG(lluvia_mensual_mm), 1) AS lluvia_media_mm, "
            "ROUND(AVG(temp_media_c), 2) AS temp_media_c, "
            "ROUND(SUM(energia_total_gwh), 2) AS energia_total_gwh, "
            "ROUND(AVG(pct_exposicion_bolsa), 1) AS pct_exposicion_bolsa "
            "FROM fact_clima_ventas_mensual WHERE lluvia_mensual_mm IS NOT NULL "
            "GROUP BY municipio ORDER BY energia_total_gwh DESC"
        )

    # 6. Municipio / segmento / sobrecosto / ventas EnerAndes
    return (
        "SELECT municipio, ROUND(SUM(energia_total_gwh), 2) AS energia_total_gwh, "
        "ROUND(SUM(energia_bolsa_gwh), 2) AS energia_bolsa_gwh, "
        "ROUND(AVG(pct_exposicion_bolsa), 1) AS pct_exposicion_bolsa, "
        "ROUND(SUM(sobrecosto_bolsa_millones_cop), 1) AS sobrecosto_bolsa_millones_cop "
        "FROM fact_clima_ventas_mensual GROUP BY municipio "
        "ORDER BY sobrecosto_bolsa_millones_cop DESC LIMIT 10"
    )


def responder_pregunta(
    pregunta: str,
    carpeta_oro: Path | None = None,
) -> dict:
    """
    Traduce una pregunta en lenguaje natural a SQL sobre la Capa Oro, valida su seguridad
    y la ejecuta en una conexion DuckDB en memoria registrada con los Parquet de data/gold/.
    """
    carpeta = carpeta_oro if carpeta_oro is not None else (config.RAIZ / "data" / "gold")

    # 1. Intentar con LLM si hay API key; si no, usar motor determinista
    sql_llm, fuente_motor = _generar_sql_con_llm(pregunta)
    if sql_llm is not None:
        sql_final = sql_llm
    else:
        sql_final = validar_sql_seguro(generar_sql_determinista(pregunta))

    # 2. Ejecutar en DuckDB contra las tablas Parquet de data/gold/
    con = duckdb.connect(":memory:")
    for archivo in sorted(carpeta.glob("*.parquet")):
        con.execute(
            f"CREATE VIEW {archivo.stem} AS SELECT * FROM read_parquet('{archivo.as_posix()}')"
        )
    df_resultado = con.execute(sql_final).df()
    con.close()

    return {
        "pregunta": pregunta,
        "sql": sql_final,
        "motor": fuente_motor,
        "resultado": df_resultado,
    }


def main() -> None:
    pregunta = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else "¿Cuál fue el precio de bolsa promedio en agosto de 2026?"
    )
    respuesta = responder_pregunta(pregunta)
    print(f"Pregunta : {respuesta['pregunta']}")
    print(f"Motor    : {respuesta['motor']}")
    print(f"SQL      : {respuesta['sql']}\n")
    print(respuesta["resultado"].to_string(index=False))


if __name__ == "__main__":
    main()
