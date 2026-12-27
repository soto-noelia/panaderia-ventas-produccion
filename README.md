<img src="banner-panaderia.svg?v=1" alt="Cuánto vender, cuánto producir: ventas de una panadería" width="100%">

![Power BI](https://img.shields.io/badge/Power%20BI-dashboard-2F4F46) ![DAX](https://img.shields.io/badge/DAX-medidas-2F4F46) ![Power Query](https://img.shields.io/badge/Power%20Query-limpieza-2F4F46) ![Python](https://img.shields.io/badge/Python-automatización-2F4F46) ![estado](https://img.shields.io/badge/estado-en%20curso-4B5563) [![portfolio](https://img.shields.io/badge/ver%20en%20el-portfolio-8FA89B)](https://soto-noelia.github.io/)

Análisis de las ventas de una panadería francesa (2021–2022): cómo cambia la venta de los productos principales según el día de la semana, la época del año y los feriados, y cuánto convendría producir de cada uno.

![Resumen de ventas](img/resumen-de-ventas.png)

## `01` El problema

En una panadería, producir de más es tirar mercadería y producir de menos es perder ventas. La cantidad que conviene hornear no es la misma un martes de enero que un domingo de agosto, ni para todos los productos.

Armé este proyecto pensando en el trabajo de un puesto de análisis de datos, BI y automatización en una panadería: pasar de los tickets de venta a un tablero que sirva para decidir cuánto preparar, qué día y para qué hora.

## `02` La pregunta

**¿Cómo cambia la venta de los productos principales según el día de la semana, la época del año y los feriados, y cuánto convendría producir de cada uno?**

## `03` Hallazgos

- **Pocos productos explican casi toda la venta.** De 140 productos, los 10 principales son el 73% de las unidades. La traditional baguette sola es el 35%.
- **El domingo es el día fuerte.** Se vende un 53% más que en un día promedio. El martes es el día más flojo.
- **No todos los productos suben el domingo.** Las facturas (croissant, pain au chocolat, tartelette) duplican su venta. Los panes suben menos y el formule sandwich es el único que cae.
- **Julio y agosto más que duplican a un mes normal.** Agosto vende unas 1.010 unidades por día, contra unas 450 de un mes típico.
- **Los feriados que caen de lunes a viernes venden como un domingo o más** (entre 1,4 y 3,1 veces un día parecido). Los que caen en fin de semana no suman venta. La panadería solo cierra el 1 de enero.
- **Cada producto tiene su horario.** Las facturas se venden sobre todo entre las 8 y las 10, el sandwich al mediodía y los panes entre las 10 y las 12, con una segunda tanda a la tarde. Entre las 14 y las 15 casi no hay ventas.
- **Unidades e ingresos no cuentan la misma historia.** El formule sandwich es 8.º en unidades pero 2.º en ingresos.
- **Los precios subieron de 2021 a 2022** en todos los productos principales (por ejemplo, la baguette pasó de 0,90 a 0,97 €).

Todo esto describe lo que se **vendió**, no lo que se **pidió**: si un producto se agotaba, esa venta perdida no aparece en los datos.

## `04` Datos

- **Ventas:** *French Bakery Daily Sales*, de Matthieu Gimbert, en [Kaggle](https://www.kaggle.com/datasets/matthieugimbert/french-bakery-daily-sales). Una fila por producto y ticket, del 2 de enero de 2021 al 30 de septiembre de 2022.
- **Feriados:** *Jours fériés en France*, zona Métropole, [data.gouv.fr](https://www.data.gouv.fr/fr/datasets/jours-feries-en-france/). Licence Ouverte.
- 234.005 filas y 136.451 tickets. Comparé ambos números con los que informa Kaggle y coinciden.
- El CSV de ventas no está en este repositorio por su licencia: se descarga desde el enlace.

## `05` Cómo lo hice

1. **Control:** carga en Power Query, tipos de dato puestos a mano (el punto decimal se leía como separador de miles) y verificación de totales.
2. **Limpieza:** clasifiqué los registros en productos, servicios (COUPE, el corte del pan), códigos genéricos (DIVERS) y códigos inválidos, en lugar de borrarlos.
3. **Análisis:** venta por día de la semana, mes, feriado y hora, con medidas en DAX (índices contra un día normal, promedio por día abierto).
4. **Tablero:** un informe de 3 páginas con navegación propia, una página para cada uso:
   - **Resumen de ventas** (gerencia): ingresos, unidades, tickets y ticket promedio.
   - **Plan de producción** (producción): cuánto preparar cada día del mes elegido y para qué hora.
   - **Desempeño de productos** (comercial): peso de cada producto, dependencia del domingo, ingresos y precios.

   ![Plan de producción](img/plan-de-produccion.png)

   ![Desempeño de productos](img/desempeno-de-productos.png)
5. **Carga automática:** en una empresa las ventas llegan de a un archivo por mes. Para simularlo, partí el CSV de Kaggle en 21 archivos mensuales con [`partir_por_mes.py`](partir_por_mes.py) y conecté Power BI a la carpeta. Cuando llega un mes nuevo, alcanza con poner el archivo en la carpeta y tocar **Actualizar**: no hay que tocar Power Query. Lo probé sacando septiembre de 2022 (224.788 filas) y volviéndolo a poner (234.005).
6. **Plan semanal en Excel:** [`plan_semanal.py`](plan_semanal.py) lee las ventas y arma un Excel para la semana siguiente a la última venta, con 3 hojas:
   - **Plan:** unidades a preparar (piezas) de los 10 productos principales por día, redondeadas hacia arriba y con el día más fuerte resaltado. Viene configurada para imprimir en una hoja A4.
   - **Registro:** una fila por día y producto para anotar al cierre cuánto se preparó, cuánto sobró y si se agotó. Es una tabla de Excel con nombre, para que más adelante Power BI la pueda leer.
   - **Resumen semanal:** con fórmulas, muestra el % de sobrante y los días agotado de cada producto, y resalta lo que conviene subir o bajar.

   Usa la misma regla que el tablero (promedio por día abierto, mismo mes y día de la semana) y lo controlé contra la matriz de Plan de producción: los números coinciden.

   ![Plan semanal](img/plan-semanal.png)
7. **Revisión:** busqué el mejor argumento en contra de cada hallazgo y verifiqué los números con controles a mano.

## `06` Decisiones de análisis

- **Las anulaciones se dejan (venta neta).** Hay 1.295 filas con cantidad negativa (0,6% de las unidades): son correcciones que se cargan en el ticket siguiente.
- **Promedio por día abierto, no suma.** La panadería cierra los miércoles en enero y febrero; sumar castigaría a los días con menos aperturas.
- **Los 10 productos principales son una lista fija.** Si se recalculan con cada filtro, al elegir un mes cambia la lista y no se pueden comparar meses.
- **Qué entra en cada página:** Resumen de ventas incluye todas las ventas salvo los códigos inválidos (COUPE y DIVERS son ventas reales). Plan de producción y Desempeño de productos usan solo productos. Cada página lo aclara en una nota al pie.
- **La participación se calcula sobre el total de productos,** no solo sobre los 10 que muestra el gráfico. Si no, la baguette parecería casi la mitad de la venta (48%) cuando es un tercio (35%).
- **La tabla de ingresos muestra los 10 productos que más facturan,** no los 10 que más unidades venden. Así aparecen productos caros que venden pocas unidades, como el sandwich complet o el catering.
- **El filtro por mes del plan de producción está en una página aparte,** porque en Power BI ese filtro cambia todos los gráficos de la página y el resto del análisis tiene que mostrar todo el período.
- **Feriado contra día parecido:** comparo cada feriado con los días normales del mismo año, mes y día de la semana.

## `07` Limitaciones

- Venta no es demanda: lo que se agotó no aparece.
- No hay costos ni datos de lo que sobró, así que el plan de producción es un promedio de lo vendido, sin margen de seguridad. La hoja Registro del plan semanal es justamente para empezar a juntar esos datos.
- El plan semanal se basa en 4 o 5 días de historia por columna (el mismo mes y día de la semana del año anterior): es poca base.
- El Excel funciona en Excel de escritorio, Excel en la web y LibreOffice. Google Sheets lo abre, pero no conserva igual la tabla de Excel.
- No se sabe en qué ciudad está la panadería. El pico de julio y agosto encaja con una zona turística, pero no se puede confirmar.
- Solo 17 feriados con ventas en el período: el patrón de feriados es una tendencia, no una conclusión firme.
- Octubre a diciembre solo tienen datos de 2021.
- La hora de venta no es la hora de horneado.
- La carga desde carpeta suma todos los archivos que haya en ella: una copia o un archivo duplicado inflarían los números sin aviso.

## `08` Cómo usé IA

Usé Claude como revisor: le pedía que buscara errores, que verificara mis números por otro camino y que me diera el mejor argumento en contra de cada conclusión. También lo usé para tareas repetitivas del armado del tablero.

## `09` Herramientas

Power BI (Power Query y DAX) · Python (`pandas`, `openpyxl`, `csv`, `pathlib`) · Excel · Git y GitHub.

## `10` Próximos pasos

- **Filtro por nombre de archivo** en la carga desde carpeta de Power BI, para que solo lea archivos `ventas_AAAA-MM.csv` (el script del plan ya lo hace).
- **Seguimiento del plan:** guardar cada semana el Excel completo en una carpeta y sumar una página al tablero que lea los registros y muestre sobrantes y faltantes semana a semana.
- **Estimar cuándo se agota cada producto** a partir de la hora de la última venta en los tickets.
- **Resumen mensual con Claude:** que las conclusiones se escriban con los números de cada mes.
- **Alerta de caída de ventas** frente a la semana anterior.
