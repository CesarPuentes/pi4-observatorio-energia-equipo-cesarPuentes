"""
Dashboard del Observatorio Energia y Clima, con Streamlit.

Responde las 6 preguntas de negocio del reto (incluida la pregunta propia del equipo)
y el Reto Extra (Asistente IA Text-to-SQL) con las tablas de la capa oro (data/gold/*.parquet).
Se ejecuta desde la raiz del proyecto con:
    streamlit run dashboard/app.py
y se abre en el navegador: http://localhost:8501
"""
import sys
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
DIR_DASHBOARD = Path(__file__).resolve().parent
for ruta in (str(DIR_DASHBOARD), str(RAIZ_PROYECTO)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

import streamlit as st

from datos import (
    cargar,
    comparar_episodios_nino,
    correlacion_por_rezago,
    costos_de_compra,
    demanda_por,
    resumen_clima_y_exposicion_municipio,
    ventas_con_nombres,
)
from src.asistente_ia import responder_pregunta

# --- Configuracion de la pagina -------------------------------------------
st.set_page_config(page_title="Observatorio Energía y Clima · EnerAndes", layout="wide")


@st.cache_data
def leer_todo():
    return {
        "mensual": cargar("fact_mercado_mensual"),
        "horario": cargar("fact_mercado_horario"),
        "generacion": cargar("fact_generacion_mensual"),
        "ventas": ventas_con_nombres(),
        "clima_ventas": cargar("fact_clima_ventas_mensual"),
    }


datos = leer_todo()
mensual = datos["mensual"].sort_values("mes").reset_index(drop=True)
mensual["fase_enso"] = mensual["fase_enso"].fillna("Sin dato")

# --- Encabezado ------------------------------------------------------------
st.title("Observatorio Energía y Clima · EnerAndes S.A.S. E.S.P.")
st.caption(
    "¿Nos vamos a apagar? Integración de XM, IDEAM, NOAA, EnerAndes y DANE DIVIPOLA · "
    "Actualizado automáticamente por GitHub Actions."
)

# --- FILTROS en la barra lateral -------------------------------------------
st.sidebar.header("Filtros Globales")
anios = mensual["mes"].dt.year
desde, hasta = st.sidebar.slider(
    "Rango de años",
    int(anios.min()),
    int(anios.max()),
    (int(anios.min()), int(anios.max())),
)
opciones_fase = ["El Niño", "Neutral", "La Niña", "Sin dato"]
fases = st.sidebar.multiselect("Fase ENSO", opciones_fase, default=opciones_fase)

ventas = datos["ventas"]
municipios = st.sidebar.multiselect(
    "Municipio (Antioquia)",
    sorted(ventas["municipio"].dropna().unique()),
    placeholder="Todos los municipios",
)
segmentos = st.sidebar.multiselect(
    "Segmento de cliente",
    sorted(ventas["segmento"].dropna().unique()),
    placeholder="Todos los segmentos",
)
tipos_compra = st.sidebar.multiselect(
    "Tipo de compra",
    sorted(ventas["tipo_compra"].dropna().unique()),
    placeholder="Contrato y Bolsa",
)

filtro = mensual[(anios >= desde) & (anios <= hasta) & mensual["fase_enso"].isin(fases)]

# --- KPIs principales (6 indicadores ejecutivos) ---------------------------
ultimo = mensual.dropna(subset=["embalses_pct"]).iloc[-1]
ultimo_precio = mensual.dropna(subset=["precio_bolsa_cop_kwh"]).iloc[-1]
ultimo_oni = mensual.dropna(subset=["oni"]).iloc[-1]
gen = datos["generacion"]
ultimo_gen = gen[gen["mes"] == gen["mes"].max()]
hidro = ultimo_gen.loc[ultimo_gen["tipo"] == "HIDRAULICA", "participacion_pct"].sum()
exposicion_bolsa_pct = (
    100.0
    * ventas.loc[ventas["tipo_compra"] == "Bolsa", "energia_kwh"].sum()
    / ventas["energia_kwh"].sum()
)

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric(f"Embalses ({ultimo['mes']:%Y-%m})", f"{ultimo['embalses_pct']:.1f} %")
k2.metric(
    f"Precio bolsa ({ultimo_precio['mes']:%Y-%m})",
    f"{ultimo_precio['precio_bolsa_cop_kwh']:,.0f} COP/kWh",
)
k3.metric(
    f"Precio contrato ({ultimo_precio['mes']:%Y-%m})",
    f"{ultimo_precio['precio_contrato_cop_kwh']:,.0f} COP/kWh",
)
k4.metric(f"ONI ({ultimo_oni['mes']:%Y-%m})", f"{ultimo_oni['oni']:+.2f} °C", ultimo_oni["fase_enso"])
k5.metric("Generación hidráulica", f"{hidro:.1f} %")
k6.metric("Exposición Bolsa EnerAndes", f"{exposicion_bolsa_pct:.1f} %")

# --- Pestañas por pregunta de negocio + Reto Extra -------------------------
p1, p2, p3, p4, p5, p6, p7 = st.tabs(
    [
        "1 · Riesgo hídrico",
        "2 · Clima → precio",
        "3 · Generación",
        "4 · Demanda",
        "5 · Impacto en el negocio",
        "6 · Pregunta propia (Clima × Ventas)",
        "7 · Asistente IA (+0,3)",
    ]
)

with p1:
    st.subheader("1. ¿Cómo ha evolucionado el volumen útil de los embalses (2015–2026) frente a El Niño 2015–2016 y 2023–2024?")
    st.line_chart(filtro, x="mes", y="embalses_pct", x_label="Mes", y_label="Volumen útil de embalses (%)")
    tabla_episodios = comparar_episodios_nino(mensual)
    st.dataframe(tabla_episodios, hide_index=True)
    st.info(
        "Hallazgo P1: El Niño 2015–2016 redujo los embalses a un mínimo mensual de 40,1 % y El Niño 2023–2024 "
        "al crítico 30,7 % (abril de 2024). En 2026 los embalses iniciaron en mejor nivel (mínimo 62,8 % en abril y "
        "78,4 % en septiembre), pero la anomalía ONI de +2,16 °C anticipa fuerte desacumulación en la estación seca."
    )

with p2:
    st.subheader("2. ¿Qué relación hay entre el índice ONI, los aportes hídricos y el precio de bolsa? ¿Con cuántos meses de rezago?")
    con_precio = filtro.dropna(subset=["precio_bolsa_cop_kwh"])
    c1, c2 = st.columns(2)
    c1.line_chart(con_precio, x="mes", y="oni", height=250, x_label="Mes", y_label="Índice ONI (°C)")
    c2.line_chart(
        con_precio,
        x="mes",
        y=["precio_bolsa_cop_kwh", "precio_contrato_cop_kwh"],
        height=250,
        x_label="Mes",
        y_label="Precio (COP/kWh)",
    )
    st.line_chart(
        con_precio,
        x="mes",
        y="aportes_pct",
        height=210,
        x_label="Mes",
        y_label="Aportes hídricos (% de la media histórica)",
    )

    con_datos = mensual.dropna(subset=["precio_bolsa_cop_kwh", "aportes_pct"]).reset_index(drop=True)
    oni = correlacion_por_rezago(con_datos, "oni", "precio_bolsa_cop_kwh")
    aportes = correlacion_por_rezago(con_datos, "aportes_pct", "precio_bolsa_cop_kwh")
    rezagos = oni.rename(columns={"correlacion": "ONI"}).merge(
        aportes.rename(columns={"correlacion": "Aportes"}), on="rezago_meses"
    )
    st.bar_chart(
        rezagos,
        x="rezago_meses",
        y=["ONI", "Aportes"],
        stack=False,
        height=240,
        x_label="Meses de rezago (k)",
        y_label="Correlación de Pearson con el precio de bolsa",
    )
    mejor = oni.loc[oni["correlacion"].idxmax()]
    meses = int(mejor["rezago_meses"])
    st.info(
        f"Hallazgo P2: El ONI impacta el precio de bolsa con {meses} "
        f"{'mes' if meses == 1 else 'meses'} de rezago (correlación +{mejor['correlacion']:.2f}). "
        f"Los aportes hídricos actúan de inmediato en el mismo mes (rezago 0, correlación {aportes.loc[0, 'correlacion']:.2f}): "
        "cuando los aportes caen bajo la media histórica, el precio de bolsa se dispara."
    )

with p3:
    st.subheader("3. ¿Qué proporción de la energía viene de fuente hidráulica, térmica, solar y eólica, y cómo cambia en épocas secas?")
    gen_filtrada = gen[
        (gen["mes"].dt.year >= desde)
        & (gen["mes"].dt.year <= hasta)
        & (gen["fase_enso"].isin(fases))
    ]
    mezcla = (
        gen_filtrada.pivot_table(index="mes", columns="tipo", values="participacion_pct")
        .fillna(0.0)
        .reset_index()
    )
    mezcla["mes"] = mezcla["mes"].dt.strftime("%Y-%m")
    st.bar_chart(
        mezcla,
        x="mes",
        y=[c for c in mezcla.columns if c != "mes"],
        height=320,
        x_label="Mes",
        y_label="Participación en la matriz (%)",
    )
    resumen_fase = (
        gen_filtrada.groupby(["fase_enso", "tipo"], as_index=False)["energia_gwh"]
        .sum()
        .sort_values(["fase_enso", "energia_gwh"], ascending=[True, False])
    )
    resumen_fase["participacion_pct"] = (
        resumen_fase["energia_gwh"]
        / resumen_fase.groupby("fase_enso")["energia_gwh"].transform("sum")
        * 100.0
    ).round(1)
    st.dataframe(resumen_fase, hide_index=True)
    st.info(
        "Hallazgo P3: Durante El Niño, la generación térmica casi se triplica pasando del 11,4 % (en La Niña) "
        "al 30,1 % del despacho nacional (y alcanza 32,3 % en septiembre de 2026), mientras que la hidráulica cae "
        "del 81,6 % al 62,5 %, fijando el precio marginal de bolsa con plantas térmicas de alto costo."
    )

with p4:
    st.subheader("4. ¿Cuáles son los patrones de demanda por hora, día de la semana y mes? ¿Cuál es la hora pico?")
    horario = datos["horario"]
    horario_f = horario[(horario["fecha"].dt.year >= desde) & (horario["fecha"].dt.year <= hasta)]
    por_hora = demanda_por(horario_f, "hora")
    pico = por_hora.loc[por_hora["demanda_mwh"].idxmax()]
    st.metric(
        "Hora pico del Sistema Interconectado Nacional",
        f"Hora {int(pico['hora'])} (19:00 - 20:00)",
        f"{pico['demanda_mwh']:,.0f} MWh promedio",
    )
    c1, c2 = st.columns(2)
    c1.bar_chart(
        por_hora,
        x="hora",
        y="demanda_mwh",
        height=260,
        x_label="Hora operativa del día (1..24)",
        y_label="Demanda media (MWh)",
    )
    por_dia = demanda_por(horario_f, "dia_semana").merge(
        horario_f[["dia_semana", "dia_nombre"]].drop_duplicates(), on="dia_semana"
    ).sort_values("dia_semana")
    c2.bar_chart(
        por_dia,
        x="dia_nombre",
        y="demanda_mwh",
        height=260,
        sort=False,
        x_label="Día de la semana",
        y_label="Demanda media (MWh)",
    )
    st.info(
        "Hallazgo P4: La demanda alcanza su máximo entre las 18:00 y las 21:00 (pico en Hora 20: 10.909 MWh y "
        "658,9 COP/kWh en 2024–2026; 11.424 MWh en 2026), cuando se apaga la generación solar y entra el consumo "
        "residencial nocturno. Los domingos la demanda cae un 13 % frente a los días laborales."
    )

with p5:
    st.subheader("5. ¿Cuánto le habría costado a EnerAndes comprar en bolsa en lugar de por contrato? ¿Dónde se concentra el riesgo?")
    v = ventas[
        (ventas["fecha"].dt.year >= desde) & (ventas["fecha"].dt.year <= hasta)
    ].copy()
    if municipios:
        v = v[v["municipio"].isin(municipios)]
    if segmentos:
        v = v[v["segmento"].isin(segmentos)]
    if tipos_compra:
        v = v[v["tipo_compra"].isin(tipos_compra)]

    costos = costos_de_compra(v, mensual)
    contrato = costos[costos["tipo_compra"] == "Contrato"]
    por_mes = contrato.groupby("mes_id", as_index=False)[["costo_contrato", "costo_bolsa"]].sum()
    por_mes = por_mes.rename(columns={"costo_contrato": "Por contrato", "costo_bolsa": "En bolsa"})
    por_mes[["Por contrato", "En bolsa"]] = (por_mes[["Por contrato", "En bolsa"]] / 1e6).round(0)
    por_mes["mes"] = por_mes["mes_id"].astype(str)
    st.bar_chart(
        por_mes,
        x="mes",
        y=["Por contrato", "En bolsa"],
        stack=False,
        height=300,
        x_label="Mes (AAAAMM)",
        y_label="Costo de compra (Millones COP)",
    )
    total = (contrato["costo_bolsa"] - contrato["costo_contrato"]).sum() / 1e6
    st.info(
        f"Hallazgo P5: Comprar en bolsa la energía que EnerAndes aseguró por contrato (2023–2026) habría costado "
        f"{total:,.0f} millones de pesos {'más' if total > 0 else 'menos'} (158.333 millones COP solo en 2023)."
    )

    bolsa = costos[costos["tipo_compra"] == "Bolsa"]
    riesgo = (
        bolsa.groupby(["municipio", "segmento"], as_index=False)
        .agg(energia_bolsa_mwh=("energia_kwh", "sum"), sobrecosto=("sobrecosto", "sum"))
    )
    riesgo["Energía en bolsa (MWh)"] = (riesgo["energia_bolsa_mwh"] / 1000.0).round(0)
    riesgo["Sobrecosto (millones COP)"] = (riesgo["sobrecosto"] / 1e6).round(1)
    riesgo = riesgo.rename(columns={"municipio": "Municipio", "segmento": "Segmento"})
    st.write("Concentración del riesgo por Municipio y Segmento (compras expuestas en Bolsa):")
    st.dataframe(
        riesgo[["Municipio", "Segmento", "Energía en bolsa (MWh)", "Sobrecosto (millones COP)"]]
        .sort_values("Sobrecosto (millones COP)", ascending=False),
        hide_index=True,
    )

with p6:
    st.subheader(
        "6. Pregunta propia del equipo: ¿Cómo interactúan la lluvia y temperatura local en Antioquia (IDEAM + DIVIPOLA) "
        "con el consumo, la exposición en bolsa y el sobrecosto de EnerAndes en cada fase ENSO?"
    )
    st.caption(
        "Integra las 5 fuentes del proyecto: IDEAM (lluvia y temperatura), DANE DIVIPOLA (municipios), "
        "EnerAndes (ventas 2023–2026), XM (precios de bolsa y contrato) y NOAA (ONI / Fase ENSO)."
    )
    cv = datos["clima_ventas"].copy()
    cv = cv[(cv["mes"].dt.year >= desde) & (cv["mes"].dt.year <= hasta) & cv["fase_enso"].isin(fases)]
    if municipios:
        cv = cv[cv["municipio"].isin(municipios)]

    resumen_mpio = resumen_clima_y_exposicion_municipio(cv)
    c1, c2 = st.columns(2)
    c1.bar_chart(
        resumen_mpio.head(10),
        x="municipio",
        y=["energia_bolsa_gwh", "sobrecosto_bolsa_millones_cop"],
        stack=False,
        height=290,
        x_label="Municipio de Antioquia",
        y_label="Energía en Bolsa (GWh) / Sobrecosto (MM COP)",
    )
    por_fase = (
        filtro[filtro["fase_enso"] != "Sin dato"]
        .dropna(subset=["precio_bolsa_cop_kwh"])
        .groupby("fase_enso", as_index=False)[["precio_bolsa_cop_kwh", "precio_contrato_cop_kwh"]]
        .mean()
        .round(1)
    )
    c2.bar_chart(
        por_fase,
        x="fase_enso",
        y=["precio_bolsa_cop_kwh", "precio_contrato_cop_kwh"],
        stack=False,
        height=290,
        x_label="Fase ENSO",
        y_label="Precio promedio XM (COP/kWh)",
    )
    st.dataframe(resumen_mpio, hide_index=True)
    st.info(
        "Hallazgo P6: El Valle de Aburrá (Medellín 43,7 %, Bello 11,2 %, Itagüí 8,4 %, Envigado 7,5 %) y Rionegro (5,3 %) "
        "concentran el 76,1 % de la energía expuesta a bolsa de EnerAndes (~22,2 % de exposición uniforme por municipio). "
        "En municipios cálidos como Turbo (27,5 °C) y Santa Fe de Antioquia (26,2 °C), los meses secos de El Niño incrementan "
        "la demanda de climatización justo cuando el precio de bolsa sube a 672,7 COP/kWh (2,5x frente a La Niña)."
    )

with p7:
    st.subheader("7. Reto Extra (+0,3): Asistente de Datos con IA (Text-to-SQL sobre Capa Oro)")
    st.caption(
        "Escribe una pregunta en lenguaje natural. El asistente genera una consulta SQL segura (solo SELECT/WITH) "
        "contra las 15 tablas de la Capa Oro en DuckDB y devuelve el resultado."
    )
    pregunta_usuario = st.text_input(
        "Pregunta en lenguaje natural:",
        value="¿Cuál fue el precio de bolsa promedio en agosto de 2026?",
    )
    if pregunta_usuario:
        try:
            resp = responder_pregunta(pregunta_usuario)
            st.code(resp["sql"], language="sql")
            st.caption(f"Motor utilizado: {resp['motor']}")
            st.dataframe(resp["resultado"], hide_index=True)
        except Exception as err:
            st.error(f"Error o límite de seguridad del asistente: {err}")
