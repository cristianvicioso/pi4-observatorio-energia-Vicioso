"""
Genera los graficos del informe final (docs/informe/graficos/*.png) con la capa oro.

Usa los mismos calculos del dashboard (dashboard/datos.py), asi el informe y el
dashboard muestran los mismos numeros.

Uso (desde la raiz del proyecto, con data/gold/ ya exportado):
    python -m src.exportar_oro                 # si data/gold/ no existe
    python docs/informe/generar_graficos.py
Luego el PDF se arma imprimiendo docs/informe/informe_final.html (ver README).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                  # sin ventana: solo guarda los archivos
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from dashboard.datos import (cargar, correlacion_por_rezago, costo_bolsa_por_fase,   # noqa: E402
                             costos_de_compra, demanda_por, ventas_con_nombres)

SALIDA = Path(__file__).resolve().parent / "graficos"
SALIDA.mkdir(exist_ok=True)

# Colores: uno por fase ENSO y dos de apoyo
FASE = {"El Niño": "#c0392b", "Neutral": "#7f8c8d", "La Niña": "#2471a3"}
AZUL, GRIS = "#1f4e79", "#95a5a6"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 11, "figure.dpi": 150})


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(SALIDA / nombre, bbox_inches="tight")
    plt.close(fig)
    print("grafico:", SALIDA / nombre)


mercado = cargar("fact_mercado_mensual").sort_values("mes")
mercado["fase_enso"] = mercado["fase_enso"].fillna("Sin dato")


def sombrear_nino(ax, df):
    """Sombrea en rojo claro los meses de El Nino."""
    for mes in df.loc[df["fase_enso"] == "El Niño", "mes"]:
        ax.axvspan(mes, mes + __import__("pandas").DateOffset(months=1), color=FASE["El Niño"], alpha=0.12, lw=0)


# --- P1: embalses desde 2015 ------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 3.2))
sombrear_nino(ax, mercado)
ax.plot(mercado["mes"], mercado["embalses_pct"], color=AZUL, lw=1.6)
ax.axhline(40, color=FASE["El Niño"], ls="--", lw=1)
ax.text(mercado["mes"].iloc[2], 41.5, "40 %: zona de alerta", color=FASE["El Niño"], fontsize=8)
minimo = mercado.loc[mercado["embalses_pct"].idxmin()]
ax.annotate(f"Mínimo: {minimo['embalses_pct']:.1f} %\n({minimo['mes']:%Y-%m})", (minimo["mes"], minimo["embalses_pct"]),
            xytext=(-95, -5), textcoords="offset points", fontsize=8, arrowprops={"arrowstyle": "->"})
ax.set_ylabel("Volumen útil (%)")
ax.set_title("Embalses del SIN por mes, 2015-2026 (sombreado: El Niño)")
guardar(fig, "p1_embalses.png")

# --- P2: ONI, aportes y precio ---------------------------------------------
con_precio = mercado.dropna(subset=["precio_bolsa_cop_kwh"]).reset_index(drop=True)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2), gridspec_kw={"width_ratios": [1.7, 1]})
sombrear_nino(a1, con_precio)
a1.plot(con_precio["mes"], con_precio["precio_bolsa_cop_kwh"], color=AZUL, lw=1.6, label="Precio de bolsa")
a1.plot(con_precio["mes"], con_precio["precio_contrato_cop_kwh"], color=GRIS, lw=1.4, ls="--", label="Precio de contrato")
a1.set_ylabel("COP/kWh")
a1.set_title("Precio de bolsa y de contrato (sombreado: El Niño)")
a1.legend(fontsize=8, frameon=False)
oni = correlacion_por_rezago(con_precio, "oni", "precio_bolsa_cop_kwh")
apo = correlacion_por_rezago(con_precio, "aportes_pct", "precio_bolsa_cop_kwh")
x = oni["rezago_meses"]
a2.bar(x - 0.2, oni["correlacion"], 0.4, color=FASE["El Niño"], label="ONI")
a2.bar(x + 0.2, apo["correlacion"], 0.4, color=FASE["La Niña"], label="Aportes (%)")
a2.axhline(0, color="black", lw=0.6)
a2.set_xlabel("Meses de rezago")
a2.set_ylabel("Correlación con el precio")
a2.set_title("¿Con cuánto rezago se nota?")
a2.legend(fontsize=8, frameon=False)
guardar(fig, "p2_clima_precio.png")

# --- P3: mezcla de generacion por fase -------------------------------------
gen = cargar("fact_generacion_mensual").merge(mercado[["mes", "fase_enso"]], on="mes")
mezcla = (gen.groupby(["fase_enso", "tipo"])["participacion_pct"].mean().unstack()
          .reindex(["La Niña", "Neutral", "El Niño"]))
tipos = ["HIDRAULICA", "TERMICA", "SOLAR", "COGENERADOR", "EOLICA"]
colores = {"HIDRAULICA": "#2471a3", "TERMICA": "#c0392b", "SOLAR": "#f1c40f", "COGENERADOR": "#8e44ad", "EOLICA": "#16a085"}
fig, ax = plt.subplots(figsize=(7, 2.8))
izq = [0] * len(mezcla)
for t in tipos:
    vals = mezcla[t].fillna(0).values
    ax.barh(mezcla.index, vals, left=izq, color=colores[t], label=t.capitalize())
    for i, v in enumerate(vals):
        if v >= 4:
            ax.text(izq[i] + v / 2, i, f"{v:.0f} %", ha="center", va="center", color="white", fontsize=8, fontweight="bold")
    izq = [a + b for a, b in zip(izq, vals)]
ax.set_xlim(0, 100)
ax.set_xlabel("Participación promedio en la generación del mes (%)")
ax.set_title("Mezcla de generación según la fase ENSO (2023-2026)")
ax.legend(ncol=5, fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.28))
guardar(fig, "p3_generacion.png")

# --- P4: demanda y precio por hora ------------------------------------------
horario = cargar("fact_mercado_horario")
por_hora = demanda_por(horario, "hora")
precio_hora = horario.groupby("hora")["precio_cop_kwh"].mean()
fig, ax = plt.subplots(figsize=(8, 3))
barras = ax.bar(por_hora["hora"], por_hora["demanda_mwh"], color=GRIS)
pico = por_hora["demanda_mwh"].idxmax()
barras[pico].set_color(AZUL)
ax.set_ylim(7000, 11500)
ax.set_xlabel("Hora del día")
ax.set_ylabel("Demanda promedio (MWh)")
ax2 = ax.twinx()
ax2.plot(precio_hora.index, precio_hora.values, color=FASE["El Niño"], marker="o", ms=3, lw=1.5)
ax2.set_ylabel("Precio de bolsa (COP/kWh)", color=FASE["El Niño"])
ax2.spines["right"].set_visible(True)
ax.set_title("Demanda (barras) y precio de bolsa (línea) por hora, 2023-2026")
guardar(fig, "p4_demanda.png")

# --- P5: costo de la compra en bolsa y escenarios ---------------------------
ventas = ventas_con_nombres()
costos = costos_de_compra(ventas, mercado)
costos["anio"] = costos["fecha_id"] // 10000
bolsa = costos[costos["tipo_compra"] == "Bolsa"]
por_anio = bolsa.groupby("anio")[["costo_bolsa", "costo_contrato"]].sum() / 1e9
total = (costos.groupby("mes_id", as_index=False)["energia_kwh"].sum()
         .merge(mercado[["mes_id", "precio_bolsa_cop_kwh", "precio_contrato_cop_kwh"]], on="mes_id"))
escenarios = []
for p in [0, 10, 15, 22, 30]:
    c = (total["energia_kwh"] * (p / 100 * total["precio_bolsa_cop_kwh"]
                                 + (1 - p / 100) * total["precio_contrato_cop_kwh"])).sum() / 1e9
    escenarios.append((p, c))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2))
x = range(len(por_anio))
a1.bar([i - 0.2 for i in x], por_anio["costo_bolsa"], 0.4, color=FASE["El Niño"], label="Costo real en bolsa")
a1.bar([i + 0.2 for i in x], por_anio["costo_contrato"], 0.4, color=GRIS, label="Si se hubiera contratado")
a1.set_xticks(list(x), por_anio.index.astype(str))
a1.set_ylabel("Miles de millones de COP")
a1.set_title("Energía comprada en bolsa (22 %)")
a1.legend(fontsize=8, frameon=False)
a2.bar([f"{p} %" for p, _ in escenarios], [c for _, c in escenarios],
       color=[AZUL if p != 22 else FASE["El Niño"] for p, _ in escenarios])
for i, (p, c) in enumerate(escenarios):
    a2.text(i, c + 8, f"{c:,.0f}", ha="center", fontsize=8)
a2.set_ylim(700, 1020)
a2.set_xlabel("Porción de la energía comprada en bolsa")
a2.set_ylabel("Costo total 2023-2026 (miles de M)")
a2.set_title("Escenarios con los precios reales")
guardar(fig, "p5_negocio.png")

# --- P6: costo medio de la compra en bolsa por fase -------------------------
por_fase = costo_bolsa_por_fase(costos, mercado[mercado["fase_enso"] != "Sin dato"])
fig, ax = plt.subplots(figsize=(6, 2.8))
ax.bar(por_fase["fase_enso"], por_fase["costo_medio_cop_kwh"], color=[FASE[f] for f in por_fase["fase_enso"]])
for i, r in enumerate(por_fase.itertuples()):
    ax.text(i, r.costo_medio_cop_kwh + 12, f"{r.costo_medio_cop_kwh:,.0f} COP/kWh\n{r.costo_mensual_millones:,.0f} M/mes",
            ha="center", fontsize=8)
ax.set_ylim(0, por_fase["costo_medio_cop_kwh"].max() * 1.3)
ax.set_ylabel("Costo medio (COP/kWh)")
ax.set_title("Lo que pagó EnerAndes por cada kWh comprado en bolsa")
guardar(fig, "p6_pregunta_propia.png")
