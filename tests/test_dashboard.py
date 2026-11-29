"""
Pruebas automaticas de los calculos del dashboard (dashboard/datos.py).

Cada prueba arma una tabla pequena de ejemplo con pandas, llama a la funcion
del dashboard y compara el resultado con el valor calculado a mano.
No necesita los archivos de data/gold/ ni abrir la pagina: se ejecuta en un segundo.

Uso:
    python -m pytest -v
"""
# ---------------------------------------------------------------------------
# IMPORTS
# ---------------------------------------------------------------------------
import pandas as pd     # pandas: para armar las tablas de ejemplo
import pytest           # pytest.approx: compara numeros decimales sin problemas de redondeo

# Las funciones que se van a probar
from dashboard.datos import (correlacion_por_rezago, costo_bolsa_por_fase, costos_de_compra,
                             demanda_por, filtrar_ventas)


# ---------------------------------------------------------------------------
# DATOS DE EJEMPLO
# ---------------------------------------------------------------------------
def ventas_ejemplo() -> pd.DataFrame:
    """4 ventas en 2 meses (enero y febrero de 2024), como llegan de la capa oro."""
    return pd.DataFrame({
        "fecha_id": [20240101, 20240101, 20240201, 20240201],
        "municipio": ["Medellín", "Bello", "Medellín", "Bello"],
        "segmento": ["Residencial", "Industrial", "Residencial", "Industrial"],
        "tipo_compra": ["Contrato", "Bolsa", "Contrato", "Bolsa"],
        "energia_kwh": [1000.0, 500.0, 2000.0, 400.0],
    })


def mercado_ejemplo() -> pd.DataFrame:
    """Precios de bolsa y de contrato de los 2 meses, con su fase ENSO."""
    return pd.DataFrame({
        "mes_id": [202401, 202402],
        "precio_bolsa_cop_kwh": [600.0, 200.0],
        "precio_contrato_cop_kwh": [300.0, 300.0],
        "fase_enso": ["El Niño", "Neutral"],
    })


# ---------------------------------------------------------------------------
# PRUEBAS
# ---------------------------------------------------------------------------
def test_costos_de_compra_cruza_fecha_id_con_mes_id():
    # Las ventas traen fecha_id (AAAAMMDD) y el mercado mes_id (AAAAMM):
    # la funcion debe cruzarlas igual y calcular el costo con el precio de SU mes
    costos = costos_de_compra(ventas_ejemplo(), mercado_ejemplo())

    # Ninguna venta se queda sin precio (el cruce funciono)
    assert costos["precio_bolsa_cop_kwh"].notna().all()
    # Primera venta (enero): 1000 kWh x 600 = 600.000 en bolsa; x 300 = 300.000 por contrato
    primera = costos.iloc[0]
    assert primera["costo_bolsa"] == 600_000
    assert primera["costo_contrato"] == 300_000
    assert primera["sobrecosto"] == 300_000
    # Tercera venta (febrero): la bolsa (200) salio mas barata que el contrato (300)
    assert costos.iloc[2]["sobrecosto"] == 2000 * (200 - 300)


def test_costo_bolsa_por_fase_calcula_el_kpi_de_la_pregunta_propia():
    costos = costos_de_compra(ventas_ejemplo(), mercado_ejemplo())
    por_fase = costo_bolsa_por_fase(costos, mercado_ejemplo()).set_index("fase_enso")

    # Solo cuentan las compras EN BOLSA: 500 kWh en enero (El Niño) y 400 kWh en febrero (Neutral)
    assert list(por_fase.index) == ["El Niño", "Neutral"]          # ordenado de mas caro a mas barato
    assert por_fase.loc["El Niño", "costo_medio_cop_kwh"] == 600
    assert por_fase.loc["Neutral", "costo_medio_cop_kwh"] == 200
    # Costo mensual en millones: 500 x 600 = 300.000 COP = 0,3 millones -> redondeado a 0
    assert por_fase.loc["El Niño", "meses"] == 1


def test_filtrar_ventas_por_anio_municipio_y_segmento():
    ventas = pd.concat([ventas_ejemplo(),
                        ventas_ejemplo().assign(fecha_id=lambda d: d["fecha_id"] - 10000)])  # copia en 2023
    # Solo 2024: quedan las 4 ventas originales
    assert len(filtrar_ventas(ventas, 2024, 2024)) == 4
    # Los dos anos y solo Medellín: 2 ventas por ano
    medellin = filtrar_ventas(ventas, 2023, 2024, municipios=["Medellín"])
    assert len(medellin) == 4
    assert set(medellin["municipio"]) == {"Medellín"}
    # Lista vacia = todos los segmentos
    assert len(filtrar_ventas(ventas, 2023, 2024, segmentos=[])) == 8


def test_demanda_por_hora_encuentra_la_hora_pico():
    # 2 dias, 3 horas: la hora 19 es la de mayor demanda
    horario = pd.DataFrame({"hora": [18, 19, 20, 18, 19, 20],
                            "demanda_kwh": [8e6, 10e6, 9e6, 8e6, 12e6, 9e6]})
    por_hora = demanda_por(horario, "hora")

    # Una fila por hora, en MWh: la hora 19 promedia (10 + 12) / 2 = 11 millones de kWh = 11.000 MWh
    assert list(por_hora["hora"]) == [18, 19, 20]
    pico = por_hora.loc[por_hora["demanda_mwh"].idxmax()]
    assert pico["hora"] == 19
    assert pico["demanda_mwh"] == 11_000


def test_correlacion_por_rezago_detecta_el_rezago_correcto():
    # El efecto repite la causa 2 meses despues: la correlacion debe ser 1 con rezago 2
    causa = [1, 5, 2, 8, 3, 9, 4, 7, 6, 2]
    df = pd.DataFrame({"causa": causa, "efecto": [0, 0] + causa[:-2]})
    resultado = correlacion_por_rezago(df, "causa", "efecto", max_meses=4)

    # Una fila por rezago, de 0 a 4
    assert list(resultado["rezago_meses"]) == [0, 1, 2, 3, 4]
    mejor = resultado.loc[resultado["correlacion"].idxmax()]
    assert mejor["rezago_meses"] == 2
    assert mejor["correlacion"] == pytest.approx(1.0)
