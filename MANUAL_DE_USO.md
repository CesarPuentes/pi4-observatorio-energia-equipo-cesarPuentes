# Manual de Uso — Observatorio Energía y Clima Colombia

> **Proyecto Integrado IV – Integración de Información (ISD-44)** · IU Digital de Antioquia · 2026-2  
> **Organización objetivo:** EnerAndes S.A.S. E.S.P.  
> **Versión del proyecto:** `1.0.0` (Entrega Final: EA1 + EA2 + EA3)

---

## Tabla de Contenido

1. [Introducción y Alcance](#1-introducción-y-alcance)
2. [Requisitos Previos e Instalación](#2-requisitos-previos-e-instalación)
3. [Ejecución del Pipeline de Datos (Bronce → Plata → Oro)](#3-ejecución-del-pipeline-de-datos-bronce--plata--oro)
4. [Uso del Dashboard Interactivo (Streamlit)](#4-uso-del-dashboard-interactivo-streamlit)
5. [Uso del Asistente IA Text-to-SQL (Reto Extra)](#5-uso-del-asistente-ia-text-to-sql-reto-extra)
6. [Pruebas Automáticas y Automatización con GitHub Actions](#6-pruebas-automáticas-y-automatización-con-github-actions)
7. [Referencia Rápida de Comandos y Entregables](#7-referencia-rápida-de-comandos-y-entregables)
8. [Solución de Problemas Frecuentes](#8-solución-de-problemas-frecuentes)

---

## 1. Introducción y Alcance

El **Observatorio Energía y Clima Colombia** es una plataforma analítica reproducible que integra **5 fuentes de datos heterogéneas** (XM Sinergox, IDEAM Socrata, NOAA CPC ONI, ventas internas de EnerAndes y DANE DIVIPOLA) bajo una **arquitectura Medallion** (Bronce, Plata y Oro), automatizada mediante **GitHub Actions**.

Este manual está diseñado para dos perfiles de usuario:

- **Perfil Técnico (Data Engineer / Analytics Engineer / QA):** instalación del entorno, ejecución paso a paso del pipeline, validación de calidad con Pandera y dbt, pruebas con `pytest` y gestión de workflows CI/CD.
- **Perfil de Negocio (BI Analyst / Gerencia de EnerAndes):** navegación del dashboard interactivo en Streamlit, interpretación de los filtros, KPIs y visualizaciones de las 6 preguntas de negocio, y consulta en lenguaje natural mediante el Asistente IA Text-to-SQL.

### Flujo general de operación

```text
[5 Fuentes Reales]
   │  python -m src.pipeline
   ▼
[Capa Bronce]  data/bronze/*.parquet  (+ muestras data/sample/*.csv)
   │  python -m src.transformar --solo-plata
   ▼
[Capa Plata]   data/silver/*.parquet  (+ cuarentenas + docs/reporte_calidad.md)
   │  dbt build --project-dir dbt --profiles-dir dbt
   ▼
[Capa Oro DB]  data/observatorio.duckdb (19 vistas staging + 15 tablas esquema estrella)
   │  python -m src.exportar_oro
   ▼
[Capa Oro PQ]  data/gold/*.parquet (15 archivos Parquet)
   ├──▶ Dashboard Interactivo: streamlit run dashboard/app.py
   ├──▶ Asistente IA Text-to-SQL: python -m src.asistente_ia "<pregunta>"
   └──▶ Consultas SQL / Informe Ejecutivo: python -m src.consultar | docs/informe_final.pdf
```

---

## 2. Requisitos Previos e Instalación

### 2.1 Requisitos del sistema

| Componente | Requisito mínimo |
|---|---|
| **Sistema operativo** | Linux, macOS o Windows 10/11 |
| **Python** | `3.11` o superior (probado en `3.11`, `3.12` y `3.13`) |
| **Herramientas** | `git` y `pip` (o `uv` opcionalmente) |
| **Conexión a Internet** | Requerida únicamente para descargar datos desde las APIs de XM, IDEAM, NOAA y DANE, o usar el Asistente IA en modo LLM |
| **Navegador web** | Chrome, Firefox, Edge o Safari actualizado (para el dashboard Streamlit) |

### 2.2 Verificación del archivo de insumo local

Antes de ejecutar el pipeline desde cero, asegúrese de que el archivo interno de ventas de EnerAndes exista en la ruta:

```text
observatorio-energia/data/insumos/ventas_enerandes_2023_2026.xlsx
```

*(Este archivo contiene las 4 hojas de ventas mensuales de 2023 a 2026 y ya se encuentra incluido en el repositorio.)*

### 2.3 Instalación paso a paso

1. **Abra una terminal** y ubíquese en la carpeta del proyecto `observatorio-energia/`:

   ```bash
   cd observatorio-energia
   ```

2. **Cree y active el entorno virtual de Python:**

   - **En Linux / macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   - **En Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```

3. **Instale las dependencias del proyecto:**

   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

   Las librerías principales que se instalan son: `requests`, `pandas`, `pyarrow`, `openpyxl`, `duckdb`, `pandera`, `dbt-core`, `dbt-duckdb`, `pytest`, `streamlit` y `python-dotenv`.

### 2.4 Configuración opcional de variables de entorno (`.env`)

El pipeline principal **no requiere claves de API** (las fuentes XM, IDEAM, NOAA y DANE son abiertas). Únicamente si desea conectar el **Asistente IA Text-to-SQL** a un modelo LLM externo (Google Gemini u OpenAI), realice lo siguiente:

1. Copie la plantilla `.env.example` a `.env` dentro de `observatorio-energia/`:
   ```bash
   cp .env.example .env
   ```
2. Edite `.env` y agregue **una** de las siguientes claves:
   ```env
   GEMINI_API_KEY=tu_clave_de_gemini_aqui
   # o alternativamente:
   OPENAI_API_KEY=tu_clave_de_openai_aqui
   ```

> **Seguridad:** El archivo `.env` está incluido en `.gitignore`. **Nunca** suba claves ni credenciales reales al repositorio Git. Si no configura ninguna clave, el Asistente IA funcionará automáticamente en modo local determinista sin conexión a APIs externas.

---

## 3. Ejecución del Pipeline de Datos (Bronce → Plata → Oro)

Todos los comandos de esta sección deben ejecutarse desde la carpeta `observatorio-energia/` con el entorno virtual `.venv` activado.

### Paso 1 — Extracción de datos crudos (Capa Bronce)

```bash
python -m src.pipeline
```

**¿Qué hace este comando?**
- Descarga las **5 fuentes reales** en orden:
  1. **XM Sinergox:** 9 métricas (horarias `2024-01` a `2026-09`, diarias de precios/aportes `2023-01` a `2026-09`, embalses `2015-01` a `2026-09` y catálogo de recursos).
  2. **IDEAM (datos.gov.co):** precipitación y temperatura diaria en Antioquia (`2025-01` a `2026-09`, en ventanas semanales de 7 días).
  3. **NOAA CPC:** serie histórica mensual del índice ONI (`1950` a `2026`).
  4. **EnerAndes:** extracción sin modificar (`header=None`) de las 4 hojas del Excel `ventas_enerandes_2023_2026.xlsx`.
  5. **DANE DIVIPOLA:** catálogo oficial de municipios de Colombia.
- Agrega metadatos de linaje (`_fuente`, `_origen`, `_fecha_extraccion`) a cada archivo.
- Guarda **17 archivos Parquet** en `data/bronze/` y genera muestras CSV (máx. 200 filas c/u) en `data/sample/`.
- **Idempotencia:** por defecto omite archivos que ya existen en `data/bronze/`. Para forzar una descarga completa desde cero, ejecute:
  ```bash
  python -m src.pipeline --forzar
  ```

### Paso 2 — Perfilamiento automático de la Capa Bronce *(opcional)*

```bash
python -m src.perfilar
```

Analiza los 17 archivos crudos de `data/bronze/` y regenera el documento `docs/perfilamiento.md` con conteo de filas, porcentajes de nulos, duplicados, rangos temporales y evidencia numérica de los 8 hallazgos de calidad detectados.

### Paso 3 — Limpieza, Validación Pandera y Construcción del Esquema Estrella (Plata + Oro)

Para ejecutar **Capa Plata y Capa Oro en un solo paso**:

```bash
python -m src.transformar
```

Si desea ejecutar **cada etapa por separado** (como ocurre en GitHub Actions):

```bash
# 3a. Solo Capa Plata (limpieza, cuarentenas, 15 contratos Pandera y reporte de calidad)
python -m src.transformar --solo-plata

# 3b. Solo Capa Oro (esquema estrella en DuckDB + pruebas dbt)
dbt build --project-dir dbt --profiles-dir dbt
```

**Salidas generadas:**
- **Capa Plata (`data/silver/`):** 14 tablas limpias + 2 archivos de cuarentena transparentes (`enerandes_cuarentena.parquet` con registros de energía nula/negativa e `ideam_cuarentena.parquet` con lluvias extremas `> 500 mm/día`).
- **Reporte de calidad:** `docs/reporte_calidad.md` actualizado automáticamente tras validar los 15 contratos `pandera`.
- **Capa Oro (`data/observatorio.duckdb`):** 19 vistas `staging` + 15 tablas `marts` (7 dimensiones y 8 tablas de hechos) con **143 pruebas dbt** ejecutadas y verificadas.

### Paso 4 — Exportación de la Capa Oro a Parquet

```bash
python -m src.exportar_oro
```

Lee `data/observatorio.duckdb` y exporta las **15 tablas del esquema estrella** a `data/gold/*.parquet`. Este paso es **obligatorio** antes de abrir el dashboard de Streamlit o consultar el Asistente IA.

### Paso 5 — Consultas SQL analíticas desde consola *(opcional)*

```bash
# Ejecutar las 5 consultas analíticas de negocio sobre la Capa Oro (consultas/oro/*.sql)
python -m src.consultar

# Ejecutar las consultas exploratorias iniciales sobre la Capa Bronce (consultas/*.sql)
python -m src.consultar --bronce
```

### Paso 6 — Resumen de conteos y documentación estática de dbt *(opcional)*

```bash
# Imprimir en consola la tabla Markdown de filas por tabla en data/gold/
python -m src.resumen_actions

# Generar la documentación estática de dbt con grafo de linaje en dbt/target/static_index.html
dbt docs generate --static --project-dir dbt --profiles-dir dbt
```

### Personalización de parámetros

Todos los parámetros globales del pipeline se encuentran centralizados en `observatorio-energia/src/config.py`. Si requiere actualizar el rango de fechas (`FECHA_INICIO`, `FECHA_FIN`, `FECHA_HISTORIA`, `FECHA_PRECIO`, `IDEAM_FECHA_INICIO`), el departamento objetivo (`IDEAM_DEPARTAMENTO`) o los tiempos de espera HTTP (`HTTP_TIMEOUT`, `HTTP_REINTENTOS`), edite únicamente ese archivo y ejecute nuevamente el pipeline con `--forzar`.

---

## 4. Uso del Dashboard Interactivo (Streamlit)

### 4.1 Inicio y detención del dashboard

Asegúrese de haber generado los archivos de `data/gold/*.parquet` (ver Paso 4) y ejecute desde `observatorio-energia/`:

```bash
streamlit run dashboard/app.py
```

- La aplicación se abrirá automáticamente en su navegador en: **`http://localhost:8501`**
- Si necesita usar otro puerto (por ejemplo, si el `8501` está ocupado):
  ```bash
  streamlit run dashboard/app.py --server.port 8502
  ```
- Para **detener** el servidor, presione `Ctrl + C` en la terminal.

### 4.2 Panel lateral de Filtros Globales

En la barra izquierda (**Filtros Globales**) dispone de 5 controles interactivos que actualizan dinámicamente los gráficos y tablas:

| Filtro | Tipo | Valores / Comportamiento |
|---|---|---|
| **Rango de años** | Deslizador (`slider`) | Permite acotar el periodo de análisis entre `2015` y `2026`. |
| **Fase ENSO** | Selección múltiple | `El Niño`, `Neutral`, `La Niña`, `Sin dato` (por defecto todas activas). |
| **Municipio (Antioquia)** | Selección múltiple | Filtra las ventas y el cruce climático por los 15 municipios atendidos por EnerAndes (vacío = todos). |
| **Segmento de cliente** | Selección múltiple | Filtra por segmento comercial (`Residencial`, `Comercial`, `Industrial`, `Oficial`, etc.; vacío = todos). |
| **Tipo de compra** | Selección múltiple | Filtra por modalidad de abastecimiento (`Contrato`, `Bolsa`; vacío = ambos). |

### 4.3 Tarjetas de KPIs Ejecutivos

En la parte superior de la pantalla se muestran **6 indicadores clave** del último corte disponible:

1. **Embalses (%):** porcentaje de volumen útil del Sistema Interconectado Nacional (SIN) en el último mes reportado.
2. **Precio bolsa (COP/kWh):** precio promedio mensual de la energía en bolsa XM.
3. **Precio contrato (COP/kWh):** precio promedio mensual de contratos bilaterales XM.
4. **ONI (°C) y Fase ENSO:** valor más reciente del Oceanic Niño Index (NOAA) con su etiqueta de fase (`El Niño`, `Neutral` o `La Niña`).
5. **Generación hidráulica (%):** participación de la fuente hidráulica en el despacho del último mes disponible.
6. **Exposición Bolsa EnerAndes (%):** proporción histórica de la energía vendida por EnerAndes adquirida en bolsa.

### 4.4 Navegación por las 7 Pestañas

| Pestaña | Pregunta de negocio que responde | Visualizaciones y controles incluidos |
|---|---|---|
| **1 · Riesgo hídrico** | Evolución del volumen útil de embalses (2015–2026) frente a El Niño 2015–2016 y 2023–2024 | Gráfico de línea de embalses (%) + tabla comparativa de promedio, mínimo y ONI máximo por episodio El Niño. |
| **2 · Clima → precio** | Relación y rezago temporal entre ONI, aportes hídricos y precio de bolsa | Series temporales de ONI, precios Bolsa vs. Contrato y aportes hídricos (% media histórica) + gráfico de barras de correlación de Pearson por rezago (`k = 0` a `6` meses). |
| **3 · Generación** | Proporción de la matriz energética (hidráulica, térmica, solar, eólica) por época climática | Gráfico de barras apiladas de participación mensual (%) + tabla resumen de GWh y participación por fase ENSO y tecnología. |
| **4 · Demanda** | Patrones de demanda por hora, día de la semana y hora pico del SIN | Tarjeta de Hora Pico + gráfico de demanda media (MWh) por hora operativa (`1..24`) + gráfico por día de la semana (`Lunes..Domingo`). |
| **5 · Impacto en el negocio** | Sobrecosto evitado por contratos y concentración del riesgo en bolsa de EnerAndes | Comparativo mensual de costos de compra (`Por contrato` vs. `En bolsa` en millones COP) + tabla priorizada de energía en bolsa (MWh) y sobrecosto por municipio y segmento. |
| **6 · Pregunta propia (Clima × Ventas)** | Interacción de lluvia y temperatura local en Antioquia (IDEAM + DIVIPOLA) con ventas y exposición en bolsa | Top 10 municipios por energía en bolsa (GWh) y sobrecosto (MM COP) + precio promedio XM por fase ENSO + tabla detallada con lluvia media (mm) y temperatura media (°C). |
| **7 · Asistente IA (+0,3)** | Consultas abiertas en lenguaje natural sobre la Capa Oro | Campo de texto para escribir preguntas, visualización del SQL generado, motor utilizado y tabla interactiva con los resultados. |

> **Consejo de interacción:** En cualquier tabla del dashboard puede hacer clic en los encabezados para ordenar columnas, usar el buscador interno (ícono de lupa) o descargar los datos en CSV desde el menú superior derecho de la tabla.

---

## 5. Uso del Asistente IA Text-to-SQL (Reto Extra)

El módulo `src/asistente_ia.py` traduce preguntas en español a consultas **DuckDB SQL** de solo lectura sobre los 15 archivos Parquet de la Capa Oro (`data/gold/`).

### 5.1 Formas de uso

1. **Desde el Dashboard Web (recomendado para usuarios de negocio):**
   - Abra el dashboard (`streamlit run dashboard/app.py`), ingrese a la pestaña **`7 · Asistente IA (+0,3)`**, escriba su pregunta en la caja de texto y presione `Enter`.
   - Verá la consulta SQL generada, el motor empleado y la tabla de resultados.

2. **Desde la Terminal (CLI):**
   ```bash
   python -m src.asistente_ia "¿Cuál fue el precio de bolsa promedio en agosto de 2026?"
   ```
   Si lo ejecuta sin argumentos (`python -m src.asistente_ia`), ejecutará esa pregunta de ejemplo por defecto.

### 5.2 Motores de traducción disponibles

El asistente selecciona el motor automáticamente en el siguiente orden de prioridad:

1. **Gemini API (`gemini-2.5-flash`):** si la variable `GEMINI_API_KEY` está configurada en `.env` o en el entorno.
2. **OpenAI API (`gpt-4o-mini`):** si `OPENAI_API_KEY` está configurada (y no hay clave de Gemini).
3. **Motor semántico determinista local (Fallback automático):** si no se configuró ninguna clave API o ocurre un error de red, el asistente traduce automáticamente la consulta usando patrones semánticos locales sobre la Capa Oro, sin necesidad de conexión externa.

### 5.3 Ejemplos de preguntas sugeridas

- *"¿Cuál fue el precio de bolsa promedio en agosto de 2026?"* (soporta formatos como `agosto de 2026` o `2026-08`)
- *"Compara el precio de bolsa y de contrato por fase ENSO"*
- *"¿Cómo han estado los embalses por fase ENSO?"*
- *"Muéstrame la matriz de generación térmica e hidráulica por fase ENSO"*
- *"¿Cuál es la hora pico de demanda y su precio promedio?"*
- *"¿Cómo se relacionan lluvia, temperatura y exposición en bolsa por municipio?"*
- *"¿Qué municipios concentran mayor sobrecosto en bolsa para EnerAndes?"*

### 5.4 Reglas de seguridad y límites conocidos

- **Solo lectura estricta (Guardrails):** el validador `validar_sql_seguro()` permite únicamente una sola sentencia que inicie con `SELECT` o `WITH`. Bloquea automáticamente múltiples sentencias (`;`) y cualquier comando destructivo o administrativo (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `CREATE`, `COPY`, `ATTACH`, `PRAGMA`, etc.).
- **Cobertura temporal de los datos:**
  - Embalses (`fact_mercado_mensual` / `fact_hidrologia_diaria`): `2015-01` a `2026-09`.
  - Precios diarios y ventas EnerAndes (`fact_ventas_mensual` / `fact_mercado_mensual`): `2023-01` a `2026-09`.
  - Demanda horaria, precio horario y generación por recurso (`fact_mercado_horario` / `fact_generacion_mensual`): `2024-01` a `2026-09`.
  - Clima local IDEAM (`fact_clima_diario` / `fact_clima_ventas_mensual`): `2025-01` a `2026-07` (en 7 de los 15 municipios atendidos con estaciones activas).

---

## 6. Pruebas Automáticas y Automatización con GitHub Actions

### 6.1 Ejecución local de pruebas

- **Pruebas unitarias con `pytest` (34 pruebas en 4 módulos):**
  ```bash
  python -m pytest -v
  ```
  Valida extracción e idempotencia (`test_pipeline.py`), limpieza y contratos Pandera (`test_limpieza.py`), exportación de Capa Oro y resumen CI (`test_exportar_oro.py`), y cálculos del dashboard + seguridad del Asistente IA (`test_dashboard.py`). Todas usan datos en memoria y tardan pocos segundos.

- **Pruebas de integridad del modelo dimensional con `dbt` (143 checks):**
  ```bash
  dbt test --project-dir dbt --profiles-dir dbt
  ```

### 6.2 Operación de Workflows en GitHub Actions

El repositorio incluye dos workflows en `.github/workflows/`:

1. **`pipeline-observatorio` (`.github/workflows/pipeline.yml`):**
   - **Ejecución automática diaria:** todos los días a las **11:00 UTC (6:00 a. m. hora Colombia)** mediante `cron: "0 11 * * *"`.
   - **Ejecución en Pull Requests:** se dispara automáticamente al abrir o actualizar un PR hacia `main`.
   - **Ejecución manual (`workflow_dispatch`):**
     1. Ingrese al repositorio en GitHub y abra la pestaña **Actions**.
     2. En el menú izquierdo seleccione **`pipeline-observatorio`**.
     3. Haga clic en el botón **`Run workflow`** → seleccione la rama (`main`) → confirme con **`Run workflow`**.
   - **Qué ejecuta:** caché de Capa Bronce → `src.pipeline` → `src.transformar --solo-plata` → `dbt build` → `pytest -v` → `src.exportar_oro` → generación de docs dbt → tabla resumen en `GITHUB_STEP_SUMMARY`.
   - **Cómo descargar los artefactos generados (retención: 7 días):**
     1. Abra cualquier ejecución exitosa (en verde ✅) de `pipeline-observatorio`.
     2. En la sección inferior **Artifacts** podrá descargar:
        - `capa-oro`: los 15 archivos Parquet listos para abrir en el dashboard o en Power BI.
        - `documentacion-dbt`: el archivo `static_index.html` con el catálogo y grafo de linaje de dbt (ábralo en cualquier navegador).

2. **`pruebas-versiones` (`.github/workflows/pruebas_versiones.yml`):**
   - Ejecuta la batería `pytest` en paralelo sobre una matriz de **Python `3.11`, `3.12` y `3.13`** ante cada Pull Request o disparo manual.

---

## 7. Referencia Rápida de Comandos y Entregables

### 7.1 Comandos principales (desde `observatorio-energia/`)

| Tarea | Comando | Salida principal |
|---|---|---|
| Extraer Capa Bronce (idempotente) | `python -m src.pipeline` | `data/bronze/*.parquet` + `data/sample/*.csv` |
| Re-extraer todo desde cero | `python -m src.pipeline --forzar` | Sobrescribe `data/bronze/*.parquet` |
| Perfilar Capa Bronce | `python -m src.perfilar` | `docs/perfilamiento.md` |
| Transformar solo Capa Plata | `python -m src.transformar --solo-plata` | `data/silver/*.parquet` + `docs/reporte_calidad.md` |
| Transformar Plata + Oro completo | `python -m src.transformar` | `data/silver/*` + `data/observatorio.duckdb` |
| Construir y probar solo dbt (Oro) | `dbt build --project-dir dbt --profiles-dir dbt` | `data/observatorio.duckdb` (143 checks) |
| Exportar Capa Oro a Parquet | `python -m src.exportar_oro` | 15 archivos en `data/gold/*.parquet` |
| Ejecutar pruebas unitarias | `python -m pytest -v` | Reporte de 34 pruebas en consola |
| Ejecutar consultas SQL de negocio | `python -m src.consultar` | Resultados de `consultas/oro/*.sql` en consola |
| Ver tabla resumen de Capa Oro | `python -m src.resumen_actions` | Tabla Markdown de filas por tabla oro |
| Generar docs estáticas de dbt | `dbt docs generate --static --project-dir dbt --profiles-dir dbt` | `dbt/target/static_index.html` |
| Abrir Dashboard Interactivo | `streamlit run dashboard/app.py` | Interfaz web en `http://localhost:8501` |
| Consultar Asistente IA (CLI) | `python -m src.asistente_ia "<pregunta>"` | SQL generado + tabla de respuesta |

### 7.2 Tablas de la Capa Oro (`data/gold/*.parquet`)

- **7 Dimensiones:** `dim_mes`, `dim_fecha`, `dim_hora`, `dim_municipio`, `dim_segmento`, `dim_recurso`, `dim_estacion`.
- **8 Tablas de Hechos:** `fact_ventas_mensual`, `fact_mercado_mensual`, `fact_mercado_horario`, `fact_generacion_mensual`, `fact_generacion_recurso`, `fact_hidrologia_diaria`, `fact_clima_diario`, `fact_clima_ventas_mensual`.

### 7.3 Documentación adicional del proyecto

| Documento | Ubicación | Contenido |
|---|---|---|
| **Informe Ejecutivo Final (PDF, 8 págs.)** | `observatorio-energia/docs/informe_final.pdf` | Hallazgos de las 6 preguntas de negocio y recomendaciones a la gerencia de EnerAndes. |
| **Reporte de Calidad de Datos** | `observatorio-energia/docs/reporte_calidad.md` | Auditoría de los 15 contratos Pandera y registros en cuarentena. |
| **Perfilamiento de Datos** | `observatorio-energia/docs/perfilamiento.md` | Diagnóstico estadístico de los 17 archivos de la Capa Bronce. |
| **Modelo Dimensional** | `observatorio-energia/docs/modelo_dimensional.md` | Diseño del esquema estrella (dimensiones, hechos y granularidad). |
| **Diccionario de Datos** | `observatorio-energia/docs/diccionario_datos.md` | Definición de tablas, columnas, tipos y reglas de negocio. |

---

## 8. Solución de Problemas Frecuentes

| Síntoma / Error | Causa probable | Solución |
|---|---|---|
| `FileNotFoundError` al abrir el dashboard o ejecutar `src.asistente_ia` | No existen los archivos Parquet en `data/gold/`. | Ejecute `python -m src.transformar` seguido de `python -m src.exportar_oro` (o descargue el artefacto `capa-oro` de GitHub Actions y extráigalo en `observatorio-energia/data/gold/`). |
| `FileNotFoundError: ... observatorio.duckdb` al ejecutar `src.consultar` | Aún no se ha construido la base DuckDB con dbt. | Ejecute `python -m src.transformar` o `dbt build --project-dir dbt --profiles-dir dbt`. |
| Error al extraer EnerAndes (`ventas_enerandes_2023_2026.xlsx` no encontrado) | El archivo Excel de insumos fue movido o no está en `data/insumos/`. | Verifique que exista `observatorio-energia/data/insumos/ventas_enerandes_2023_2026.xlsx`. |
| Timeouts o errores HTTP `5xx` descargando XM o IDEAM | Saturación momentánea de las APIs externas (`servapibi.xm.com.co` o `datos.gov.co`). | El extractor reintenta automáticamente hasta 4 veces (`HTTP_REINTENTOS = 4`). Si persiste, vuelva a ejecutar `python -m src.pipeline`: gracias a la idempotencia solo descargará los archivos faltantes. |
| `dbt: command not found` | El entorno virtual `.venv` no está activado. | Active el entorno (`source .venv/bin/activate` en Linux/macOS o `.\.venv\Scripts\Activate.ps1` en Windows) y verifique que `dbt-duckdb` esté instalado (`pip install -r requirements.txt`). |
| `Address already in use` al iniciar Streamlit | Otro proceso está usando el puerto `8501`. | Inicie en otro puerto: `streamlit run dashboard/app.py --server.port 8502`. |
| El Asistente IA indica *"Motor semántico Text-to-SQL local (sin clave API en .env)"* | No es un error: no se definió `GEMINI_API_KEY` ni `OPENAI_API_KEY`. | Puede seguir usándolo en modo local determinista, o configurar su clave en `observatorio-energia/.env` siguiendo la [sección 2.4](#24-configuración-opcional-de-variables-de-entorno-env). |
| El Asistente IA muestra *"Consulta bloqueada por seguridad"* | La pregunta o el SQL incluyó palabras reservadas DDL/DML (`DROP`, `DELETE`, `UPDATE`, etc.) o múltiples sentencias. | Reformule la consulta únicamente como una pregunta de lectura/análisis sobre los datos del observatorio. |
| No aparecen datos del IDEAM para agosto/septiembre de 2026 | Comportamiento esperado por el rezago de publicación de ~2,5 meses en los datasets abiertos del IDEAM en `datos.gov.co`. | No requiere acción correctiva; el modelo contempla valores nulos controlados para los meses sin reporte IDEAM. |
