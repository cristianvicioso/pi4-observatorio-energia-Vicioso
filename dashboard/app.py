"""
Dashboard del Observatorio Energia y Clima, con Streamlit.

Responde las 6 preguntas de negocio del reto con las tablas de la capa oro.
Se ejecuta desde la raiz del proyecto con:
    streamlit run dashboard/app.py
y se abre en el navegador: http://localhost:8502
(el puerto se define en .streamlit/config.toml)
"""
# streamlit: convierte este programa de Python en una pagina web
import streamlit as st

# Los datos y los calculos (dashboard/datos.py)
from datos import (cargar, correlacion_por_rezago, costo_bolsa_por_fase, costos_de_compra, demanda_por,
                   filtrar_ventas, ventas_con_nombres)

# --- Configuracion de la pagina -------------------------------------------
# title = el titulo de la pestana; layout="wide" = usar todo el ancho de la pantalla
st.set_page_config(page_title="Observatorio Energía y Clima", layout="wide")

# El traductor automatico del navegador (Chrome, Edge) cambia el texto de la pagina mientras
# Streamlit la dibuja y la rompe con el error "removeChild ... no es hijo de este nodo".
# La pagina ya esta en espanol: se marca como "no traducir" (lang="es" y translate="no")
# st.html con unsafe_allow_javascript ejecuta el script en la misma pagina (sin iframe)
st.html("""<script>
  document.documentElement.setAttribute("lang", "es");
  document.documentElement.setAttribute("translate", "no");
  document.documentElement.classList.add("notranslate");
  if (!document.querySelector('meta[name="google"]')) {
    const m = document.createElement("meta"); m.name = "google"; m.content = "notranslate";
    document.head.appendChild(m);
  }
</script>""", unsafe_allow_javascript=True)


# @st.cache_data: lee los archivos UNA vez y los guarda en memoria.
# Sin esto, Streamlit los leeria otra vez con cada clic en un filtro
@st.cache_data
def leer_todo():
    return {
        "mensual": cargar("fact_mercado_mensual"),
        "horario": cargar("fact_mercado_horario"),
        "generacion": cargar("fact_generacion_mensual"),
        "ventas": ventas_con_nombres(),
    }


datos = leer_todo()
mensual = datos["mensual"].sort_values("mes")
# Los meses mas recientes aun no tienen ONI (NOAA lo publica despues):
# su fase queda como "Sin dato" para que no desaparezcan con el filtro
mensual["fase_enso"] = mensual["fase_enso"].fillna("Sin dato")

# --- Encabezado ------------------------------------------------------------
st.title("Observatorio Energía y Clima · EnerAndes")
st.caption("¿Nos vamos a apagar? Datos de XM, NOAA y EnerAndes, actualizados por GitHub Actions.")

# --- FILTROS, en la barra de la izquierda -----------------------------------
st.sidebar.header("Filtros")
# Filtro por FECHA: un rango de anos. min y max salen de los datos
anios = mensual["mes"].dt.year
desde, hasta = st.sidebar.slider("Años", int(anios.min()), int(anios.max()),
                                 (int(anios.min()), int(anios.max())))
# Filtro por FASE ENSO: El Nino, La Nina o Neutral. Por defecto, todas
opciones_fase = ["El Niño", "Neutral", "La Niña", "Sin dato"]
fases = st.sidebar.multiselect("Fase ENSO", opciones_fase, default=opciones_fase)
# Filtros del negocio (pregunta 5): municipio y segmento
ventas = datos["ventas"]
# placeholder = lo que dice el filtro cuando esta vacio (vacio = todos)
municipios = st.sidebar.multiselect("Municipio", sorted(ventas["municipio"].unique()), placeholder="Todos")
segmentos = st.sidebar.multiselect("Segmento", sorted(ventas["segmento"].unique()), placeholder="Todos")

# Se aplican los filtros de fecha y de fase a la tabla mensual
filtro = mensual[(anios >= desde) & (anios <= hasta) & mensual["fase_enso"].isin(fases)]

# --- KPIs: los numeros grandes de arriba ----------------------------------
ultimo = mensual.dropna(subset=["embalses_pct"]).iloc[-1]          # el ultimo mes con embalses
ultimo_oni = mensual.dropna(subset=["oni"]).iloc[-1]               # el ultimo mes con ONI
gen = datos["generacion"]
ultimo_gen = gen[gen["mes"] == gen["mes"].max()]
hidro = ultimo_gen.loc[ultimo_gen["tipo"] == "HIDRAULICA", "participacion_pct"].sum()

# st.columns(4): cuatro columnas, una para cada KPI
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Embalses ({ultimo['mes']:%Y-%m})", f"{ultimo['embalses_pct']:.1f} %")
k2.metric("Precio de bolsa (último mes)", f"{mensual['precio_bolsa_cop_kwh'].dropna().iloc[-1]:,.0f} COP/kWh")
k3.metric(f"ONI ({ultimo_oni['mes']:%Y-%m})", f"{ultimo_oni['oni']:+.2f}", ultimo_oni["fase_enso"])
k4.metric("Generación hidráulica", f"{hidro:.1f} %")

# --- Una PESTANA por pregunta ---------------------------------------------
p1, p2, p3, p4, p5, p6 = st.tabs(["1 · Riesgo hídrico", "2 · Clima → precio", "3 · Generación",
                                  "4 · Demanda", "5 · Impacto en el negocio", "6 · Pregunta propia"])

with p1:
    st.subheader("¿Cómo han evolucionado los embalses y en qué se parece 2026 a los Niños anteriores?")
    # Grafico de linea: el mes en el eje X y el % de los embalses en el eje Y
    # x_label y y_label: los nombres de los ejes
    st.line_chart(filtro, x="mes", y="embalses_pct", x_label="Mes", y_label="Embalses (%)")
    # Comparacion: el promedio de los embalses en cada episodio de El Nino
    episodios = {"El Niño 2015-2016": ("2015-09", "2016-04"),
                 "El Niño 2023-2024": ("2023-10", "2024-04"),
                 "2026 (actual)": ("2026-01", "2026-12")}
    tabla = []
    for nombre, (ini, fin) in episodios.items():
        # Las filas cuyo mes esta entre ini y fin
        tramo = mensual[(mensual["mes"] >= ini) & (mensual["mes"] <= fin + "-28")]
        tabla.append({"Episodio": nombre,
                      "Embalses promedio (%)": round(tramo["embalses_pct"].mean(), 1),
                      "Embalses mínimo (%)": round(tramo["embalses_pct"].min(), 1)})
    st.dataframe(tabla, hide_index=True)

with p2:
    st.subheader("¿Qué relación hay entre el ONI, los aportes hídricos y el precio de bolsa?")
    con_precio = filtro.dropna(subset=["precio_bolsa_cop_kwh"])
    c1, c2 = st.columns(2)
    c1.line_chart(con_precio, x="mes", y="oni", height=250, x_label="Mes", y_label="ONI")
    c2.line_chart(con_precio, x="mes", y="precio_bolsa_cop_kwh", height=250,
                  x_label="Mes", y_label="Precio de bolsa (COP/kWh)")
    st.line_chart(con_precio, x="mes", y="aportes_pct", height=200,
                  x_label="Mes", y_label="Aportes (% de lo normal)")
    # Con cuantos meses de rezago se nota cada causa en el precio
    con_datos = mensual.dropna(subset=["precio_bolsa_cop_kwh"]).reset_index(drop=True)
    oni = correlacion_por_rezago(con_datos, "oni", "precio_bolsa_cop_kwh")
    aportes = correlacion_por_rezago(con_datos, "aportes_pct", "precio_bolsa_cop_kwh")
    # Una tabla con las dos correlaciones, una columna por causa
    rezagos = oni.rename(columns={"correlacion": "ONI"}).merge(
        aportes.rename(columns={"correlacion": "Aportes"}), on="rezago_meses")
    st.bar_chart(rezagos, x="rezago_meses", y=["ONI", "Aportes"], stack=False, height=240,
                 x_label="Meses de rezago", y_label="Correlación con el precio")
    mejor = oni.loc[oni["correlacion"].idxmax()]
    meses = int(mejor["rezago_meses"])
    st.info(f"El ONI se nota en el precio con {meses} {'mes' if meses == 1 else 'meses'} de rezago "
            f"(correlación {mejor['correlacion']:.2f}). Los aportes pesan más y de inmediato: "
            f"correlación {aportes.loc[0, 'correlacion']:.2f} en el mismo mes (menos agua, precio más alto).")

with p3:
    st.subheader("¿De qué fuente viene la energía y cómo cambia en época seca?")
    # pivot: una columna por tipo de planta -> barras apiladas
    mezcla = gen.pivot_table(index="mes", columns="tipo", values="participacion_pct").reset_index()
    # El mes como texto ('2026-01'): asi sale una barra ancha por mes
    mezcla["mes"] = mezcla["mes"].dt.strftime("%Y-%m")
    st.bar_chart(mezcla, x="mes", y=[c for c in mezcla.columns if c != "mes"], height=320,
                 x_label="Mes", y_label="Participación (%)")
    st.caption("Participación de cada tipo de planta en la generación del mes (%).")

with p4:
    st.subheader("¿Cuáles son los patrones de demanda? ¿Cuál es la hora pico?")
    horario = datos["horario"]
    por_hora = demanda_por(horario, "hora")
    pico = por_hora.loc[por_hora["demanda_mwh"].idxmax()]
    st.metric("Hora pico", f"{int(pico['hora'])}:00", f"{pico['demanda_mwh']:,.0f} MWh en promedio")
    c1, c2 = st.columns(2)
    c1.bar_chart(por_hora, x="hora", y="demanda_mwh", height=260, x_label="Hora", y_label="Demanda (MWh)")
    por_dia = demanda_por(horario, "dia_semana").merge(
        horario[["dia_semana", "dia_nombre"]].drop_duplicates(), on="dia_semana")
    c2.bar_chart(por_dia, x="dia_nombre", y="demanda_mwh", height=260, sort=False,
                 x_label="Día", y_label="Demanda (MWh)")

with p5:
    st.subheader("¿Cuánto habría costado comprar en bolsa en lugar de por contrato?")
    # Filtros de anos, municipio y segmento (si no se elige ninguno, quedan todos)
    v = filtrar_ventas(ventas, desde, hasta, municipios, segmentos)
    costos = costos_de_compra(v, mensual)
    contrato = costos[costos["tipo_compra"] == "Contrato"]
    # Por mes: lo que costo por contrato frente a lo que habria costado en bolsa (millones)
    por_mes = contrato.groupby("mes_id", as_index=False)[["costo_contrato", "costo_bolsa"]].sum()
    # rename: nombres claros para la leyenda del grafico; / 1e6 = en millones
    por_mes = por_mes.rename(columns={"costo_contrato": "Por contrato", "costo_bolsa": "En bolsa"})
    por_mes[["Por contrato", "En bolsa"]] = (por_mes[["Por contrato", "En bolsa"]] / 1e6).round(0)
    por_mes["mes"] = por_mes["mes_id"].astype(str)
    st.bar_chart(por_mes, x="mes", y=["Por contrato", "En bolsa"], stack=False, height=300,
                 x_label="Mes", y_label="Millones de pesos")
    total = (contrato["costo_bolsa"] - contrato["costo_contrato"]).sum() / 1e6
    st.info(f"Comprar en bolsa la energía que se compró por contrato habría costado "
            f"{total:,.0f} millones de pesos {'más' if total > 0 else 'menos'}.")
    # El riesgo: la energia que SI se compro en bolsa, por municipio y segmento
    bolsa = costos[costos["tipo_compra"] == "Bolsa"]
    riesgo = (bolsa.groupby(["municipio", "segmento"], as_index=False)
              .agg(energia_bolsa_mwh=("energia_kwh", "sum"), sobrecosto=("sobrecosto", "sum")))
    riesgo["Energía en bolsa (MWh)"] = (riesgo["energia_bolsa_mwh"] / 1000).round(0)
    riesgo["Sobrecosto (millones)"] = (riesgo["sobrecosto"] / 1e6).round(1)
    riesgo = riesgo.rename(columns={"municipio": "Municipio", "segmento": "Segmento"})
    st.write("Dónde se concentra el riesgo: la energía comprada en bolsa y lo que costó de más frente al contrato.")
    st.dataframe(riesgo[["Municipio", "Segmento", "Energía en bolsa (MWh)", "Sobrecosto (millones)"]]
                 .sort_values("Sobrecosto (millones)", ascending=False), hide_index=True)

with p6:
    st.subheader("Pregunta propia: ¿cuánto le cuesta a EnerAndes la energía que compra en bolsa según la fase ENSO?")
    st.caption("Integra EnerAndes (energía comprada en bolsa), XM (precio de bolsa del mes) y NOAA (fase ENSO). "
               "Respeta los filtros de años, fase ENSO, municipio y segmento.")
    # Los costos de la pestana 5 (ya filtrados), solo en los meses de las fases elegidas
    meses_fase = mensual[mensual["fase_enso"].isin(fases)]
    por_fase = costo_bolsa_por_fase(costos, meses_fase)
    if por_fase.empty:
        st.warning("No hay ventas en bolsa con los filtros elegidos.")
    else:
        c1, c2 = st.columns(2)
        c1.bar_chart(por_fase, x="fase_enso", y="costo_medio_cop_kwh", height=280, sort=False,
                     x_label="Fase ENSO", y_label="Costo medio en bolsa (COP/kWh)")
        c2.bar_chart(por_fase, x="fase_enso", y="costo_mensual_millones", height=280, sort=False,
                     x_label="Fase ENSO", y_label="Costo mensual promedio (millones)")
        st.dataframe(por_fase.rename(columns={
            "fase_enso": "Fase ENSO", "meses": "Meses", "energia_bolsa_gwh": "Energía en bolsa (GWh)",
            "costo_mensual_millones": "Costo mensual (millones)", "costo_medio_cop_kwh": "Costo medio (COP/kWh)"}),
            hide_index=True)
        caro, barato = por_fase.iloc[0], por_fase.iloc[-1]
        if len(por_fase) > 1:
            st.info(f"Con {caro['fase_enso']} cada kWh comprado en bolsa costó {caro['costo_medio_cop_kwh']:,.0f} COP, "
                    f"{caro['costo_medio_cop_kwh'] / barato['costo_medio_cop_kwh']:.1f} veces lo que costó con "
                    f"{barato['fase_enso']} ({barato['costo_medio_cop_kwh']:,.0f} COP/kWh).")
