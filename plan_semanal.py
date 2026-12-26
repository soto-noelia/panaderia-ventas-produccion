# Plan semanal de producción · Panadería
# Calcula cuánto preparar de cada producto principal en los 7 días que siguen
# a la última fecha con ventas. Regla: promedio de unidades por día abierto
# en el mismo mes y el mismo día de la semana (igual que el tablero).


from pathlib import Path
import pandas as pd


# 1) Configuración

# Carpeta "Proyecto Power BI" (dos niveles arriba de este script)
CARPETA_PROYECTO = Path(__file__).parent.parent

# Carpeta con los archivos mensuales de ventas (fuera del repo, por la licencia)
CARPETA_VENTAS = CARPETA_PROYECTO / "panaderia" / "ventas_mensuales"

# Cuántos productos entran en el plan
CANTIDAD_PRODUCTOS = 10

# Abreviaturas de los días; Python cuenta desde el lunes (0) hasta el domingo (6)
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


# 2) Leer las ventas: Junta todos los archivos "ventas_AAAA-MM.csv" en una sola tabla.

# Solo archivos con ese nombre: una copia con otro nombre no se lee
archivos = sorted(CARPETA_VENTAS.glob("ventas_*.csv"))

# Se lee todo como texto, igual que en Power Query, y se juntan los archivos
ventas = pd.concat((pd.read_csv(a, dtype=str) for a in archivos), ignore_index=True)

# Fecha como fecha y cantidad como número ("1.0" se lee como 1)
ventas["fecha"] = pd.to_datetime(ventas["date"])
ventas["unidades"] = ventas["Quantity"].astype(float)


# 3) Quedarse con los productos principales: Misma regla que la columna "Tipo de registro" y la tabla "Productos principales" de Power BI.

# Afuera: servicio (COUPE), códigos inválidos y códigos genéricos (DIVERS)
articulo = ventas["article"]
no_es_producto = articulo.isin(["COUPE", ".", "ARTICLE 295"]) | articulo.str.startswith("DIVERS")
productos = ventas[~no_es_producto].copy()

# Los 10 que más unidades vendieron en todo el período
principales = productos.groupby("article")["unidades"].sum().nlargest(CANTIDAD_PRODUCTOS).index
productos = productos[productos["article"].isin(principales)]


# 4) Definir la semana a planificar:"Hoy" es el último día con ventas; se planifican los 7 días siguientes.


ultima_fecha = ventas["fecha"].max()
semana = pd.date_range(ultima_fecha + pd.Timedelta(days=1), periods=7)


# 5) Calcular el promedio por día abierto: "Unidades por día": unidades ÷ días con ventas, por producto, mes y día de la semana.

productos["mes"] = productos["fecha"].dt.month
productos["dia_semana"] = productos["fecha"].dt.weekday

promedio = productos.groupby(["article", "mes", "dia_semana"]).agg(
    unidades=("unidades", "sum"), dias=("fecha", "nunique"))
promedio["por_dia"] = promedio["unidades"] / promedio["dias"]



# 6) Armar el plan: productos en filas, días de la semana en columnas

plan = pd.DataFrame(index=principales)
for fecha in semana:
    columna = f"{DIAS[fecha.weekday()]} {fecha.day}"
    # Promedio de ese producto en ese mes y ese día de la semana (0 si no hay datos)
    plan[columna] = [promedio["por_dia"].get((p, fecha.month, fecha.weekday()), 0)
                     for p in principales]


# 7) Control: mostrar el resultado para compararlo con el tablero

print(f"Archivos leídos: {len(archivos)} | Filas: {len(ventas)}")
print(f"Última fecha con ventas: {ultima_fecha.date()}")
print(plan.round(2))