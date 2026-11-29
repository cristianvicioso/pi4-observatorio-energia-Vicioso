# Observatorio de Energía y Clima - EnerAndes

[![pipeline-observatorio](https://github.com/cristianvicioso/pi4-observatorio-energia-Vicioso/actions/workflows/pipeline.yml/badge.svg)](https://github.com/cristianvicioso/pi4-observatorio-energia-Vicioso/actions/workflows/pipeline.yml)

Pipeline de datos en Python, pandera y dbt que integra las ventas de EnerAndes con el mercado
eléctrico (XM), el clima (IDEAM), el fenómeno de El Niño/La Niña (NOAA) y la TRM. Corre solo
todos los días en GitHub Actions y alimenta un dashboard en Streamlit.

**Entregables de la Evidencia 3:** [informe final (PDF)](docs/informe_final.pdf) ·
[dashboard publicado](https://observatorio-enerandes-cv.streamlit.app) ([código](dashboard/app.py)) · [workflow](.github/workflows/pipeline.yml) ·
[bitácora](docs/bitacoras/vicioso_cristian.md)

## Objetivo

Responder a la gerencia de EnerAndes la pregunta **"¿nos vamos a apagar?"** con datos: medir el
riesgo hídrico del país con El Niño de 2026, entender cómo el clima mueve el precio de bolsa y
calcular cuánto le cuesta a EnerAndes su forma de comprar energía, para recomendar qué parte
comprar por contrato y qué parte dejar en bolsa.

El pipeline está organizado en tres capas:

| Capa | Dónde | Qué tiene |
|---|---|---|
| **Bronce** | `data/bronze/` | Los datos tal cual llegan de cada fuente (Parquet) |
| **Plata** | `data/silver/` | Datos limpios y validados con pandera, más archivos de cuarentena |
| **Oro** | `data/observatorio.duckdb` → `data/gold/*.parquet` | Esquema estrella construido con dbt: 7 hechos y 6 dimensiones |

`data/bronze/`, `data/silver/`, `data/gold/` y el archivo `.duckdb` **no se suben a GitHub**: se
reconstruyen con los comandos de abajo o se descargan como artefacto del workflow.

### Arquitectura

```mermaid
flowchart LR
    subgraph F["Fuentes"]
        F1[Excel EnerAndes<br/>4 hojas 2023-2026]
        F2[API XM]
        F3[IDEAM<br/>datos.gov.co]
        F4[NOAA ONI]
        F5[TRM + DIVIPOLA<br/>datos.gov.co]
    end
    subgraph B["Bronce · data/bronze"]
        B1[Parquet tal cual<br/>+ linaje]
    end
    subgraph P["Plata · data/silver"]
        P1[13 tablas limpias<br/>validadas con pandera]
        P2[Cuarentena<br/>con motivo]
    end
    subgraph O["Oro · observatorio.duckdb"]
        O1[5 hechos + 6 dimensiones<br/>dbt build + pruebas]
    end
    F1 & F2 & F3 & F4 & F5 -->|python -m src.pipeline| B1
    B1 -->|python -m src.transformar<br/>src/silver/*.py| P1
    B1 -.-> P2
    P1 -->|dbt build| O1
    O1 -->|consultas/oro/*.sql| R[Respuestas de negocio]
    O1 -->|python -m src.exportar_oro| G[data/gold/*.parquet<br/>artefacto de GitHub Actions]
    G --> D[Dashboard Streamlit<br/>dashboard/app.py]
```

---

## Integrantes y roles

**Estudiante:** Cristian Vicioso. **Modalidad:** trabajo individual.

El reto pide rotar los roles al empezar la Evidencia 3. Como el proyecto es individual, el mismo
estudiante asume los cuatro roles en las dos etapas; la tabla muestra qué construyó en cada rol.

| Integrante | Rol | Semanas 1 a 4 (Evidencias 1 y 2) | Semanas 5 a 7 (Evidencia 3) |
|---|---|---|---|
| Cristian Vicioso | **Data Engineer** | Extractores de bronce (`src/extract/`) y orquestación (`src/pipeline.py`, `src/transformar.py`) | Workflow de GitHub Actions (`.github/workflows/pipeline.yml`), exportación de la capa oro (`src/exportar_oro.py`) y corrección de las descargas de XM |
| Cristian Vicioso | **Data Quality Analyst** | Reglas de limpieza (`src/silver/`), esquemas de pandera y reporte de calidad | Pruebas que corren en cada ejecución del workflow y 6 pruebas nuevas (`tests/test_exportar_oro.py`, `tests/test_dashboard.py`) |
| Cristian Vicioso | **Analytics Engineer** | Modelo dimensional en dbt (5 hechos y 6 dimensiones) y pruebas de dbt | Hechos mensuales para el dashboard (`fact_mercado_mensual`, `fact_generacion_mensual`) |
| Cristian Vicioso | **BI Analyst** | Consultas de negocio sobre la capa oro (`consultas/oro/`) | Dashboard en Streamlit (`dashboard/`) e informe final para la gerencia (`docs/informe_final.pdf`) |

Bitácora: [`docs/bitacoras/vicioso_cristian.md`](docs/bitacoras/vicioso_cristian.md).

---

## Fuentes

| Fuente | Cómo se obtiene | Datos |
|---|---|---|
| **EnerAndes** | Excel interno `data/ventas_enerandes_2023_2026.xlsx` (4 hojas) | Ventas mensuales por municipio, segmento y tipo de compra |
| **XM** | API `servapibi.xm.com.co` | Precio de bolsa, demanda y generación por planta (horarios); embalses y aportes (diarios); catálogo de plantas |
| **IDEAM** | datos.gov.co (Socrata/SoQL) | Precipitación y temperatura diarias por estación en Antioquia |
| **NOAA** | `oni.ascii.txt` del CPC | Índice ONI por trimestre móvil |
| **Fuente propia: TRM** | datos.gov.co `mcec-87by` | Tasa de cambio COP/USD |
| Referencia: DIVIPOLA | datos.gov.co `gdxc-w37w` | Códigos DANE de los municipios de Antioquia |

Periodo del observatorio: **2023-01-01 a 2026-09-30**.

---

## Cómo ejecutarlo

```bash
git clone https://github.com/cristianvicioso/pi4-observatorio-energia-Vicioso.git
cd pi4-observatorio-energia-Vicioso
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt

python -m src.pipeline          # 1. capa bronce: descarga las fuentes (unos 40 min, sobre todo por el IDEAM)
python -m src.transformar       # 2. capas plata y oro: limpia todo, valida con pandera y ejecuta dbt build
python -m pytest                # 3. las 28 pruebas de pytest
python -m src.exportar_oro      # 4. exporta la capa oro a data/gold/*.parquet
streamlit run dashboard/app.py  # 5. prende el dashboard: se abre solo en http://localhost:8501
python -m src.consultar         # (opcional) ejecuta las consultas de consultas/oro/
```

Para no esperar la descarga, se puede bajar la capa oro ya construida: en la pestaña **Actions**
del repositorio se abre la última ejecución en verde, se descarga el artefacto `capa-oro` y se
descomprime en `data/gold/`. Con eso basta para ejecutar el dashboard (paso 5).

El dashboard usa el puerto por defecto de Streamlit (8501), que es el que necesita Streamlit
Community Cloud. Si el 8501 está ocupado (en el equipo del autor lo usa un contenedor de Docker),
se cambia solo para ese usuario en `%USERPROFILE%\.streamlit\config.toml` con `[server] port = 8502`,
o al ejecutar: `streamlit run dashboard/app.py --server.port 8502`.

`python -m src.transformar` hace, en orden:

1. Ejecuta la limpieza de cada fuente (`src/silver/*.py`). Cada programa valida su tabla con
   pandera **antes** de guardarla en `data/silver/`; si una regla falla, no guarda nada.
2. Escribe `docs/reporte_calidad.md` con la métrica antes → después de cada regla.
3. Ejecuta `dbt build` (modelos y pruebas de dbt) y deja la capa oro en `data/observatorio.duckdb`.

---

## Estructura

```
src/
  extract/            capa bronce: un extractor por fuente
  silver/             capa plata: enerandes, xm, ideam, noaa, trm, divipola (+ comun.py)
  quality/            esquemas.py (pandera, uno por tabla) y reporte.py (reporte de calidad)
  pipeline.py         python -m src.pipeline     -> bronce
  transformar.py      python -m src.transformar  -> plata + oro
  exportar_oro.py     python -m src.exportar_oro -> data/gold/*.parquet
  consultar.py        python -m src.consultar    -> resultados de consultas/oro/
dbt/models/
  staging/            vistas sobre las tablas de plata y de bronce (sources.yml)
  marts/              dimensiones y hechos + schema.yml (grano y pruebas)
dbt/tests/generic/    prueba grano_unico
consultas/oro/        consultas SQL de negocio
dashboard/            app.py (Streamlit) y datos.py (cálculos, probados con pytest)
docs/                 perfilamiento, reporte de calidad, modelo dimensional, diccionario, bitácora
docs/informe/         informe final (HTML), gráficos y generar_graficos.py
docs/capturas/        capturas del dashboard
tests/                pruebas de pytest
.github/workflows/    pipeline.yml (GitHub Actions)
```

---

## Capa plata: calidad

- **13 tablas**, cada una con su esquema de pandera (tipos, rangos, valores aceptados y llave única).
- **Cuarentena**: las filas que no se pueden corregir quedan en `data/silver/*_cuarentena.parquet`
  con el motivo. No se borran.
- **Reporte**: [`docs/reporte_calidad.md`](docs/reporte_calidad.md). Tiene una tabla por fuente con
  el problema, la regla aplicada y la métrica antes → después.

### Resumen del reporte de calidad

| Fuente | Filas bronce | Filas plata | Filas en cuarentena | Reglas |
|---|---:|---:|---:|---:|
| EnerAndes (Excel, 4 hojas) | 4.184 | 4.007 | 43 | 21 |
| XM (precio, demanda, generación, embalses, aportes, plantas) | 526.085 | 7.748.691 | 0 | 36 |
| IDEAM (precipitación y temperatura de Antioquia) | 59.854 | 59.812 | 42 | 14 |
| NOAA (ONI) | 921 | 921 | 0 | 6 |
| Fuente propia: TRM | 884 | 1.369 | 0 | 6 |
| Referencia: DIVIPOLA | 125 | 125 | 0 | 3 |
| **Total** | | | **85** | **86** |

XM tiene más filas en plata que en bronce porque cada fila de bronce trae 24 horas y en plata
queda una fila por hora. La TRM crece porque una vigencia (por ejemplo, la del viernes) se expande
a un valor por día.

**Principales reglas de EnerAndes (antes → después)**

| Problema | Regla aplicada | Antes → después |
|---|---|---|
| Título y notas antes del encabezado (hojas 2025 y 2026) | Buscar la fila de encabezado y descartar las de arriba | 6 → 0 filas |
| Encabezados distintos entre hojas | Mapear cada encabezado a un nombre estándar | 29 → 8 nombres |
| Filas TOTAL | Eliminarlas | 4 → 0 |
| Filas duplicadas | Dejar una sola copia | 120 → 0 |
| Fechas en 4 formatos (`2024-03`, `mar-24`, `03/2024`, `01/03/2026`) | Convertir a AAAA-MM; `01/03/2026` = marzo | 4 → 1 formato |
| Energía en MWh (hoja 2024) | Multiplicar por 1.000 | 337 → 0 filas en MWh |
| Municipio escrito de varias formas | Unificar con el código DIVIPOLA | 32 → 15 valores |
| Segmento escrito de varias formas / vacío | Unificar / marcar `No informado` | 6 → 3 valores / 28 → 0 |
| Tipo de compra escrito de varias formas | Unificar a Bolsa y Contrato | 4 → 2 valores |
| Energía vacía | Cuarentena | 25 → 0 |
| Energía negativa | Cuarentena | 18 → 0 |
| Valor facturado vacío | Dejarlo vacío y documentarlo | 28 → 28 |

**Cuarentena (85 filas):** EnerAndes 43 (25 por energía vacía y 18 por energía negativa) e IDEAM 42
(15 días con precipitación fuera de 0 a 300 mm y 27 con temperatura fuera de -5 a 45 °C). El detalle de las 86 reglas
está en [`docs/reporte_calidad.md`](docs/reporte_calidad.md).

**Pruebas:** `python -m pytest` ejecuta 28 pruebas, y el workflow las corre en cada ejecución.
Las 7 de la clase están en `tests/test_limpieza.py` y las 12 de la EA2, en
`tests/test_reglas_ea2.py`: MWh → kWh, fechas `mar-24` y `03/2024`, `01/03/2026` como marzo, fase
ENSO, trimestre → mes central, XM de 24 columnas a filas, entre otras. Las 6 nuevas de la EA3:

| Prueba | Qué comprueba |
|---|---|
| `test_exportar_oro.py::test_exporta_un_parquet_por_tabla` | La exportación de la capa oro crea un Parquet por tabla, con sus filas |
| `test_dashboard.py::test_costos_de_compra_cruza_fecha_id_con_mes_id` | Las ventas (`fecha_id` AAAAMMDD) se cruzan con el precio de su mes (`mes_id` AAAAMM) y el costo es energía × precio |
| `test_dashboard.py::test_costo_bolsa_por_fase_calcula_el_kpi_de_la_pregunta_propia` | El KPI de la pregunta propia (costo medio en bolsa por fase ENSO) da el valor calculado a mano |
| `test_dashboard.py::test_filtrar_ventas_por_anio_municipio_y_segmento` | Los filtros del dashboard (años, municipio, segmento) dejan las filas correctas |
| `test_dashboard.py::test_demanda_por_hora_encuentra_la_hora_pico` | La demanda por hora se pasa a MWh y encuentra la hora pico |
| `test_dashboard.py::test_correlacion_por_rezago_detecta_el_rezago_correcto` | La correlación por rezago encuentra el rezago de una serie desplazada 2 meses |

---

## Capa oro: modelo dimensional

- Diagrama detallado y grano de cada hecho: [`docs/modelo_dimensional.md`](docs/modelo_dimensional.md)
- Diccionario de datos: [`docs/diccionario_datos.md`](docs/diccionario_datos.md)

```mermaid
erDiagram
    dim_fecha ||--o{ fact_ventas_mensual : fecha_id
    dim_municipio ||--o{ fact_ventas_mensual : municipio_id
    dim_segmento ||--o{ fact_ventas_mensual : segmento_id
    dim_fecha ||--o{ fact_mercado_horario : fecha_id
    dim_fecha ||--o{ fact_generacion_recurso : fecha_id
    dim_recurso ||--o{ fact_generacion_recurso : recurso_id
    dim_fecha ||--o{ fact_hidrologia_diaria : fecha_id
    dim_fecha ||--o{ fact_clima_diario : fecha_id
    dim_estacion ||--o{ fact_clima_diario : estacion_id
    dim_municipio ||--o{ fact_clima_diario : municipio_id
    dim_municipio ||--o{ dim_estacion : municipio_id
```

| Hechos | Grano |
|---|---|
| `fact_ventas_mensual` | mes x municipio x segmento x tipo de compra (2023-2026) |
| `fact_mercado_horario` | fecha x hora (precio de bolsa y demanda) |
| `fact_generacion_recurso` | fecha x hora x planta |
| `fact_hidrologia_diaria` | fecha (embalses y aportes del SIN) |
| `fact_clima_diario` | fecha x estación del IDEAM |
| `fact_mercado_mensual` | mes (embalses %, aportes %, precio de bolsa y de contrato, ONI y fase ENSO), desde 2015 |
| `fact_generacion_mensual` | mes x tipo de planta (energía y participación) |

Dimensiones: `dim_fecha` (día, mes, trimestre, día de la semana y fase ENSO), `dim_municipio`,
`dim_segmento`, `dim_recurso`, `dim_estacion`.

---

## Consultas de negocio (capa oro)

Archivos en [`consultas/oro/`](consultas/oro/). Los resultados se obtuvieron con `python -m src.consultar` sobre los datos descargados el 2026-11-11.

### 1. ¿Cuánto sube el precio de bolsa con El Niño?

[`01_precio_bolsa_por_fase_enso.sql`](consultas/oro/01_precio_bolsa_por_fase_enso.sql)

| fase_enso | meses | precio_promedio_cop_kwh | precio_mediano_cop_kwh | precio_maximo_cop_kwh | precio_promedio_usd_mwh | demanda_mensual_twh |
|---|---|---|---|---|---|---|
| El Niño | 16 | 667.1 | 646.3 | 1,846.7 | 177.8 | 7.12 |
| Neutral | 25 | 412.1 | 271.5 | 2,675.6 | 97.8 | 6.93 |
| La Niña | 4 | 260.4 | 243.8 | 1,079.2 | 63.6 | 7.09 |

**Lectura:** Con El Niño el precio de bolsa promedio (667 COP/kWh) es **2,6 veces** el de La Niña (260 COP/kWh) y un 62 % mayor que en meses neutrales, aunque la demanda casi no cambia. El precio horario más alto (2.676 COP/kWh, el 6 de noviembre de 2024) se dio en un mes neutral, y octubre de 2024 tuvo el promedio mensual más alto (1.529 COP/kWh) con aportes bajos: la fase ENSO no lo explica todo.

### 2. ¿Cuánto expone a EnerAndes su compra en bolsa?

[`02_exposicion_enerandes_a_bolsa.sql`](consultas/oro/02_exposicion_enerandes_a_bolsa.sql)

| anio | energia_bolsa_gwh | pct_energia_en_bolsa | costo_bolsa_mil_millones_cop | facturado_bolsa_mil_millones_cop | precio_bolsa_promedio_cop_kwh |
|---|---|---|---|---|---|
| 2023 | 159.3 | 22.1 | 88.8 | 140 | 557.8 |
| 2024 | 164 | 22.3 | 110.1 | 155.7 | 676.2 |
| 2025 | 171.8 | 22.3 | 41 | 180.3 | 241.3 |
| 2026 | 130.7 | 22 | 63.1 | 148.6 | 476.4 |

**Lectura:** EnerAndes compra alrededor del **22 % de su energía en bolsa** todos los años. Con el precio de bolsa de cada mes, ese componente le habría costado 110 mil millones de COP en 2024 (El Niño de enero a abril y precios altos al final del año) frente a 41 mil millones en 2025 (Neutral y La Niña): el mismo volumen comprado en bolsa costó 2,7 veces más.

### 3. ¿Cómo cambia la mezcla de generación con la fase ENSO?

[`03_mezcla_generacion_por_fase_enso.sql`](consultas/oro/03_mezcla_generacion_por_fase_enso.sql)

| fase_enso | tipo_generacion | generacion_twh | participacion_pct |
|---|---|---|---|
| El Niño | HIDRAULICA | 74.05 | 65.2 |
| El Niño | TERMICA | 33.15 | 29.2 |
| El Niño | SOLAR | 4.92 | 4.3 |
| El Niño | COGENERADOR | 1.14 | 1 |
| El Niño | EOLICA | 0.25 | 0.2 |
| El Niño | NO INFORMADO | 0.07 | 0.1 |
| La Niña | HIDRAULICA | 23.23 | 82 |
| La Niña | TERMICA | 3.41 | 12 |
| La Niña | SOLAR | 1.33 | 4.7 |
| La Niña | COGENERADOR | 0.29 | 1 |
| La Niña | EOLICA | 0.05 | 0.2 |
| La Niña | NO INFORMADO | 0.01 | 0 |
| Neutral | HIDRAULICA | 132.67 | 76.7 |
| Neutral | TERMICA | 30.25 | 17.5 |
| Neutral | SOLAR | 7.96 | 4.6 |
| Neutral | COGENERADOR | 1.69 | 1 |
| Neutral | EOLICA | 0.33 | 0.2 |
| Neutral | NO INFORMADO | 0.09 | 0 |

**Lectura:** Con La Niña el 82 % de la energía es hidráulica y el 12 % térmica; con El Niño la hidráulica baja al 65 % y la térmica sube al **29 %**. El reemplazo de agua por combustibles explica buena parte del alza del precio de la consulta 1. `NO INFORMADO` son las plantas que generan pero no están en ListadoRecursos.

### 4. Cuando llueve menos, ¿bajan los aportes y sube el precio?

[`04_lluvia_aportes_y_precio_mensual.sql`](consultas/oro/04_lluvia_aportes_y_precio_mensual.sql)

<details><summary>Ver los 45 meses</summary>

| periodo | fase_enso | lluvia_antioquia_mm | aportes_twh | volumen_util_embalses_twh | precio_bolsa_cop_kwh |
|---|---|---|---|---|---|
| 2023-01 | La Niña | 75 | 5.96 | 13.96 | 372 |
| 2023-02 | Neutral | 37 | 3.38 | 11.89 | 526.7 |
| 2023-03 | Neutral | 124 | 7.88 | 10.92 | 293.5 |
| 2023-04 | Neutral | 118 | 7.4 | 10.86 | 227 |
| 2023-05 | Neutral | 148 | 6.81 | 11.02 | 569.7 |
| 2023-06 | El Niño | 106 | 7.06 | 12.68 | 462.2 |
| 2023-07 | El Niño | 141 | 7.25 | 14.09 | 521.6 |
| 2023-08 | El Niño | 162 | 5.71 | 14.88 | 529.8 |
| 2023-09 | El Niño | 94 | 3.56 | 13.79 | 1,015 |
| 2023-10 | El Niño | 99 | 4.63 | 12.72 | 1,015.4 |
| 2023-11 | El Niño | 103 | 6.15 | 13.06 | 504.5 |
| 2023-12 | El Niño | 50 | 3.64 | 12.49 | 656.2 |
| 2024-01 | El Niño | 8 | 2.32 | 11.05 | 558.7 |
| 2024-02 | El Niño | 40 | 2.32 | 8.71 | 568.7 |
| 2024-03 | El Niño | 35 | 2.18 | 6.39 | 622.8 |
| 2024-04 | El Niño | 60 | 3.99 | 5.32 | 748.7 |
| 2024-05 | Neutral | 277 | 8.73 | 6.61 | 291.5 |
| 2024-06 | Neutral | 90 | 9.86 | 8.93 | 280.7 |
| 2024-07 | Neutral | 28 | 7.27 | 10.3 | 285.1 |
| 2024-08 | Neutral | 94 | 4.52 | 9.95 | 567.4 |
| 2024-09 | Neutral | 55 | 3.7 | 8.95 | 873.7 |
| 2024-10 | Neutral | 147 | 4.79 | 9.21 | 1,529.1 |
| 2024-11 | Neutral | 465 | 7.39 | 10.76 | 1,046.4 |
| 2024-12 | Neutral | 274 | 4.55 | 11.4 | 741 |
| 2025-01 | Neutral | 235 | 4.08 | 11.29 | 519.7 |
| 2025-02 | Neutral | 31 | 4.68 | 9.76 | 428.7 |
| 2025-03 | Neutral | 128 | 6.34 | 8.87 | 228.5 |
| 2025-04 | Neutral | 261 | 9.71 | 9.22 | 140.6 |
| 2025-05 | Neutral | 218 | 12.54 | 11.6 | 126.7 |
| 2025-06 | Neutral | 262 | 11.48 | 13.51 | 112.5 |
| 2025-07 | Neutral | 209 | 9.36 | 14.15 | 134.9 |
| 2025-08 | Neutral | 280 | 6.77 | 14.15 | 241.4 |
| 2025-09 | Neutral | 259 | 5.96 | 14.2 | 293.7 |
| 2025-10 | La Niña | 330 | 7.19 | 14.12 | 170.9 |
| 2025-11 | La Niña | 236 | 6.96 | 14.45 | 219 |
| 2025-12 | La Niña | 144 | 5.68 | 14.11 | 278.5 |
| 2026-01 | Neutral | 217 | 5.94 | 13.34 | 212.4 |
| 2026-02 | Neutral | 204 | 6.46 | 12.66 | 124.4 |
| 2026-03 | Neutral | 139 | 5.2 | 11.42 | 220.2 |
| 2026-04 | Neutral | 224 | 6.3 | 10.61 | 269 |
| 2026-05 | El Niño | 200 | 6.66 | 11.1 | 505 |
| 2026-06 | El Niño | 201 | 6.39 | 12.42 | 546.3 |
| 2026-07 | El Niño | 219 | 6.18 | 13.78 | 789.8 |
| 2026-08 | El Niño |  | 5.11 | 13.78 | 943.5 |
| 2026-09 | El Niño |  | 4.1 | 13.7 | 677 |

</details>

**Lectura:** Los meses con menos aportes hídricos tienen precios más altos: la correlación aportes–precio es **-0,55**. La lluvia de las estaciones de Antioquia casi no se correlaciona con el precio (-0,16), porque el precio depende de los aportes de todo el SIN y no solo de Antioquia, y porque la cobertura del IDEAM entre 2023-09 y 2024-10 es baja (ver el reporte de calidad). El IDEAM llega solo hasta 2026-07.

### 5. ¿En qué municipios crecen más las ventas de EnerAndes?

[`05_ventas_por_municipio.sql`](consultas/oro/05_ventas_por_municipio.sql)

| municipio | gwh_2023 | gwh_2024 | gwh_2025 | gwh_2026 | crecimiento_2023_2026_pct |
|---|---|---|---|---|---|
| Caucasia | 10.9 | 11.9 | 13 | 13.2 | 20.8 |
| Turbo | 13.2 | 15 | 15.4 | 15.5 | 17 |
| Sabaneta | 21 | 22.6 | 22.8 | 23.8 | 13.4 |
| Santa Fé de Antioquia | 4.7 | 4.9 | 5.1 | 5.3 | 12.5 |
| Bello | 59.1 | 62.9 | 67.1 | 66.2 | 12.1 |
| Girardota | 9.6 | 9.9 | 10.3 | 10.5 | 9.7 |
| Marinilla | 9.6 | 10 | 10 | 10.5 | 9.5 |
| Apartadó | 19.3 | 20.1 | 20.5 | 21.2 | 9.5 |
| Medellín | 241.6 | 240.5 | 256.3 | 264.3 | 9.4 |
| La Estrella | 12.2 | 11.9 | 12.7 | 13.4 | 9.4 |
| Itagüí | 46.2 | 47.5 | 49.2 | 50.6 | 9.4 |
| Rionegro | 29.2 | 30 | 30.1 | 31.8 | 8.8 |
| Copacabana | 12.2 | 12.5 | 12.5 | 13.1 | 8.1 |
| Caldas | 11.9 | 12.6 | 12.9 | 12.7 | 6.8 |
| Envigado | 40.9 | 42.4 | 43.6 | 43 | 5.1 |

**Lectura:** Comparando enero a septiembre de cada año, Caucasia (+20,8 %) y Turbo (+17 %) son los municipios que más crecen. Medellín concentra el 44 % de la energía vendida y crece un 9,4 %.

---

## Automatización con GitHub Actions

[![pipeline-observatorio](https://github.com/cristianvicioso/pi4-observatorio-energia-Vicioso/actions/workflows/pipeline.yml/badge.svg)](https://github.com/cristianvicioso/pi4-observatorio-energia-Vicioso/actions/workflows/pipeline.yml)

El workflow [`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml) se ejecuta:

- **solo, todos los días** a las 11:00 UTC (6:00 a. m. en Colombia), con `schedule` y `cron: "0 11 * * *"`;
- **a mano**, con el botón *Run workflow* de la pestaña Actions (`workflow_dispatch`);
- en cada Pull Request hacia `main`.

| Paso | Comando |
|---|---|
| Bronce (extracción) | `python -m src.pipeline` |
| Plata (limpieza y pandera) | `python -m src.transformar --solo-plata` |
| Oro (modelos y pruebas de dbt) | `dbt build --project-dir dbt --profiles-dir dbt` |
| Pruebas | `python -m pytest -v` (28 pruebas) |
| Exportar la capa oro | `python -m src.exportar_oro` (12 archivos Parquet) |
| Publicar | `actions/upload-artifact` → artefacto `capa-oro`, guardado 7 días |

Las descargas parciales del IDEAM se guardan en la caché de Actions, para que una ejecución
cortada no empiece de cero. **No hay claves en el repositorio:** ninguna de las fuentes pide una.
Si una fuente la pidiera, iría en *GitHub Secrets* y en un archivo `.env`, que ya está en `.gitignore`.

---

## Dashboard

Hecho en **Streamlit** sobre la capa oro: [`dashboard/app.py`](dashboard/app.py) (la página) y
[`dashboard/datos.py`](dashboard/datos.py) (los cálculos, probados con pytest).

```bash
streamlit run dashboard/app.py      # se abre solo en http://localhost:8501
```

**Dashboard publicado (Streamlit Community Cloud):** https://observatorio-enerandes-cv.streamlit.app

Si el navegador ofrece traducir la página, no hace falta: ya está en español, y el traductor
automático rompe las páginas de Streamlit (error `removeChild`). El dashboard se marca como "no traducir".
La versión publicada lee la copia de la capa oro en [`dashboard/datos_oro/`](dashboard/datos_oro/)
(las 6 tablas que usa, unos 450 KB), porque `data/gold/` no se sube a GitHub. Para actualizarla:
`python -m src.exportar_oro`, luego `python dashboard/actualizar_datos.py`, y se hace commit de la carpeta.
En la nube se instala [`dashboard/requirements.txt`](dashboard/requirements.txt) (solo streamlit, pandas y pyarrow).

- **Filtros:** rango de años, fase ENSO, municipio y segmento.
- **4 KPIs arriba:** embalses del último mes, precio de bolsa, ONI con su fase y participación hidráulica.
- **Una pestaña por pregunta de negocio**, con 10 gráficos y 3 tablas en total:

| Pestaña | Pregunta | Visualizaciones |
|---|---|---|
| 1 · Riesgo hídrico | ¿Cómo han evolucionado los embalses y en qué se parece 2026 a los Niños anteriores? | Línea de embalses desde 2015 + tabla por episodio de El Niño |
| 2 · Clima → precio | ¿Qué relación hay entre el ONI, los aportes y el precio de bolsa? | Líneas de ONI, precio y aportes + barras de correlación por rezago |
| 3 · Generación | ¿De qué fuente viene la energía y cómo cambia en época seca? | Barras apiladas por tipo de planta y mes |
| 4 · Demanda | ¿Cuáles son los patrones de demanda? ¿Cuál es la hora pico? | KPI de hora pico + demanda por hora y por día de la semana |
| 5 · Impacto en el negocio | ¿Cuánto habría costado comprar en bolsa en lugar de por contrato? | Barras de costo por mes + tabla de riesgo por municipio y segmento |
| 6 · Pregunta propia | ¿Cuánto le cuesta a EnerAndes la energía que compra en bolsa según la fase ENSO? | Costo medio por kWh y costo mensual por fase + tabla |

| | |
|---|---|
| ![Riesgo hídrico](docs/capturas/dashboard_1.png) | ![Clima y precio](docs/capturas/dashboard_2.png) |
| ![Generación](docs/capturas/dashboard_3.png) | ![Demanda](docs/capturas/dashboard_4.png) |
| ![Impacto en el negocio](docs/capturas/dashboard_5.png) | ![Pregunta propia](docs/capturas/dashboard_6.png) |

---

## Hallazgos principales

El detalle, con un gráfico por pregunta, está en el [informe final](docs/informe_final.pdf)
(dirigido a la gerencia de EnerAndes). Datos del 1 de enero de 2023 al 30 de septiembre de 2026.

1. **Riesgo hídrico:** en septiembre de 2026 los embalses están en **78,4 %** y en 2026 promedian
   73,3 %, frente a 55,8 % en El Niño 2015-2016 y 57,3 % en El Niño 2023-2024 (mínimo de 30,7 % en
   abril de 2024). No hay riesgo inmediato de apagón, pero los aportes bajaron de 139 % a 66 % de lo normal.
2. **Clima y precio:** los aportes mueven el precio en el mismo mes (correlación **-0,68**); el ONI
   avisa con 1 a 2 meses (+0,42). Con El Niño el precio de bolsa promedio fue 673 COP/kWh, frente a
   265 con La Niña; el de contrato casi no cambia (281 a 291 COP/kWh).
3. **Generación:** con El Niño la generación térmica sube al **29 %** (12 % con La Niña). Récord:
   46,6 % en abril de 2024.
4. **Demanda:** la hora pico es las **19:00** (10.925 MWh, +35 % frente a las 3:00), y a esa hora
   la bolsa cuesta un 60 % más que en la madrugada.
5. **Impacto en el negocio:** EnerAndes compra el **22 %** de su energía en bolsa todos los años.
   Esa energía le costó **127.700 millones de pesos más** que si la hubiera contratado (2023 a
   sep. 2026). Medellín, Bello, Itagüí y Envigado concentran el 71,4 % de esa energía.
6. **Pregunta propia:** con El Niño cada kWh comprado en bolsa le costó a EnerAndes **674 COP**,
   2,6 veces lo que le costó con La Niña (261 COP/kWh).

**Recomendación principal:** bajar la compra en bolsa del 22 % al 10 % mientras el ONI esté en +0,5
o más. Con los precios reales, en los 16 meses de El Niño eso habría ahorrado unos 47.500 millones de pesos.

---

## Uso de IA

| Herramienta | Para qué se usó |
|---|---|
| **Claude Code** (Anthropic, en VS Code) | Revisar y depurar código (por ejemplo, el cruce de `fecha_id` con `mes_id` del dashboard y la descarga de los embalses, que llegaban en kWh en lugar de %), proponer pruebas de pytest, ajustar la configuración de Streamlit, redactar borradores de la documentación y del informe, y preparar los commits. |

Toda salida de la IA se revisó antes de aceptarla: el código se ejecutó y se probó (`pytest`,
`dbt build` y el dashboard en el navegador), y cada número del informe y de este README se volvió
a calcular con la capa oro. Las decisiones de limpieza, de modelado y las recomendaciones son del
estudiante. No se le dieron a la IA datos personales ni claves.

---

## Limitaciones

- **Precio de contrato:** se usa el promedio de los contratos del mercado (XM, `PrecPromCont`), no el
  de los contratos reales de EnerAndes, que no están en los datos. Los ahorros son estimaciones.
- **Pocos meses de La Niña:** solo 4 meses entre 2023 y 2026 (16 de El Niño y 25 neutrales).
- **Correlación no es causalidad:** el precio también depende del gas, de los mantenimientos y de la
  regulación (octubre de 2024 tuvo el precio más alto, 1.553 COP/kWh, en un mes neutral).
- **IDEAM:** pocas estaciones entre 2023-09 y 2024-10 y sin datos después de 2026-07.
- **Ventas de EnerAndes:** 43 filas en cuarentena y 28 sin valor facturado; son mensuales, así que no
  permiten medir la exposición por hora.
- **Periodo:** los datos llegan al 30 de septiembre de 2026 y el ONI se publica con 1 o 2 meses de retraso.
- **Dashboard publicado:** muestra la copia de `dashboard/datos_oro/` (datos hasta el 30 de
  septiembre de 2026). No se actualiza sola con cada ejecución del workflow: hay que repetir
  `python dashboard/actualizar_datos.py` y hacer commit.

