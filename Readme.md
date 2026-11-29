# Observatorio Energía y Clima Colombia – Entrega Final (EA1 + EA2 + EA3)
![pipeline](https://github.com/CesarPuentes/pi4-observatorio-energia-equipo-cesarPuentes/actions/workflows/pipeline.yml/badge.svg)

> **Proyecto Integrado IV – Integración de Información (ISD-44)** · IU Digital de Antioquia · 2026-2  
> **Repositorio completo:** [`observatorio-energia/`](observatorio-energia/) · **Informe Ejecutivo Final (PDF, 8 páginas):** [`observatorio-energia/docs/informe_final.pdf`](observatorio-energia/docs/informe_final.pdf) · **Dashboard Streamlit:** [`observatorio-energia/dashboard/app.py`](observatorio-energia/dashboard/app.py)

---

## 👥 Integrantes y Rotación de Roles

| Nombre | Usuario GitHub | Rol (S1–S4 · EA1–EA2) | Rol (S5–S7 · EA3) | Bitácora Individual |
|---|---|---|---|---|
| **César Puentes** | [`CesarPuentes`](https://github.com/CesarPuentes) | Data Engineer · Data Quality Analyst · Analytics Engineer | **BI Analyst / Storyteller** *(rol rotado en EA3)* · Data Engineer CI/CD | [`observatorio-energia/docs/bitacoras/puentes_cesar.md`](observatorio-energia/docs/bitacoras/puentes_cesar.md) |

---

## 🎯 Objetivo

Integrar automáticamente **5 fuentes reales heterogéneas** (XM Sinergox, IDEAM Socrata, NOAA ONI, Excel interno de ventas de EnerAndes 2023–2026 y DANE DIVIPOLA) en una arquitectura Medallion automatizada con **GitHub Actions**, para anticipar el riesgo hidroclimático de **El Niño 2026** (`ONI = +2,16 °C`), responder las **6 preguntas de negocio del reto** en un **dashboard interactivo** y entregar a la gerencia de **EnerAndes S.A.S. E.S.P.** un **informe ejecutivo con recomendaciones accionables**.

---

## 🏗️ Arquitectura Medallion y Automatización CI/CD

![Diagrama del proyecto](diagrama.svg)

```mermaid
flowchart LR
    subgraph Fuentes["🌐 5 Fuentes Reales"]
        A["API XM Sinergox<br/>(9 métricas: 2015–2026)"]
        B["IDEAM Socrata<br/>(Lluvia y Temp SoQL)"]
        C["NOAA CPC<br/>(Índice ONI TXT 1950–2026)"]
        D["EnerAndes<br/>(Excel 4 hojas 2023–2026)"]
        E["DANE DIVIPOLA<br/>(Fuente propia SoQL)"]
    end

    subgraph Bronce["🥉 Capa Bronce"]
        R[("17 Parquet crudos<br/>+ Linaje + data/sample/")]
    end

    subgraph Plata["🥈 Capa Plata"]
        S[("14 tablas limpias<br/>+ 2 Cuarentenas<br/>15 Contratos Pandera")]
    end

    subgraph Oro["🥇 Capa Oro (dbt + DuckDB)"]
        G[("data/observatorio.duckdb<br/>19 Staging · 7 Dim · 8 Hechos<br/>143 pruebas dbt PASS")]
        P[("data/gold/*.parquet<br/>15 tablas · Artefacto CI")]
    end

    A & B & C & D & E -->|"python -m src.pipeline"| R
    R -->|"python -m src.transformar --solo-plata"| S
    S -->|"dbt build"| G
    G -->|"python -m src.exportar_oro"| P
    P --> D1["📊 Dashboard Streamlit<br/>dashboard/app.py"]
    P --> I1["📄 Informe PDF (8 págs.)<br/>docs/informe_final.pdf"]
    P --> AI["🤖 Asistente IA (+0,3)<br/>src/asistente_ia.py"]

    GH[["⚙️ GitHub Actions<br/>cron 0 11 * * * (6:00 a. m. COT)<br/>workflow_dispatch · pull_request"]] -.-> R
```

---

## 📦 Fuentes de Datos

| # | Fuente | Tipo | Frecuencia / Cobertura | Registros |
|---|---|---|---|---:|
| 1 | **XM Sinergox** | API REST (`POST`, JSON) | Embalses diarios `2015–2026` (`4,291` días); precios/aportes diarios `2023–2026`; horarios `2024–2026`; catálogo plantas | `5,994,812` filas limpias (9 tablas) |
| 2 | **IDEAM – datos.gov.co** | API Socrata (`SoQL`) | Diaria por estación en Antioquia (`2025-01` a `2026-07`) | `47,146` válidas + `7` cuarentena |
| 3 | **NOAA CPC – ONI** | Archivo plano `TXT` | Mensual por trimestre móvil (`1950` a `2026`) | `920` meses |
| 4 | **EnerAndes S.A.S.** | Excel interno (4 hojas) | Mensual (`2023-01` a `2026-09`) | `4,007` válidas + `43` cuarentena |
| 5 | **DANE DIVIPOLA** *(propia)* | API Socrata (`SoQL`) | Catálogo oficial de municipios de Colombia | `1,122` municipios |

---

## ⚙️ Cómo Ejecutar desde Cero

```bash
cd observatorio-energia
python -m venv .venv
source .venv/bin/activate          # En Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1. Pipeline completo (Bronce -> Plata + Pandera -> Oro dbt -> Exportar 15 Parquet)
python -m src.pipeline
python -m src.transformar
python -m src.exportar_oro

# 2. Pruebas unitarias automáticas (34 passed) y resumen CI
python -m pytest -v
python -m src.resumen_actions

# 3. Dashboard interactivo en Streamlit (http://localhost:8501)
streamlit run dashboard/app.py

# 4. Reto Extra (+0,3): Asistente IA Text-to-SQL
python -m src.asistente_ia "¿Cuál fue el precio de bolsa promedio en agosto de 2026?"
```

---

## ✅ Calidad de Datos y Pruebas Automáticas

- **15 contratos `pandera`** (`observatorio-energia/src/quality/esquemas.py`) auditados automáticamente en [`observatorio-energia/docs/reporte_calidad.md`](observatorio-energia/docs/reporte_calidad.md).
- **Cuarentena transparente (cero borrado silencioso):** `43` filas de EnerAndes (energía vacía o negativa) en `enerandes_cuarentena.parquet`, `7` volcados extremos de lluvia del IDEAM (`> 500 mm/día`) en `ideam_cuarentena.parquet`, y filtrado en Pandera de `90` lecturas anómalas `< 50 COP/kWh` (`~0.04 COP/kWh`) en `PrecPromCont` de XM durante abril–junio de 2026.
- **Integración Continua en GitHub Actions ([`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml)):**
  - `143/143` pruebas `dbt build` en verde (`19` vistas staging, `15` tablas marts, `109` tests).
  - `34/34` pruebas unitarias `pytest` en verde (`8` EA1 + `17` EA2 + `9` EA3), también validadas en matriz Python `3.11 / 3.12 / 3.13` ([`.github/workflows/pruebas_versiones.yml`](.github/workflows/pruebas_versiones.yml)).
  - Artefactos publicados en cada ejecución: `capa-oro` (15 Parquet) y `documentacion-dbt` (`static_index.html`).

---

## 📊 Dashboard Interactivo (`observatorio-energia/dashboard/app.py`)

El dashboard incluye **5 filtros globales** (Años `2015–2026`, Fase ENSO, Municipio, Segmento y Tipo de compra), **6 KPIs ejecutivos** y **7 pestañas** (Preguntas 1 a 6 + Asistente IA Text-to-SQL):

| Pestaña 1 · Riesgo Hídrico (2015–2026) | Pestaña 2 · Clima → Precio y Rezagos |
|---|---|
| ![P1](observatorio-energia/docs/img/dashboard_p1.png) | ![P2](observatorio-energia/docs/img/dashboard_p2.png) |

| Pestaña 3 · Matriz de Generación | Pestaña 4 · Demanda y Hora Pico |
|---|---|
| ![P3](observatorio-energia/docs/img/dashboard_p3.png) | ![P4](observatorio-energia/docs/img/dashboard_p4.png) |

| Pestaña 5 · Impacto en el Negocio EnerAndes | Pestaña 6 · Pregunta Propia (5 Fuentes) |
|---|---|
| ![P5](observatorio-energia/docs/img/dashboard_p5.png) | ![P6](observatorio-energia/docs/img/dashboard_p6.png) |

### Reto Extra (+0,3) · Pestaña 7 · Asistente IA Text-to-SQL (`src/asistente_ia.py`)
![P7 Asistente IA](observatorio-energia/docs/img/dashboard_p7_ia.png)

---

## 💡 Hallazgos Principales y Recomendaciones (`docs/informe_final.pdf`)

1. **Riesgo hídrico (P1):** El Niño 2026 inició con embalses en mejor nivel (`62,8 %` mínimo en abril y `78,4 %` en septiembre) frente a los mínimos críticos de `2015–2016` (`40,1 %`) y `2023–2024` (`30,7 %`), brindando una ventana táctica de 2–3 meses para contratar antes de la temporada seca dic 2026–abr 2027.
2. **Clima → precio y rezagos (P2):** Los aportes hídricos mueven el precio de inmediato (`r = -0,68` en `k=0`), mientras el índice ONI actúa como alerta temprana con **1 a 2 meses de rezago** (`r = +0,42`). En El Niño el precio promedio de bolsa (`672,1 COP/kWh`) es **`2,54×`** el de La Niña (`264,7 COP/kWh`).
3. **Matriz de generación (P3):** En El Niño la generación térmica casi se triplica (`11,41 %` → `29,76 %`, llegando a `32,3 %` en sep-2026) mientras la hidráulica cae del `81,56 %` al `63,02 %` (`58,5 %` en sep-2026).
4. **Demanda y hora pico (P4):** La hora pico es la **Hora 20 (`19:00–20:00`)** con `10.909 MWh` y `658,9 COP/kWh` (en 2026, `11.424 MWh` y `692 COP/kWh`), frente a la Hora 4 (`8.082 MWh`, `392,4 COP/kWh`).
5. **Impacto en EnerAndes (P5):** Los contratos evitaron **`$391.813 millones COP`** en sobrecostos en los 43 meses válidos de 2023–2026 (`$158.333 MM` solo en 2023). El `22,2 %` expuesto en bolsa costó **`$111.974 millones COP`** extra, concentrado en **Medellín (`43,9 %`)**, **Bello (`11,7 %`)**, **Itagüí (`8,4 %`)**, **Envigado (`7,4 %`)** y **Rionegro (`5,3 %`)** (`76,7 %` en 5 municipios) y en los segmentos **Residencial (`43,1 %`)** e **Industrial (`32,2 %`)**.
6. **Pregunta propia — Clima local Antioquia × Ventas (P6):** La exposición uniforme (`~22,2 %`) ignora los pisos térmicos locales (`IDEAM + DIVIPOLA`): municipios cálidos como **Turbo (`27,50 °C`)** y **Santa Fe de Antioquia (`26,15 °C`)** combinan picos térmicos de refrigeración en meses secos con diferenciales Bolsa–Contrato superiores a `+377 COP/kWh`.
7. **Recomendación central a la gerencia:** Elevar la cobertura contractual del `77,8 %` al **`90 %–92 %`** cuando `ONI >= +0,5 °C` (dejando máximo `8 %–10 %` en bolsa), priorizando el Valle de Aburrá, municipios cálidos `> 25 °C` y los segmentos Residencial e Industrial, bajo un semáforo semanal automatizado (`ONI` + `Aportes < 85 %`).

---

## 🤖 Uso de IA

Se utilizaron asistentes de IA en el IDE (Antigravity / Gemini y Copilot) como apoyo para estructurar pruebas `pytest`, modelos `dbt-duckdb`, el workflow de GitHub Actions, gráficos vectoriales del informe ejecutivo y el módulo Text-to-SQL del Reto Extra (`src/asistente_ia.py`). Todas las reglas de limpieza, contratos Pandera, cálculos, pruebas y recomendaciones fueron auditados y verificados contra los datos reales del proyecto.

---

## ⚠️ Limitaciones y Trabajo Futuro

- Ventas internas de EnerAndes simuladas (43 filas inválidas en cuarentena y 28 sin `valor_cop`).
- Cobertura de sensores IDEAM en 7 de los 15 municipios atendidos (`ene 2025 – jul 2026`) y 90 lecturas anómalas en `PrecPromCont` de XM (`abr–jun 2026`) filtradas en Capa Plata.
- Las correlaciones de rezago no implican causalidad determinística ni modelan reglas CREG (precio de escasez / cargo por confiabilidad).
- **Trabajo futuro:** modelos de pronóstico a 90 días (Prophet/XGBoost), integración del Precio de Escasez CREG y alertas automáticas desde GitHub Actions.
