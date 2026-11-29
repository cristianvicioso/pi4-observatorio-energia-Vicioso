"""
Configuracion central del pipeline.
Todo lo que puede cambiar (fechas, URLs, rutas) vive AQUI y no regado en el codigo.
"""
from datetime import date
from pathlib import Path

# --- Rango de fechas a extraer --------------------------------------------
# Para la clase usamos 2026 (rapido). Para el proyecto, amplien a 2023-01-01.
FECHA_INICIO = date(2026, 1, 1)
FECHA_FIN = date(2026, 9, 30)

# --- Rutas (relativas a la raiz del proyecto) ------------------------------
RAIZ = Path(__file__).resolve().parent.parent
DIR_INSUMOS = RAIZ / "data" / "insumos"
DIR_BRONZE = RAIZ / "data" / "bronze"
DIR_SILVER = RAIZ / "data" / "silver"       # capa plata: los datos ya limpios
DIR_DOCS = RAIZ / "docs"                    # documentacion: perfilamiento, reporte de calidad


# --- Fuente 1: API de XM (mercado electrico) -------------------------------
XM_URL = "https://servapibi.xm.com.co/{periodo}"   # periodo: hourly | daily | lists
XM_MAX_DIAS = 30                                    # la API no acepta rangos mas largos
# Historia desde 2015 para los embalses: para comparar 2026 con El Nino
# 2015-2016 y 2023-2024 (pregunta 1). Es una metrica DIARIA: rapida.
FECHA_HISTORIA = date(2015, 1, 1)
# Desde 2023 para los precios diarios y los aportes: 2023 es el ano de las
# ventas de EnerAndes (pregunta 5) y alli empieza El Nino 2023-2024.
FECHA_PRECIO = date(2023, 1, 1)
XM_METRICAS = [
    # (MetricId, Entity, periodo, nombre del archivo en bronce, desde que fecha)
    # --- Por HORA: solo el rango de la clase (son las mas pesadas) ---
    ("PrecBolsNaci", "Sistema", "hourly", "xm_precio_bolsa", FECHA_INICIO),
    ("DemaReal", "Sistema", "hourly", "xm_demanda", FECHA_INICIO),
    # Generacion de cada planta, hora por hora (pregunta 3): unas 16.000 filas por mes
    ("Gene", "Recurso", "hourly", "xm_generacion", FECHA_INICIO),
    # --- Por DIA: una sola fila por dia, rapidas ---
    ("PorcVoluUtilDiar", "Sistema", "daily", "xm_embalses_sistema", FECHA_HISTORIA),
    # Precio de bolsa del dia, ponderado por la demanda de cada hora
    ("PPPrecBolsNaci", "Sistema", "daily", "xm_precio_bolsa_diario", FECHA_PRECIO),
    # Precio promedio de los CONTRATOS: lo que se paga si se compra por contrato
    ("PrecPromCont", "Sistema", "daily", "xm_precio_contrato", FECHA_PRECIO),
    # Aportes hidricos: el agua que llega a los embalses (en energia, kWh)...
    ("AporEner", "Sistema", "daily", "xm_aportes_sistema", FECHA_PRECIO),
    # ...y lo que llega en promedio historico ese dia: aportes / media = % de lo normal
    ("AporEnerMediHist", "Sistema", "daily", "xm_aportes_media", FECHA_PRECIO),
]
# Listas de XM: no dependen de la fecha. ListadoRecursos dice de que TIPO es
# cada planta (HIDRAULICA, TERMICA, SOLAR, EOLICA...): asi se agrupa la generacion
XM_LISTAS = [
    # (MetricId, Entity, nombre del archivo en bronce)
    ("ListadoRecursos", "Sistema", "xm_listado_recursos"),
]

# --- Fuente 2: IDEAM en datos.gov.co (API Socrata / SoQL) ------------------
IDEAM_URL = "https://www.datos.gov.co/resource/s54a-sgyg.json"   # precipitacion
IDEAM_DEPARTAMENTO = "ANTIOQUIA"
IDEAM_DIAS_VENTANA = 7          # pedir de a una semana evita timeouts del servidor
# El IDEAM es la fuente MAS LENTA (5 a 30 s por semana). Para la clase pedimos
# solo jun-sep 2026. Para el proyecto, usen el mismo rango de las demas fuentes.
IDEAM_FECHA_INICIO = date(2026, 6, 1)

# --- Fuente 3: NOAA, indice de El Nino (archivo de texto) ------------------
NOAA_ONI_URL = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"

# --- Fuente 4: archivo interno de EnerAndes (Excel) ------------------------
ENERANDES_EXCEL = DIR_INSUMOS / "ventas_enerandes_2023_2026.xlsx"

# --- Comportamiento HTTP ---------------------------------------------------
HTTP_TIMEOUT = 120      # segundos por peticion
HTTP_REINTENTOS = 4     # intentos ante fallas de red o del servidor
