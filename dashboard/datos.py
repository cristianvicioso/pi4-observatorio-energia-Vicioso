"""
Los DATOS y los CALCULOS del dashboard.

Lee las tablas de la capa oro (data/gold/*.parquet) y calcula lo que necesitan
las preguntas de negocio. Esta separado de app.py para poder PROBARLO con
pytest (tests/test_dashboard.py) sin abrir la pagina.
"""
# Path: para armar rutas de archivos que funcionan en Windows, Mac y Linux
from pathlib import Path

# pandas: tablas en memoria (DataFrames)
import pandas as pd

# Las tablas de la capa oro que usa el dashboard (las copia dashboard/actualizar_datos.py)
TABLAS_DASHBOARD = ["fact_mercado_mensual", "fact_mercado_horario", "fact_generacion_mensual",
                    "fact_ventas_mensual", "dim_municipio", "dim_segmento"]

# La carpeta de la capa oro: dos niveles arriba de este archivo (la raiz) + data/gold.
# data/gold/ no se sube a GitHub. Si no existe (por ejemplo, en Streamlit Community Cloud),
# se usa la copia de dashboard/datos_oro/, que si esta en el repositorio
_GOLD = Path(__file__).resolve().parent.parent / "data" / "gold"
_COPIA = Path(__file__).resolve().parent / "datos_oro"
CARPETA_ORO = _GOLD if (_GOLD / "fact_mercado_mensual.parquet").exists() else _COPIA


def cargar(tabla: str) -> pd.DataFrame:
    """Lee una tabla de la capa oro. Ejemplo: cargar("fact_mercado_mensual")."""
    # La ruta del archivo: data/gold/<tabla>.parquet
    df = pd.read_parquet(CARPETA_ORO / f"{tabla}.parquet")
    # Las columnas de fecha llegan como objetos 'date': se pasan a fechas de pandas
    # para poder filtrarlas y graficarlas (por ejemplo, mes >= '2023-01-01')
    for columna in ("mes", "fecha"):
        if columna in df.columns:
            df[columna] = pd.to_datetime(df[columna])
    return df


def ventas_con_nombres() -> pd.DataFrame:
    """Las ventas con el nombre del municipio y del segmento (une el hecho con sus dimensiones)."""
    # merge = join: une por la llave. Igual que un JOIN de SQL
    return (cargar("fact_ventas_mensual")
            .merge(cargar("dim_municipio"), on="municipio_id")
            .merge(cargar("dim_segmento"), on="segmento_id"))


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
    # Las ventas traen fecha_id (AAAAMMDD, ej. 20230101) y el mercado mes_id (AAAAMM).
    # Si falta mes_id se calcula quitando el dia: 20230101 // 100 = 202301
    if "mes_id" not in ventas.columns:
        ventas = ventas.assign(mes_id=ventas["fecha_id"] // 100)
    # Trae a cada venta los dos precios de su mes
    df = ventas.merge(mercado[["mes_id", "precio_bolsa_cop_kwh", "precio_contrato_cop_kwh"]],
                      on="mes_id", how="left")
    # kWh x COP/kWh = COP
    df["costo_bolsa"] = df["energia_kwh"] * df["precio_bolsa_cop_kwh"]
    df["costo_contrato"] = df["energia_kwh"] * df["precio_contrato_cop_kwh"]
    df["sobrecosto"] = df["costo_bolsa"] - df["costo_contrato"]
    return df


def filtrar_ventas(ventas: pd.DataFrame, desde: int, hasta: int,
                   municipios=None, segmentos=None) -> pd.DataFrame:
    """
    Aplica los filtros del dashboard a las ventas: rango de anos y, si se eligen,
    municipios y segmentos (una lista vacia o None = todos).
    """
    # fecha_id = AAAAMMDD -> el ano son los 4 primeros digitos: 20230101 // 10000 = 2023
    anio = ventas["fecha_id"] // 10000
    df = ventas[(anio >= desde) & (anio <= hasta)]
    if municipios:
        df = df[df["municipio"].isin(municipios)]
    if segmentos:
        df = df[df["segmento"].isin(segmentos)]
    return df


def costo_bolsa_por_fase(costos: pd.DataFrame, mercado: pd.DataFrame) -> pd.DataFrame:
    """
    Pregunta propia: cuanto le cuesta a EnerAndes la energia que compra EN BOLSA
    segun la fase ENSO del mes. Integra EnerAndes (ventas), XM (precio) y NOAA (fase).

    costos:  la salida de costos_de_compra (necesita mes_id, tipo_compra, energia_kwh, costo_bolsa)
    mercado: necesita mes_id y fase_enso
    Devuelve una fila por fase con:
      meses:                 cuantos meses de esa fase hay en las ventas
      energia_bolsa_gwh:     la energia comprada en bolsa en esos meses
      costo_mensual_millones: lo que costo esa energia, en promedio por mes
      costo_medio_cop_kwh:   costo / energia = el precio que pago en promedio
    """
    bolsa = costos[costos["tipo_compra"] == "Bolsa"]
    # Una fila por mes: la energia y el costo de ese mes, con su fase
    por_mes = (bolsa.groupby("mes_id", as_index=False)[["energia_kwh", "costo_bolsa"]].sum()
               .merge(mercado[["mes_id", "fase_enso"]], on="mes_id", how="inner")
               .dropna(subset=["fase_enso", "costo_bolsa"]))
    por_fase = por_mes.groupby("fase_enso", as_index=False).agg(
        meses=("mes_id", "nunique"), energia_kwh=("energia_kwh", "sum"), costo=("costo_bolsa", "sum"))
    por_fase["energia_bolsa_gwh"] = (por_fase["energia_kwh"] / 1e6).round(1)
    por_fase["costo_mensual_millones"] = (por_fase["costo"] / por_fase["meses"] / 1e6).round(0)
    por_fase["costo_medio_cop_kwh"] = (por_fase["costo"] / por_fase["energia_kwh"]).round(1)
    return por_fase[["fase_enso", "meses", "energia_bolsa_gwh", "costo_mensual_millones",
                     "costo_medio_cop_kwh"]].sort_values("costo_medio_cop_kwh", ascending=False)


def correlacion_por_rezago(df: pd.DataFrame, causa: str, efecto: str, max_meses: int = 6) -> pd.DataFrame:
    """
    Pregunta 2: con cuantos meses de rezago se nota la CAUSA (por ejemplo, el ONI)
    en el EFECTO (por ejemplo, el precio de bolsa).

    Para cada rezago k = 0, 1, ..., max_meses compara la causa de hace k meses
    con el efecto de hoy. La correlacion va de -1 a 1: cerca de 1 = suben juntos.
    df debe estar ordenado por mes, una fila por mes.
    """
    filas = []
    for k in range(max_meses + 1):
        # shift(k): corre la columna k filas hacia abajo = el valor de hace k meses
        r = df[causa].shift(k).corr(df[efecto])
        filas.append({"rezago_meses": k, "correlacion": round(r, 2)})
    return pd.DataFrame(filas)


def demanda_por(df: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Pregunta 4: la demanda promedio por hora, por dia de la semana o por mes, en MWh."""
    # groupby: agrupa por la columna y saca el promedio de la demanda en cada grupo
    resultado = df.groupby(columna, as_index=False)["demanda_kwh"].mean()
    # kWh -> MWh, para que los numeros sean mas cortos
    resultado["demanda_mwh"] = (resultado["demanda_kwh"] / 1000).round(0)
    return resultado[[columna, "demanda_mwh"]]
