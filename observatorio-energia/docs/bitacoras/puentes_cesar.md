# Bitácora Individual – César Puentes

> **Curso:** Proyecto Integrado IV – Integración de Información (ISD-44) · IU Digital de Antioquia · 2026-2
> **Proyecto:** Observatorio Energía y Clima Colombia (`pi4-observatorio-energia`)

---

## Semana 1 y 2 (12 – 25 de octubre de 2026) — Evidencia de Aprendizaje 1 (EA1)

- **Rol esta semana:** Líder técnico / Data Engineer
- **Qué hice:**
  1. **Ampliación del extractor de XM (`src/extract/xm.py` y `src/config.py`):**
     - Amplié el rango de extracción a más de 2 años (`2024-01-01` a `2026-09-30`, 1,004 días en ventanas de 30 días).
     - Agregué las métricas `Gene` (entidad `Recurso`, horaria), `AporEner` (entidad `Sistema`, diaria) y `ListadoRecursos` (entidad `Sistema`, endpoint `lists`).
     - Extendí `aplanar()` y `extraer_metrica()` para soportar el endpoint `lists` de XM, el cual no recibe fechas (`StartDate`/`EndDate`) y devuelve la estructura anidada `ListEntities`.
  2. **Ampliación del extractor del IDEAM (`src/extract/ideam.py`):**
     - Amplié el rango de precipitación (`s54a-sgyg`) desde el `2025-01-01` hasta el `2026-09-30`.
     - Integré el dataset de temperatura del aire (`sbwg-7ju4`) calculando temperatura media (`avg`), mínima (`min`) y máxima (`max`) diaria por estación directamente en el servidor mediante consultas SoQL (`$select`, `$where`, `$group`, `$limit`, `$offset`).
  3. **Integración de fuente propia (`src/extract/divipola.py`):**
     - Implementé la extracción paginada del catálogo oficial DIVIPOLA del DANE (`gdxc-w37w`) a `data/bronze/dane_divipola.parquet` e integré el módulo en `src/pipeline.py`, junto con la exportación automática de muestras de 200 filas en `data/sample/*.csv`.
  4. **Perfilamiento y pruebas automáticas (`src/perfilar.py`, `docs/perfilamiento.md`, `tests/test_pipeline.py`):**
     - Desarrollé el perfilamiento completo de los 14 archivos Parquet de la capa bronce, documentando 8 hallazgos de calidad con evidencia numérica.
     - Implementé 8 pruebas unitarias con `pytest` para validar `ventanas()`, `aplanar()` (`hourly`, `daily`, `lists`), `consulta_soql()`, `ya_existe()` y `guardar_bronce()`.
- **Qué aprendí:**
  - Cómo consumir APIs REST heterogéneas (POST con ventanas de fechas en Sinergox XM vs. GET con agregación en el servidor mediante SoQL en Socrata/datos.gov.co).
  - La importancia de las 4 reglas de la capa bronce en la arquitectura Medallion: conservar el dato crudo sin modificarlo, registrar el linaje (`_fuente`, `_origen`, `_extraido_en`), garantizar idempotencia y asegurar reproducibilidad.
- **Bloqueos y cómo los resolví:**
  - *Catálogo de XM (`ListadoRecursos`):* En el catálogo de métricas de XM la URL aparece como `/list` (que devuelve HTTP 404) y la estructura JSON usa `ListEntities` en lugar de `DailyEntities` o `HourlyEntities`. Lo resolví apuntando al endpoint `/lists`, omitiendo los campos de fecha en el cuerpo POST y desempacando `entidad["Values"]` dentro de `ListEntities`.
  - *Tiempos de respuesta en Socrata (IDEAM):* Las consultas de rangos largos pueden generar timeout porque el servidor agrupa millones de mediciones subhorarias. Se mantuvo la consulta por ventanas semanales con reintentos exponenciales (`_con_reintentos`) y paginación `$limit`/`$offset`.
- **Horas dedicadas:** 16 horas

---

## Semana 3 y 4 (26 de octubre – 8 de noviembre de 2026) — Evidencia de Aprendizaje 2 (EA2)

- **Rol esta semana:** Data Quality Analyst & Analytics Engineer
- **Qué hice:**
  1. **Ampliación de la Capa Plata desde el código base de la clase (`src/silver/`):**
     - **`src/silver/enerandes.py`:** Partiendo del código de la clase (`04_Clase_26_oct_4_nov_Calidad_Modelo`, hoja `2023`), amplié `limpiar()` para procesar las **4 hojas del Excel (`2023`, `2024`, `2025`, `2026`)** y unirlas en `data/silver/enerandes_ventas.parquet` (**4,007 filas limpias**). Resolví los títulos y notas en las primeras filas de `2025` y `2026` (`6` filas), los encabezados distintos por hoja (`4` filas), las filas `TOTAL` (`4` filas), las **120 filas duplicadas**, los **4 formatos de fecha** (`2024-03`, `mar-24`/`apr-24`, `03/2024` y `01/03/2026` como `DD/MM/AAAA`: marzo de 2026 y no 3 de enero) llevados al estándar `AAAA-MM`, las **337 filas en `MWh`** de la hoja `2024` convertidas a `kWh` (`× 1,000`), la homologación de municipios con el código DIVIPOLA (`38` variantes → `15` municipios), el segmento vacío marcado como `'No informado'` (`28` filas), el valor facturado vacío dejado en `NaN` (`28` filas, `nullable=True`) y las **43 filas con energía vacía (`25`) o negativa (`18`)** apartadas en `data/silver/enerandes_cuarentena.parquet`.
     - **`src/silver/xm.py`:** Despivoté (`melt`) `xm_precio_bolsa`, `xm_demanda` y `xm_generacion_recurso` de 24 columnas (`Hour01`..`Hour24`) a formato largo por `fecha` y `hora` (`1..24`), filtrando las **2,472,831** celdas horarias vacías de plantas sin generación, escalé `xm_embalses` a porcentaje (`0..100 %`), limpié `xm_aportes` y eliminé los duplicados (`5J8H`, `5PUN`) e inconsistencias de mayúsculas en `xm_listado_recursos`, incorporando los **10 códigos históricos** de generación para garantizar integridad referencial (`2,501` recursos únicos).
     - **`src/silver/ideam.py`, `src/silver/noaa.py` y `src/silver/divipola.py`:** Tipé fechas y variables climáticas del IDEAM vinculando cada estación con su `cod_mpio` DIVIPOLA y aislando en `ideam_cuarentena.parquet` **7 lecturas extremas (`> 500 mm/día`)** por volcado acumulado del sensor; convertí los trimestres móviles de NOAA (`DJF` → `1`, …, `NDJ` → `12`) a mes central y calculé `fase_enso` (`El Niño` si `>= 0.5`, `La Niña` si `<= -0.5`, `Neutral`); y reemplacé la coma decimal por punto en las coordenadas de `dane_divipola`.
  2. **Validación con Pandera, Pruebas con `pytest` y Reporte de Calidad (`src/quality/esquemas.py`, `tests/test_limpieza.py`, `docs/reporte_calidad.md`):**
     - Amplié `src/quality/esquemas.py` conservando intacto `ESQUEMA_VENTAS` de la clase y agregando los esquemas de Pandera para cada tabla de la capa plata (`ESQUEMA_XM_*`, `ESQUEMA_IDEAM_*`, `ESQUEMA_NOAA_ONI`, `ESQUEMA_DANE_DIVIPOLA`).
     - Conservé las **7 pruebas de la clase** en `tests/test_limpieza.py` y escribí **10 pruebas unitarias nuevas** sobre las reglas del equipo (25 pruebas en total junto con `tests/test_pipeline.py`, pasando en `1.5 s`).
     - Automatizé en `src/quality/reporte.py` la generación de `docs/reporte_calidad.md` con **23 reglas medidas antes y después** y el análisis de cuarentena.
  3. **Esquema Estrella en `dbt` + DuckDB y Documentación (`dbt/`, `docs/`, `consultas/oro/`, `src/transformar.py`):**
     - Amplié el proyecto `dbt/` de la clase (`dbt/models/staging/` con 11 vistas y `dbt/models/marts/` con **7 dimensiones** y **5 tablas de hechos** materializadas en `data/observatorio.duckdb`), escribiendo el grano de cada modelo y **82 pruebas de datos** (`unique`, `not_null`, `relationships`, `accepted_values`) en `dbt/models/marts/schema.yml` (`PASS=105 WARN=0 ERROR=0` en `dbt build`).
     - Documenté el diagrama y grano de cada hecho en `docs/modelo_dimensional.md`, el diccionario completo en `docs/diccionario_datos.md`, 5 consultas analíticas en `consultas/oro/` y el orquestador reproducible `python -m src.transformar`.
- **Qué aprendí:**
  - Cómo combinar contratos de datos en Python (`pandera`) en la capa plata con vistas `staging` y tablas `marts` probadas declarativamente (`unique`, `not_null`, `relationships` en `dbt`) en la capa oro para garantizar cero errores de integridad referencial.
  - La importancia de definir explícitamente el grano de cada tabla de hechos (mensual por municipio/segmento, horario del sistema, horario por planta, diario hidrológico y diario por estación) antes de cruzarlos mediante dimensiones conformadas (`dim_fecha`, `dim_mes`, `dim_hora`, `dim_municipio`).
- **Bloqueos y cómo los resolví:**
  - *Recursos históricos en generación vs. catálogo actual (`ListadoRecursos`):* Al ejecutar la prueba `relationships` de `dbt` entre `fact_generacion_recurso` (2024–2026) y `dim_recurso` (corte octubre de 2026), aparecieron 10 códigos de plantas que generaron en 2024–2025 pero ya no figuraban en el corte actual de `ListadoRecursos`. Lo resolví en `src/silver/xm.py` incorporando esos 10 códigos como miembros históricos (`estado = 'HISTORICO'`) en `xm_listado_recursos.parquet`, preservando el 100 % de la generación histórica y cumpliendo la integridad referencial en `dbt build`.
- **Horas dedicadas:** 18 horas

---

## Semana 5, 6 y 7 (9 – 29 de noviembre de 2026) — Evidencia de Aprendizaje 3 (EA3 · Entrega Final)

- **Rol esta semana (rotación de roles):** **BI Analyst / Storyteller** (rol rotado frente a Data Engineer / Data Quality & Analytics Engineer en S1–S4), con apoyo transversal en CI/CD y pruebas.
- **Qué hice:**
  1. **Automatización del pipeline de punta a punta con GitHub Actions (`.github/workflows/pipeline.yml`, `.github/workflows/pruebas_versiones.yml`, `src/exportar_oro.py`, `src/resumen_actions.py`):**
     - Configuré el workflow `.github/workflows/pipeline.yml` con disparadores `schedule` (`cron: "0 11 * * *"` = 6:00 a. m. hora Colombia), `workflow_dispatch` (ejecución manual) y `pull_request` hacia `main`, además de `concurrency` para cancelar ejecuciones obsoletas.
     - Conecté todas las capas del proyecto en el runner de GitHub: extracción de las 5 fuentes (`python -m src.pipeline`), limpieza y validación Pandera de 15 esquemas (`python -m src.transformar --solo-plata`), construcción y pruebas del esquema estrella (`dbt build`, `PASS=143`), pruebas unitarias (`python -m pytest -v`, `34 passed`), exportación de las 15 tablas de la capa oro a `data/gold/*.parquet` (`python -m src.exportar_oro`), publicación de artefactos `capa-oro` y `documentacion-dbt` (`dbt docs generate --static`), y resumen automático en `GITHUB_STEP_SUMMARY` (`python -m src.resumen_actions`).
     - Agregué el workflow matriz `.github/workflows/pruebas_versiones.yml` para validar compatibilidad en Python 3.11, 3.12 y 3.13 y publiqué la insignia (*badge*) del pipeline en `README.md`.
  2. **Ampliación de la Capa Oro y Pruebas Automáticas (`src/config.py`, `src/extract/xm.py`, `src/silver/xm.py`, `dbt/models/`, `tests/`):**
     - Amplié la extracción diaria de XM con historia de embalses desde `2015-01-01` (`4,291` días para comparar El Niño 2015–2016, 2023–2024 y 2026) y las series diarias desde `2023-01-01` de `PPPrecBolsNaci` (`xm_precio_bolsa_diario`), `PrecPromCont` (`xm_precio_contrato`) y `AporEnerMediHist` (`xm_aportes_media`).
     - Detecté y filtré en `src/silver/xm.py` y `ESQUEMA_XM_PRECIO_CONTRATO` 90 lecturas anómalas `< 50 COP/kWh` (`~0.04 COP/kWh`) devueltas por XM en `PrecPromCont` durante abril–junio de 2026.
     - Construí los 3 nuevos modelos de hechos en `dbt/models/marts/`: `fact_mercado_mensual` (141 meses, 2015–2026), `fact_generacion_mensual` (165 filas por tecnología y mes) y `fact_clima_ventas_mensual` (675 filas mes × municipio integrando las 5 fuentes para la Pregunta 6 propia).
     - Agregué **9 pruebas nuevas** en `tests/test_exportar_oro.py` (3 pruebas) y `tests/test_dashboard.py` (6 pruebas), alcanzando **34 pruebas unitarias aprobadas (`34 passed`)** en cada ejecución de CI.
  3. **Dashboard Interactivo en Streamlit (`dashboard/datos.py`, `dashboard/app.py`) y Reto Extra IA (`src/asistente_ia.py`):**
     - Separé la lógica de cálculos (`dashboard/datos.py`, 100 % probada con `pytest`) de la interfaz (`dashboard/app.py`), con **5 filtros globales** (rango de años, fase ENSO, municipio, segmento y tipo de compra), **6 KPIs ejecutivos** y **6 pestañas** que responden las 6 preguntas de negocio del reto (incluida la Pregunta 6 propia que cruza clima local IDEAM + DANE DIVIPOLA + ventas EnerAndes + precios XM + NOAA ONI).
     - Desarrollé el **Reto Extra (+0,3)** en `src/asistente_ia.py` y la Pestaña 7 del dashboard: asistente Text-to-SQL que traduce preguntas en lenguaje natural a DuckDB SQL contra la capa oro usando claves de entorno (`.env` / GitHub Secrets, nunca subidas al repo) con motor semántico local de respaldo y guardrails estrictos de solo lectura (`SELECT`/`WITH`).
  4. **Informe Ejecutivo de Hallazgos y Documentación Final (`docs/informe_final.pdf`, `README.md`):**
     - Redacté el informe ejecutivo `docs/informe_final.pdf` de **8 páginas** dirigido a la gerencia de EnerAndes (contexto, arquitectura Medallion y CI/CD, gobierno y calidad de datos, 6 secciones de hallazgos con gráficos y evidencia numérica, 5 recomendaciones accionables con metas cuantitativas y limitaciones).
     - Actualicé `README.md` con todas las secciones del Anexo A (incluida rotación de roles, capturas del dashboard, hallazgos principales, declaración de uso de IA y limitaciones) y preparé la entrega con la etiqueta `final`.
- **Qué aprendí:**
  - Cómo orquestar un pipeline analítico completo (extracción, Pandera, dbt, pytest, exportación de artefactos Parquet y documentación estática) en un runner limpio de GitHub Actions y publicar resúmenes legibles en `GITHUB_STEP_SUMMARY`.
  - Cómo separar la lógica analítica del dashboard (`dashboard/datos.py`) de la capa de presentación (`dashboard/app.py`) para poder probar KPIs y rezagos estadísticos con `pytest` en integración continua.
  - Cómo estructurar recomendaciones gerenciales accionables bajo el marco *Hallazgo → Evidencia → Implicación* (*data storytelling*).
- **Bloqueos y cómo los resolví:**
  - *Lecturas anómalas en `PrecPromCont` de XM (abril–junio de 2026):* Al graficar el precio promedio de contrato frente al precio de bolsa, apareció una caída abrupta a `0.04 COP/kWh` durante 90 días (del 2 de abril al 30 de junio de 2026). Lo resolví agregando una regla de validez en `src/silver/xm.py` (`min_valor=50.0`) y endureciendo `ESQUEMA_XM_PRECIO_CONTRATO` en Pandera (`Check.between(50.0, 20000.0)`), evitando sesgos en los promedios mensuales y en el cálculo de sobrecostos de 2026.
  - *Estructura de subcarpeta en GitHub Actions:* Al vivir el código Python dentro de `observatorio-energia/` en la raíz del repositorio Git, configuré `defaults.run.working-directory: observatorio-energia` y `cache-dependency-path` en `.github/workflows/pipeline.yml` para que todos los comandos (`src.pipeline`, `src.transformar`, `dbt build`, `pytest`, `src.exportar_oro`) corran exactamente igual que en local.
- **Horas dedicadas:** 20 horas
