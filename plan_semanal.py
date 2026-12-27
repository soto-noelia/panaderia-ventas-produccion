# Plan semanal de producción · Panadería
# Calcula cuánto preparar de cada producto principal en los 7 días que siguen
# a la última fecha con ventas y lo guarda en un Excel con 3 hojas:
#   - Plan: para imprimir y pegar en la cocina
#   - Registro: para anotar cada noche lo preparado, lo que sobró y si se agotó
#   - Resumen semanal: se calcula solo a partir del Registro
# Regla: promedio de unidades por día abierto en el mismo mes y el mismo día
# de la semana (igual que el tablero), redondeado hacia arriba.

import math
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo


# 1) Configuración: lo que se puede cambiar sin tocar el resto del código.

# Carpeta "Proyecto Power BI" (dos niveles arriba de este script)
CARPETA_PROYECTO = Path(__file__).parent.parent

# Carpeta de datos (fuera del repo, por la licencia del dataset)
CARPETA_DATOS = CARPETA_PROYECTO / "panaderia"
CARPETA_VENTAS = CARPETA_DATOS / "ventas_mensuales"
ARCHIVO_FERIADOS = CARPETA_DATOS / "jours_feries_metropole.csv"

# Dónde se guardan los Excel generados
CARPETA_PLANES = CARPETA_DATOS / "planes"

# Cuántos productos entran en el plan
CANTIDAD_PRODUCTOS = 10

# Nombres de los días y meses; Python cuenta los días desde el lunes (0)
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
DIAS_LARGOS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# Colores del tablero (paleta "Horno")
MARRON = "6B4226"
CREMA = "FAF6EF"
DESTACADO = "F5E6C4"
A_COMPLETAR = "E6F1FB"


# 2) Leer las ventas: junta todos los archivos "ventas_AAAA-MM.csv" en una sola tabla.

# Solo archivos con ese nombre: una copia con otro nombre no se lee
archivos = sorted(CARPETA_VENTAS.glob("ventas_*.csv"))

# Se lee todo como texto, igual que en Power Query, y se juntan los archivos
ventas = pd.concat((pd.read_csv(a, dtype=str) for a in archivos), ignore_index=True)

# Fecha como fecha y cantidad como número ("1.0" se lee como 1)
ventas["fecha"] = pd.to_datetime(ventas["date"])
ventas["unidades"] = ventas["Quantity"].astype(float)


# 3) Quedarse con los productos principales: misma regla que la columna "Tipo de registro" y la tabla "Productos principales" de Power BI.

# Afuera: servicio (COUPE), códigos inválidos y códigos genéricos (DIVERS)
articulo = ventas["article"]
no_es_producto = articulo.isin(["COUPE", ".", "ARTICLE 295"]) | articulo.str.startswith("DIVERS")
productos = ventas[~no_es_producto].copy()

# Los 10 que más unidades vendieron en todo el período
principales = productos.groupby("article")["unidades"].sum().nlargest(CANTIDAD_PRODUCTOS).index
productos = productos[productos["article"].isin(principales)]


# 4) Definir la semana a planificar y sus feriados: "hoy" es el último día con ventas; se planifican los 7 días siguientes.

ultima_fecha = ventas["fecha"].max()
semana = pd.date_range(ultima_fecha + pd.Timedelta(days=1), periods=7)

# Feriados (si el archivo no está, el plan se arma igual, sin marcarlos)
if ARCHIVO_FERIADOS.exists():
    feriados = pd.read_csv(ARCHIVO_FERIADOS, dtype=str)
    feriados = dict(zip(pd.to_datetime(feriados["date"]), feriados["nom_jour_ferie"]))
else:
    feriados = {}
    print(f"Aviso: no encontré {ARCHIVO_FERIADOS.name}; el plan no marca feriados.")


# 5) Calcular el promedio por día abierto: equivale a la medida DAX "Unidades por día" (unidades ÷ días con ventas, por producto, mes y día de la semana).

productos["mes"] = productos["fecha"].dt.month
productos["dia_semana"] = productos["fecha"].dt.weekday

promedio = productos.groupby(["article", "mes", "dia_semana"]).agg(
    unidades=("unidades", "sum"), dias=("fecha", "nunique"))
promedio["por_dia"] = promedio["unidades"] / promedio["dias"]


# 6) Armar el plan: productos en filas y días en columnas. Feriado de lunes a viernes = preparar como un domingo; feriado en fin de semana = como ese día.

plan = pd.DataFrame(index=principales)
encabezados = []
dias_base = []

for fecha in semana:
    dia = fecha.weekday()
    es_feriado = fecha in feriados
    # Día de la semana cuyo promedio se usa (domingo si es feriado entre semana)
    dia_usado = 6 if (es_feriado and dia < 5) else dia

    columna = f"{DIAS[dia]} {fecha:%d/%m}"
    if es_feriado:
        columna += " · feriado"
    encabezados.append((columna, es_feriado))

    # Promedio redondeado hacia arriba: mejor que sobre una pieza a que falte
    plan[columna] = [math.ceil(promedio["por_dia"].get((p, fecha.month, dia_usado), 0))
                     for p in principales]

    # Cuántos días de historia hay detrás de cada columna (para el aviso)
    base = promedio.xs((fecha.month, dia_usado), level=["mes", "dia_semana"])["dias"]
    dias_base.append(int(base.max()) if len(base) else 0)


# 7) Control: mostrar el plan en la terminal para compararlo con el tablero.

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)
print(f"Archivos leídos: {len(archivos)} | Filas: {len(ventas)}")
print(f"Última fecha con ventas: {ultima_fecha.date()}")
print(plan)


# 8) Estilos: colores y bordes que se repiten en las 3 hojas.

linea = Side(style="thin", color="D9D2C7")
borde = Border(left=linea, right=linea, top=linea, bottom=linea)
encabezado_fuente = Font(bold=True, color="FFFFFF")
encabezado_relleno = PatternFill("solid", fgColor=MARRON)
destacado_relleno = PatternFill("solid", fgColor=DESTACADO)
completar_relleno = PatternFill("solid", fgColor=A_COMPLETAR)
centrado = Alignment(horizontal="center", vertical="center", wrap_text=True)


def poner_encabezado(hoja, fila, titulos):
    """Escribe una fila de encabezados con fondo marrón y letra blanca."""
    for col, titulo in enumerate(titulos, start=1):
        celda = hoja.cell(row=fila, column=col, value=titulo)
        celda.font = encabezado_fuente
        celda.fill = encabezado_relleno
        celda.alignment = centrado
        celda.border = borde


libro = Workbook()
mes_nombre = MESES[semana[0].month - 1]
inicio, fin = semana[0], semana[-1]


# 9) Hoja "Plan": cantidades a preparar, configurada para imprimir.

hoja = libro.active
hoja.title = "Plan"

# Título, unidad de medida y aviso sobre la base del cálculo
hoja["A1"] = f"Plan de producción · semana del {inicio:%d/%m/%Y} al {fin:%d/%m/%Y}"
hoja["A1"].font = Font(bold=True, size=16, color=MARRON)
hoja["A2"] = (f"Unidades a preparar (piezas). Promedio de lo vendido en {mes_nombre} "
              "el mismo día de la semana, redondeado hacia arriba.")
hoja["A3"] = (f"Base: {min(dias_base)} a {max(dias_base)} días de historia por columna. "
              "Sin margen de seguridad. Feriado entre semana: como un domingo.")
hoja["A3"].font = Font(italic=True, color="5C4D40")

# Encabezados: producto, los 7 días y el total de la semana
FILA_TITULOS = 5
poner_encabezado(hoja, FILA_TITULOS,
                 ["Producto"] + [c for c, _ in encabezados] + ["Total semana"])
for col, (_, es_feriado) in enumerate(encabezados, start=2):
    if es_feriado:
        hoja.cell(row=FILA_TITULOS, column=col).fill = PatternFill("solid", fgColor="D9A441")

# Una fila por producto; se resalta el día más fuerte de cada uno
for i, (producto, fila) in enumerate(plan.iterrows(), start=FILA_TITULOS + 1):
    hoja.cell(row=i, column=1, value=producto).border = borde
    maximo = fila.max()
    for col, valor in enumerate(fila, start=2):
        celda = hoja.cell(row=i, column=col, value=int(valor))
        celda.alignment = centrado
        celda.border = borde
        if valor == maximo:
            celda.fill = destacado_relleno
    total = hoja.cell(row=i, column=len(semana) + 2,
                      value=f"=SUM(B{i}:{get_column_letter(len(semana) + 1)}{i})")
    total.font = Font(bold=True)
    total.alignment = centrado
    total.border = borde

# Fila de totales por día
fila_total = FILA_TITULOS + len(plan) + 1
hoja.cell(row=fila_total, column=1, value="Total del día").font = Font(bold=True)
for col in range(2, len(semana) + 3):
    letra = get_column_letter(col)
    celda = hoja.cell(row=fila_total, column=col,
                      value=f"=SUM({letra}{FILA_TITULOS + 1}:{letra}{fila_total - 1})")
    celda.font = Font(bold=True)
    celda.alignment = centrado
    celda.border = borde
hoja.cell(row=fila_total, column=1).border = borde

hoja.cell(row=fila_total + 2, column=1,
          value="Resaltado: día más fuerte de cada producto.").font = Font(italic=True, color="5C4D40")

# Anchos de columna
hoja.column_dimensions["A"].width = 24
for col in range(2, len(semana) + 3):
    hoja.column_dimensions[get_column_letter(col)].width = 12
hoja.row_dimensions[FILA_TITULOS].height = 32

# Configuración de impresión: horizontal, 1 página de ancho, centrado
hoja.page_setup.orientation = "landscape"
hoja.page_setup.paperSize = hoja.PAPERSIZE_A4
hoja.page_setup.fitToWidth = 1
hoja.page_setup.fitToHeight = 0
hoja.sheet_properties.pageSetUpPr.fitToPage = True
hoja.print_options.horizontalCentered = True
hoja.print_area = f"A1:{get_column_letter(len(semana) + 2)}{fila_total + 2}"
hoja.print_title_rows = f"{FILA_TITULOS}:{FILA_TITULOS}"
hoja.oddFooter.center.text = "Panadería · Plan de producción · página &P de &N"


# 10) Hoja "Registro": se completa al cierre de cada día; una fila por día y producto, como tabla de Excel llamada "Registro".

registro = libro.create_sheet("Registro")
columnas_registro = ["Fecha", "Día", "Producto", "Plan", "Preparado", "Sobró", "¿Se agotó?"]
poner_encabezado(registro, 1, columnas_registro)

fila = 2
for fecha, (columna, _) in zip(semana, encabezados):
    for producto in principales:
        registro.cell(row=fila, column=1, value=fecha.to_pydatetime()).number_format = "dd/mm/yyyy"
        registro.cell(row=fila, column=2, value=DIAS_LARGOS[fecha.weekday()])
        registro.cell(row=fila, column=3, value=producto)
        registro.cell(row=fila, column=4, value=int(plan.loc[producto, columna]))
        # Columnas para completar a mano, en celeste
        for col in range(5, 8):
            registro.cell(row=fila, column=col).fill = completar_relleno
        fila += 1
ultima_fila = fila - 1

# Tabla de Excel con nombre: Power BI la puede encontrar por "Registro"
tabla = Table(displayName="Registro", ref=f"A1:G{ultima_fila}")
tabla.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
registro.add_table(tabla)

# Validaciones: números enteros desde 0 y lista Sí / No
numeros = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0",
                         showErrorMessage=True, errorTitle="Dato no válido",
                         error="Escribí un número entero, 0 o más.")
numeros.add(f"E2:F{ultima_fila}")
si_no = DataValidation(type="list", formula1='"Sí,No"', showErrorMessage=True,
                       errorTitle="Dato no válido", error="Elegí Sí o No.")
si_no.add(f"G2:G{ultima_fila}")
registro.add_data_validation(numeros)
registro.add_data_validation(si_no)

# Anchos y encabezado fijo al bajar
for letra, ancho in zip("ABCDEFG", [12, 11, 24, 8, 12, 9, 12]):
    registro.column_dimensions[letra].width = ancho
registro.freeze_panes = "A2"

# Impresión: vertical, 1 página de ancho, encabezado repetido (por si se anota en papel)
registro.page_setup.orientation = "portrait"
registro.page_setup.paperSize = registro.PAPERSIZE_A4
registro.page_setup.fitToWidth = 1
registro.page_setup.fitToHeight = 0
registro.sheet_properties.pageSetUpPr.fitToPage = True
registro.print_title_rows = "1:1"


# 11) Hoja "Resumen semanal": se calcula sola con fórmulas a partir del Registro.

resumen = libro.create_sheet("Resumen semanal")
resumen["A1"] = "Resumen semanal · se completa solo a medida que se llena el Registro"
resumen["A1"].font = Font(bold=True, size=13, color=MARRON)
poner_encabezado(resumen, 3, ["Producto", "Plan", "Preparado", "Sobró", "% sobrante", "Días agotado"])

# Rangos del Registro que usan las fórmulas
rango = lambda letra: f"Registro!${letra}$2:${letra}${ultima_fila}"

for i, producto in enumerate(principales, start=4):
    resumen.cell(row=i, column=1, value=producto)
    resumen.cell(row=i, column=2, value=f"=SUMIFS({rango('D')},{rango('C')},$A{i})")
    resumen.cell(row=i, column=3, value=f"=SUMIFS({rango('E')},{rango('C')},$A{i})")
    resumen.cell(row=i, column=4, value=f"=SUMIFS({rango('F')},{rango('C')},$A{i})")
    resumen.cell(row=i, column=5, value=f'=IF(C{i}=0,"",D{i}/C{i})').number_format = "0%"
    resumen.cell(row=i, column=6, value=f'=COUNTIFS({rango("C")},$A{i},{rango("G")},"Sí")')
    for col in range(1, 7):
        resumen.cell(row=i, column=col).border = borde
        if col > 1:
            resumen.cell(row=i, column=col).alignment = centrado

# Fila de totales
fila_total = 4 + len(principales)
resumen.cell(row=fila_total, column=1, value="Total").font = Font(bold=True)
for col, letra in zip(range(2, 5), "BCD"):
    resumen.cell(row=fila_total, column=col, value=f"=SUM({letra}4:{letra}{fila_total - 1})")
resumen.cell(row=fila_total, column=5,
             value=f'=IF(C{fila_total}=0,"",D{fila_total}/C{fila_total})').number_format = "0%"
for col in range(1, 7):
    celda = resumen.cell(row=fila_total, column=col)
    celda.font = Font(bold=True)
    celda.border = borde
    if col > 1:
        celda.alignment = centrado

# Alertas: sobrante mayor a 10% o 2 días agotado o más
resumen.conditional_formatting.add(f"E4:E{fila_total - 1}",
    CellIsRule(operator="greaterThan", formula=["0.1"], fill=destacado_relleno))
resumen.conditional_formatting.add(f"F4:F{fila_total - 1}",
    CellIsRule(operator="greaterThanOrEqual", formula=["2"], fill=destacado_relleno))
resumen.cell(row=fila_total + 2, column=1,
             value="Resaltado: sobró más del 10% (conviene bajar) o se agotó 2 días o más (conviene subir)."
             ).font = Font(italic=True, color="5C4D40")

for letra, ancho in zip("ABCDEF", [24, 10, 12, 10, 12, 13]):
    resumen.column_dimensions[letra].width = ancho


# 12) Guardar el Excel en la carpeta de planes.

CARPETA_PLANES.mkdir(exist_ok=True)
archivo_salida = CARPETA_PLANES / f"plan_{inicio:%Y-%m-%d}.xlsx"
libro.save(archivo_salida)
print(f"Excel guardado en: {archivo_salida}")