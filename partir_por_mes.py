import csv
from pathlib import Path

carpeta = Path(__file__).parent
origen = carpeta / "Bakery sales.csv"
destino = carpeta / "ventas_mensuales"
destino.mkdir(exist_ok=True)

with open(origen, encoding="utf-8-sig", newline="") as f:
    lector = csv.reader(f)
    encabezado = next(lector)
    col_fecha = encabezado.index("date")

    filas_por_mes = {}
    for fila in lector:
        mes = fila[col_fecha][:7]
        filas_por_mes.setdefault(mes, []).append(fila)

total = 0
for mes, filas in sorted(filas_por_mes.items()):
    archivo = destino / f"ventas_{mes}.csv"
    with open(archivo, "w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(encabezado)
        escritor.writerows(filas)
    total += len(filas)
    print(f"{archivo.name}: {len(filas)} filas")

print(f"Archivos: {len(filas_por_mes)} | Filas en total: {total}")
