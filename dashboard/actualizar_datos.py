"""
Copia a dashboard/datos_oro/ las tablas de la capa oro que usa el dashboard.

data/gold/ no se sube a GitHub, pero Streamlit Community Cloud solo ve lo que esta
en el repositorio. Esta copia (unos 450 KB) es la que usa el dashboard publicado.

Uso (desde la raiz, despues de exportar la capa oro):
    python -m src.exportar_oro
    python dashboard/actualizar_datos.py
    git add dashboard/datos_oro && git commit -m "data: actualizar datos del dashboard publicado"
"""
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "data" / "gold"
DESTINO = Path(__file__).resolve().parent / "datos_oro"
# La misma lista de dashboard/datos.py (se repite para no importar pandas aqui)
TABLAS = ["fact_mercado_mensual", "fact_mercado_horario", "fact_generacion_mensual",
          "fact_ventas_mensual", "dim_municipio", "dim_segmento"]

DESTINO.mkdir(exist_ok=True)
for tabla in TABLAS:
    archivo = ORIGEN / f"{tabla}.parquet"
    if not archivo.exists():
        raise SystemExit(f"Falta {archivo}. Ejecute antes: python -m src.exportar_oro")
    shutil.copy2(archivo, DESTINO / archivo.name)
    print(f"copiado: {archivo.name} ({archivo.stat().st_size / 1024:.0f} KB)")
