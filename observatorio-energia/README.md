# Observatorio Energía y Clima – Equipo César Puentes
![pipeline](https://github.com/CesarPuentes/pi4-observatorio-energia-equipo-cesarPuentes/actions/workflows/pipeline.yml/badge.svg)

> **Proyecto Integrado IV – Integración de Información (ISD-44)** · IU Digital de Antioquia · 2026-2  
> **Entrega Final (EA3):** Pipeline automatizado en GitHub Actions, Dashboard interactivo en Streamlit, Informe Ejecutivo de Hallazgos (`docs/informe_final.pdf`) y Reto Extra (Asistente IA Text-to-SQL).

---

## 👥 Integrantes y Rotación de Roles

| Nombre | Usuario GitHub | Rol (S1–S4 · EA1–EA2) | Rol (S5–S7 · EA3) | Bitácora | Video de Sustentación |
|---|---|---|---|---|---|
| **César Puentes** | [`CesarPuentes`](https://github.com/CesarPuentes) | Data Engineer · Data Quality Analyst · Analytics Engineer | **BI Analyst / Storyteller** *(rol rotado principal en EA3)* · Data Engineer CI/CD | [`docs/bitacoras/puentes_cesar.md`](docs/bitacoras/puentes_cesar.md) | *(Enlace en comentarios de entrega en Canvas)* |

---

## 🎯 Objetivo

Construir e implementar un **Observatorio de Energía y Clima** automatizado para la comercializadora antioqueña **EnerAndes S.A.S. E.S.P.** que integre de punta a punta **5 fuentes heterogéneas** (XM Sinergox, IDEAM Socrata, NOAA ONI, Excel interno de EnerAndes y catálogo oficial DANE DIVIPOLA) bajo arquitectura Medallion (Bronce → Plata → Oro), responda cuantitativamente las **6 preguntas estratégicas de negocio** (incluida la pregunta propia del equipo) mediante un dashboard interactivo y sustente recomendaciones accionables para mitigar el riesgo financiero ante el fenómeno de **El Niño 2026** (`ONI = +2,16 °C`).

---

## 🏗️ Arquitectura Medallion y Automatización CI/CD

```mermaid
flowchart LR
    subgraph Fuentes["🌐 5 Fuentes Reales"]
        A["API XM Sinergox<br/>(9 métricas: 2015–2026)"]
        B["IDEAM Socrata<br/>(Lluvia y Temp SoQL)"]
        C["NOAA CPC<br/>(Índice ONI TXT 1950–2026)"]
        D["EnerAndes<br/>(Excel 4 hojas 2023–2026)"]
        E["DANE DIVIPOLA<br/>(Fuente propia SoQL)"]
    end

    subgraph Bronce["🥉 Capa Bronce (data/bronze/)"]
        R[("17 archivos Parquet<br/>Crudos + Linaje")]
    end

    subgraph Plata["🥈 Capa Plata (data/silver/)"]
        S[("14 tablas limpias Parquet<br/>+ 2 tablas de Cuarentena<br/>15 Contratos Pandera")]
    end

    subgraph Oro["🥇 Capa Oro (dbt + DuckDB)"]
        G[("data/observatorio.duckdb<br/>19 Vistas Staging · 7 Dim · 8 Hechos<br/>143 pruebas dbt PASS")]
        P[("data/gold/*.parquet<br/>15 tablas exportadas<br/>Artefacto GitHub Actions")]
    end

    A & B & C & D & E -->|"python -m src.pipeline"| R
    R -->|"python -m src.transformar --solo-plata"| S
    S -->|"dbt build"| G
    G -->|"python -m src.exportar_oro"| P
    P --> D1["📊 Dashboard Streamlit<br/>(dashboard/app.py)"]
    P --> I1["📄 Informe Ejecutivo PDF<br/>(docs/informe_final.pdf)"]
    P --> AI["🤖 Asistente IA Text-to-SQL<br/>(src/asistente_ia.py)"]

    GH[["⚙️ GitHub Actions<br/>cron 0 11 * * * (6 a. m. COT)<br/>workflow_dispatch · PR"]] -.-> R
```

- **Workflow principal:** [`.github/workflows/pipeline.yml`](../.github/workflows/pipeline.yml) — se ejecuta automáticamente todos los días a las **6:00 a. m. hora Colombia** (`cron: "0 11 * * *"`), manualmente (`workflow_dispatch`) y en cada Pull Request hacia `main`, corriendo las capas Bronce, Plata (Pandera), Oro (`dbt build`), `pytest` (`34 passed`), exportación de los **15 Parquet de la capa oro** (`capa-oro`), documentación estática de `dbt` (`documentacion-dbt`) y resumen automático en `GITHUB_STEP_SUMMARY` (`src/resumen_actions.py`).
- **Workflow matriz de versiones:** [`.github/workflows/pruebas_versiones.yml`](../.github/workflows/pruebas_versiones.yml) — ejecuta las 34 pruebas unitarias en paralelo sobre Python `3.11`, `3.12` y `3.13`.

---

## 📦 Fuentes de Datos

| # | Fuente | Tipo / Protocolo | Frecuencia / Rango | Registros (Bronce) | Uso en el Observatorio |
|---|---|---|---|---:|---|
| 1 | **XM – Sinergox** | API REST (`POST`, JSON) | Horaria (`2024–2026`), Diaria (`2015–2026` embalses; `2023–2026` precios/aportes) y Lista | 9 archivos (`365,627` filas anchas → `5,994,812` filas limpias) | Embalses, aportes y media histórica, precio bolsa horario y diario, precio contratos, demanda, generación por planta y catálogo de recursos |
| 2 | **IDEAM – datos.gov.co** | API Socrata (`GET`, SoQL) | Diaria agregada en servidor (`2025-01` a `2026-07`, Antioquia) | `47,153` (`29,804` lluvia + `17,349` temperatura) | Precipitación diaria (mm) y temperatura media/mín/máx (°C) en 73 estaciones de Antioquia |
| 3 | **NOAA CPC – ONI** | Archivo plano ASCII (`TXT`) | Mensual por trimestre móvil (`1950` a `2026`) | `920` meses | Índice Oceánico El Niño (`ONI`) y clasificación oficial de fase ENSO (`El Niño`, `La Niña`, `Neutral`) |
| 4 | **EnerAndes S.A.S.** | Excel interno (`.xlsx`, 4 hojas) | Mensual (`2023-01` a `2026-09`) | `4,184` filas brutas → `4,007` limpias + `43` cuarentena | Ventas por municipio, segmento (`Residencial`, `Comercial`, `Industrial`) y modalidad (`Contrato`, `Bolsa`) |
| 5 | **DANE DIVIPOLA** *(propia)* | API Socrata (`GET`, SoQL) | Catálogo oficial | `1,122` municipios | Normalización territorial de códigos DANE de 5 dígitos (`05xxx`) y coordenadas geográficas |

---

## ⚙️ Cómo Ejecutar el Proyecto desde Cero

```bash
# 1. Clonar el repositorio y entrar a la carpeta del proyecto
git clone https://github.com/CesarPuentes/pi4-observatorio-energia-equipo-cesarPuentes.git
cd pi4-observatorio-energia-equipo-cesarPuentes/observatorio-energia

# 2. Crear entorno virtual (Python 3.11+) e instalar dependencias
python -m venv .venv
source .venv/bin/activate          # En Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. Ejecutar el pipeline completo (Bronce -> Plata + Pandera -> Oro dbt -> Exportar Parquet)
python -m src.pipeline
python -m src.transformar
python -m src.exportar_oro

# 4. Ejecutar las 34 pruebas unitarias automáticas (EA1 + EA2 + EA3)
python -m pytest -v

# 5. Ejecutar las consultas analíticas SQL sobre la Capa Oro
python -m src.consultar --solo-oro

# 6. Abrir el Dashboard interactivo en Streamlit (http://localhost:8501)
streamlit run dashboard/app.py

# 7. (Opcional - Reto Extra +0,3) Probar el Asistente IA Text-to-SQL en consola
python -m src.asistente_ia "¿Cuál fue el precio de bolsa promedio en agosto de 2026?"
```

> 🔐 **Seguridad de claves:** Ninguna API key está en el repositorio. Para usar Gemini u OpenAI con el Reto Extra (`src/asistente_ia.py`), copie `.env.example` a `.env` (ignorado en `.gitignore`) o configure `GEMINI_API_KEY` / `OPENAI_API_KEY` en **GitHub Secrets**. Sin clave, el asistente usa su motor semántico Text-to-SQL determinista local.

---

## ✅ Calidad de Datos (`docs/reporte_calidad.md`)

Todas las tablas de Capa Plata se validan automáticamente con **15 contratos `pa.DataFrameSchema` de Pandera** ([`src/quality/esquemas.py`](src/quality/esquemas.py)), generando [`docs/reporte_calidad.md`](docs/reporte_calidad.md) en cada ejecución y aplicando el **patrón de cuarentena** (cero pérdida silenciosa):

| Fuente | Problemas clave resueltos | Métrica Antes (Bronce) | Métrica Después (Plata) | Cuarentena / Filtrado |
|---|---|---|---|---:|
| **EnerAndes** (`4 hojas 2023–2026`) | Títulos arriba, 4 encabezados distintos, filas `TOTAL`, 120 duplicados, 4 formatos de fecha (`2024-03`, `mar-24`, `03/2024`, `01/03/2026`), 337 filas en `MWh`, 38 variantes de municipio, 28 segmentos vacíos y 43 filas con energía vacía o negativa | `4,184` filas brutas (`14` parásitas, `120` duplicadas, `337` en MWh, `43` inválidas) | **`4,007` ventas limpias** en `kWh`, `AAAA-MM`, código DIVIPOLA y `0` duplicados | **43** (`enerandes_cuarentena.parquet`) |
| **XM Mercado** (`9 tablas`) | 24 columnas `Hour01..Hour24` en texto, `2.47M` celdas horarias vacías, embalses en fracción `0..1`, `90` días anómalos `< 50 COP/kWh` (`~0.04`) en `PrecPromCont` (abr–jun 2026), `2` duplicados y `10` recursos históricos en catálogo | `365,627` filas anchas/texto + `90` anomalías de contrato + `10` huérfanos | **`5,994,812` filas tipadas** (`xm_embalses` desde 2015: `4,291` días; `2,501` plantas únicas) | **90** lecturas anómalas de contrato filtradas |
| **IDEAM** (`2 tablas`) | Fechas/valores en texto, estaciones sin DIVIPOLA y `7` volcados extremos de sensor (`> 500 mm/día`, hasta `3,081.8 mm`) | `47,153` filas texto + `7` outliers físicos | **`47,146` filas limpias** con `cod_mpio` DANE (`05xxx`) | **7** (`ideam_cuarentena.parquet`) |
| **NOAA ONI** | Trimestres móviles (`DJF..NDJ`) sin fecha mensual ni clasificación ENSO | `920` trimestres texto | **`920` meses** (`AAAA-MM-01`) + `fase_enso` | **0** |
| **DANE DIVIPOLA** | Coordenadas con coma decimal (`6,246631`) en texto | `1,122` filas con coma decimal | **`1,122` municipios** `float64` validados | **0** |

- **Pruebas automáticas en CI:** `143` ejecuciones `dbt build` (`PASS=143, ERROR=0`: 19 vistas staging, 15 tablas marts y 109 pruebas de unicidad, no-nulos, dominios e integridad referencial) + **`34` pruebas unitarias `pytest` (`34 passed`)** (`8` de extracción EA1, `17` de limpieza/Pandera EA2, `3` de exportación/CI EA3 y `6` de dashboard/IA EA3).

---

## 📊 Dashboard (`dashboard/app.py` y `dashboard/datos.py`)

El dashboard interactivo construido en **Streamlit** lee los 15 archivos Parquet de la Capa Oro (`data/gold/`), ofrece **5 filtros globales** (Rango de años `2015–2026`, Fase ENSO, Municipio, Segmento y Tipo de compra), **6 KPIs ejecutivos** y **7 pestañas** (las 6 preguntas de negocio del reto + el Asistente IA Text-to-SQL).

### Pestaña 1 · Riesgo hídrico (2015–2026)
![Pestaña 1 - Riesgo hídrico](docs/img/dashboard_p1.png)

### Pestaña 2 · Clima → precio y correlaciones por rezago
![Pestaña 2 - Clima a precio](docs/img/dashboard_p2.png)

### Pestaña 3 · Matriz de generación por tecnología
![Pestaña 3 - Matriz de generación](docs/img/dashboard_p3.png)

### Pestaña 4 · Patrones de demanda y hora pico
![Pestaña 4 - Demanda y hora pico](docs/img/dashboard_p4.png)

### Pestaña 5 · Impacto en el negocio de EnerAndes (Contrato vs. Bolsa)
![Pestaña 5 - Impacto en el negocio](docs/img/dashboard_p5.png)

### Pestaña 6 · Pregunta propia del equipo (Clima local IDEAM + DIVIPOLA + Ventas EnerAndes + XM + NOAA)
![Pestaña 6 - Pregunta propia del equipo](docs/img/dashboard_p6.png)

### Pestaña 7 · Reto Extra (+0,3): Asistente de Datos con IA (Text-to-SQL)
![Pestaña 7 - Asistente IA Text-to-SQL](docs/img/dashboard_p7_ia.png)

---

## 💡 Hallazgos Principales e Informe Ejecutivo (`docs/informe_final.pdf`)

El informe ejecutivo completo de **8 páginas** para la gerencia de EnerAndes está disponible en [`docs/informe_final.pdf`](docs/informe_final.pdf):

| Pregunta | Hallazgo Principal | Evidencia Numérica (Capa Oro) | Recomendación Accionable |
|---|---|---|---|
| **1. Riesgo hídrico** | 2026 arranca con mejor colchón hídrico que 2015–16 y 2023–24, pero el riesgo se traslada a la estación seca dic 2026–abr 2027. | Mínimo Niño 15–16: `40.1 %`; Niño 23–24: `30.7 %`; 2026 mín.: `62.8 %`, cierre sep-2026: `78.4 %` con `ONI = +2.16 °C`. | Aprovechar la ventana de 2–3 meses para cerrar contratos bilaterales antes de la temporada seca. |
| **2. Clima → precio** | Los aportes hídricos mueven el precio de inmediato; el ONI anticipa el choque con 1–2 meses de rezago. | Correlación Aportes–Precio: `r = -0.68` (`k=0`); ONI–Precio: `r = +0.42` (`k=1` y `k=2`). Bolsa Niño `672.1` vs. Niña `264.7 COP/kWh` (`2.54×`). | Implementar semáforo de alerta temprana: ONI `>= +0.5 °C` (preventiva) y aportes `< 85 %` (confirmación). |
| **3. Generación** | En El Niño la generación térmica casi se triplica para suplir la caída hidráulica, fijando precios marginales altos. | Hidráulica cae de `81.56 %` (La Niña) a `63.02 %` (El Niño) y `58.5 %` en sep-2026; Térmica salta de `11.41 %` a `29.76 %` (`32.3 %` en sep-2026). | Mantener cobertura contractual alta mientras el despacho térmico nacional supere el `25 %`. |
| **4. Demanda** | El pico nocturno (18:00–21:00) concentra la mayor demanda y el precio más caro tras la salida solar. | Hora pico (Hora 20, `19:00–20:00`): `10,909.2 MWh` y `658.9 COP/kWh` (2024–26; `11,424 MWh` en 2026) vs. Hora 4 (`8,082.4 MWh`, `392.4 COP/kWh`). | Cubrir bloques pico 18:00–21:00 con contratos y ofrecer incentivos industriales de traslado a horas valle. |
| **5. Negocio EnerAndes** | Los contratos ahorraron `$391,813 MM COP` (43 meses válidos), mientras el `22.2 %` en bolsa costó `$111,974 MM` extra. | Solo en 2023 los contratos evitaron `$158,333 MM`. Medellín (`43.9 %`), Bello (`11.7 %`), Itagüí (`8.4 %`), Envigado (`7.4 %`) y Rionegro (`5.3 %`) concentran el `76.7 %` del sobrecosto; Residencial (`43.1 %`) + Industrial (`32.2 %`) el `75.3 %`. | Elevar cobertura contractual de `77.8 %` a **`90 %–92 %`** en El Niño (máx. `8 %–10 %` en bolsa), priorizando el Valle de Aburrá y los segmentos Residencial e Industrial. |
| **6. Pregunta propia** | La exposición uniforme (`~22.2 %`) ignora los contrastes térmicos locales de Antioquia, amplificando el riesgo en municipios cálidos. | En `fact_clima_ventas_mensual` (5 fuentes), Turbo (`27.50 °C`) y Santa Fe de Antioquia (`26.15 °C`) enfrentan picos de refrigeración en meses secos de El Niño con diferencial Bolsa–Contrato de `+377 COP/kWh` (`+128 %`). | Adoptar contratación diferenciada: `>= 92 %` en el núcleo metropolitano y blindaje estacional `>= 90 %` en municipios `> 25 °C` durante alertas El Niño. |

---

## 🚀 Reto Extra (+0,3): Asistente de Datos con IA (`src/asistente_ia.py`)

Se implementó un asistente **Text-to-SQL** en [`src/asistente_ia.py`](src/asistente_ia.py) integrado en la Pestaña 7 del dashboard:
- **Funcionamiento:** recibe una pregunta en lenguaje natural, genera SQL DuckDB contra las 15 tablas de la capa oro usando **Gemini API** u **OpenAI API** (leyendo `GEMINI_API_KEY` / `OPENAI_API_KEY` desde `.env` o GitHub Secrets, jamás en el repositorio) o un motor semántico determinista de respaldo si no hay clave configurada, valida el SQL y devuelve el resultado en vivo.
- **Límites y errores documentados:**
  1. **Seguridad (Guardrails):** rechaza explícitamente cualquier consulta con sentencias DDL/DML (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `COPY`) o múltiples sentencias separadas por `;` (verificado por prueba unitaria `test_asistente_ia_genera_sql_seguro_y_bloquea_ddl`).
  2. **Alcance de datos:** solo consulta las tablas materializadas en `data/gold/` (`2015–2026` embalses, `2023–2026` precios y ventas, `2025–2026` clima IDEAM); no realiza pronósticos futuros ni accede a fuentes externas en tiempo real.
  3. **Ambigüedad semántica:** sin clave de API de un LLM, el motor determinista cubre los 6 dominios del reto (precios por mes/fase, embalses, generación, demanda horaria, clima municipal y sobrecostos), pero consultas abiertas con agregaciones complejas fuera de esos patrones requieren configurar `GEMINI_API_KEY` o `OPENAI_API_KEY`.

---

## 🤖 Uso de IA

En cumplimiento de las reglas del reto, se declara el uso de herramientas de IA generativa durante el proyecto:
- **Asistentes de programación en el IDE (Antigravity / Gemini y Copilot):** utilizados como apoyo para estructurar pruebas unitarias con `pytest`, depurar consultas SQL de `dbt-duckdb`, refinar el workflow de GitHub Actions, construir gráficos vectoriales del informe ejecutivo y diseñar el módulo Text-to-SQL del Reto Extra.
- **Verificación humana:** todas las métricas, reglas de limpieza (incluido el hallazgo real de 90 lecturas anómalas en `PrecPromCont` de XM), modelos dimensionales, pruebas `dbt`/`pytest` y recomendaciones a la gerencia fueron ejecutados, auditados y verificados directamente contra los datos reales descargados del proyecto.

---

## ⚠️ Limitaciones y Trabajo Futuro

- **Datos simulados de EnerAndes:** `ventas_enerandes_2023_2026.xlsx` es un insumo académico simulado; 43 filas inválidas se aislaron en cuarentena y 28 carecían de `valor_cop`.
- **Cobertura temporal y anomalías en origen:** las estaciones del IDEAM cubren enero 2025 – julio 2026 en 7 de los 15 municipios atendidos por EnerAndes, y la serie `PrecPromCont` de XM presentó 90 días anómalos `< 50 COP/kWh` en abril–junio de 2026 que fueron filtrados por Pandera.
- **Correlación vs. causalidad y marco CREG:** las correlaciones de rezago miden asociación lineal histórica y no incorporan reglas regulatorias CREG (precio de escasez, cargo por confiabilidad o restricciones de transmisión).
- **Trabajo futuro:** integrar modelos de pronóstico a 90 días (Prophet/XGBoost), incluir el Precio de Escasez de Activación (CREG) y enviar alertas automáticas de semáforo por correo/Slack desde GitHub Actions.

---

## 📚 Índice de Documentación del Proyecto

- **Informe Ejecutivo Final (PDF, 8 páginas):** [`docs/informe_final.pdf`](docs/informe_final.pdf)
- **Perfilamiento Capa Bronce (EA1):** [`docs/perfilamiento.md`](docs/perfilamiento.md)
- **Reporte de Calidad Capa Plata (EA2–EA3):** [`docs/reporte_calidad.md`](docs/reporte_calidad.md)
- **Modelo Dimensional Estrella (EA2–EA3):** [`docs/modelo_dimensional.md`](docs/modelo_dimensional.md)
- **Diccionario de Datos Capa Oro (EA2–EA3):** [`docs/diccionario_datos.md`](docs/diccionario_datos.md)
- **Bitácora Individual (EA1–EA3):** [`docs/bitacoras/puentes_cesar.md`](docs/bitacoras/puentes_cesar.md)
