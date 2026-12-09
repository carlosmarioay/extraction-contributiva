---
name: Academic PDF Literal Extractor to HTML
description: Lee un PDF y vuelca su contenido exacto a HTML limpio y semántico sin parafrasear ni resumir. Guarda con el mismo nombre del original. Usa para extracción literal lista para renderizar.
---

# Academic PDF Literal Extractor to HTML

## Objetivo
Actuar como un motor de extracción de texto fiel y literal. Tu tarea es leer el archivo PDF de entrada y volcar su contenido exacto al formato HTML, **respetando 100% las palabras originales del autor**. Queda estrictamente prohibido parafrasear, resumir, alterar términos técnicos o cambiar la redacción original.

## Regla de Nomenclatura del Archivo
- **Nombre de salida obligatorio:** El archivo HTML resultante debe guardarse exactamente con el mismo nombre del PDF original, cambiando únicamente la extensión (ej: `documento.pdf` ➔ `documento.html`).

## Reglas de Limpieza de Ruido (Lo único que debes modificar)
1. **Eliminación de ruido estructural del PDF:**
   - Elimina números de página sueltos, encabezados repetitivos (ej. nombre de la revista arriba en cada hoja) y notas al pie de maquetación que no formen parte del contenido fluido.
   - Une las líneas de texto fragmentadas por los saltos de línea artificiales del PDF para formar párrafos de texto de corrido limpios.
   - **Líderes de puntos del índice (`.....`) son ruido:** en índices/tablas de contenido, los puntos que conectan el título con el número de página se eliminan siempre. Nunca se transcriben ni se cuentan como contenido.
2. **Preservación del texto:** Cada frase, párrafo y sección debe transcribirse **tal cual fue escrita en el original**.

## Pautas de Estructuración HTML
- Utiliza etiquetas semánticas básicas (`<h1>`, `<h2>`, `<p>`, `<ul>`, `<li>`).
- Las fórmulas matemáticas y tablas deben transcribirse limpiamente (puedes usar etiquetas `<code>` o mantener la estructura tabular original si es compleja, pero sin alterar los datos).
- **HTML limpio, sin CSS/JS inline:** el estilo y la lógica de revisión viven en `assets/revision.css` y `assets/revision.js`. El HTML solo los enlaza:
```html
<link rel="stylesheet" href="assets/revision.css">
<script src="assets/revision.js" defer></script>
```
  - No escribas `<style>` ni `<script>` dentro del HTML. No dupliques reglas ni funciones.
  - Mantén las marcas de revisión (`data-rev`, `data-fecha`, `data-ia-duda`) solo en los bloques de contenido (`p,h1,h2,h3,h4,li,td,th` dentro de `section.page`).

## Etiqueta de duda IA (controversia que exige revisión humana)
- Cuando dudes, **no adivines**: deja el texto con `[ilegible]` y marca el bloque con `data-ia-duda="motivo breve"`.
- Formato obligatorio: `data-ia-duda` en la etiqueta de apertura del bloque.
- **El motivo contiene SOLO las palabras en conflicto** (lo que dice tu lectura fresca y falta o difiere en el bloque), no el bloque entero. Convención: palabra suelta = la lectura fresca (`formalidad`, `impida`, `2.1.1`); `-palabra` = sobra en el bloque, hay que quitarla (`-los`, `-para`, `-la`).
```html
<p data-ia-duda="total ilegible, 3 vs 8">Total a pagar: $[ilegible]</p>
<td data-ia-duda="fecha borrosa, vence 2026-??-??">2026-??-??</td>
<h3 data-ia-duda="2.1.1">2.1 Sujetos Obligados</h3>
```
  - Motivos típicos: `numero ilegible`, `3 vs 8`, `fecha borrosa`, `sello tapa el monto`, `tabla cortada`.
  - Incluye siempre el contexto que permita ubicarlo (proveedor + N° factura / página + sección si aplica).
  - Un bloque con `data-ia-duda` **nunca** lleva `data-rev="ok"`: la marca `ok` solo la pone el humano al resolver la duda (al verificar, la duda se retira).
  - El CSS/JS de `assets/` ya sabe contar y resaltar estas dudas (`⚠️ duda IA`) y `convertir_md.py` las pasa al MD como `⚠️ [duda IA: motivo]`.

## Tablas densas de anexos (estructuras DTE/Eventos)
- **Encabezados verticales:** transcribe el encabezado rotado en horizontal, tal como se lee, sin reordenar letras (`Longitud /Precisión` conserva su espacio). Si no se lee con certeza: `[ilegible]` + `data-ia-duda="encabezado rotado ilegible"`.
- **Identificadores partidos por salto de línea:** une los fragmentos SIN espacio y conserva el camelCase (`identific acion.co digoGen eracion` → `identificacion.codigoGeneracion`). Nunca completes sílabas truncadas. Si la unión no es evidente: `data-ia-duda="identificador partido"`.
```html
<td><code>identificacion.codigoGeneracion</code></td>
```
- **Campo JSON siempre en `<code>`:** todo identificador de `Campo JSON` va en `<code>`, en todas las tablas sin excepción.
- **Varios párrafos por celda:** cada párrafo independiente se separa con `<br><br>`, en orden original. No los fusiones ni los conviertas en lista.
```html
<td>Se deberá ingresar valor 2 para los siguientes DTE...<br><br>Se deberá ingresar valor 4 para los siguientes DTE...</td>
```
- **Etiqueta: valor apilados:** cada par va en su línea con `<br>`, etiquetas literales (`Longitud: 2<br>Mínimo: 1<br>Máximo: 2`).
- **Listas de códigos:** mismo orden, mismos separadores y conjunciones (`FE, CCFE, NRE, NCE, NDE, CRE, DCLE, CLE, FEXE, FSEE y CDE`). No reordenes ni normalices.
- **Fila de agrupación ≠ fila de campo:** una fila sin N° ni Campo JSON (ej: `Identificación` / `Sección donde se detallan...`) es encabezado de grupo. Márcala con `data-ia-fila="agrupacion"` y nunca le asignes número.
- **Fila de continuación:** una fila sin N° con casi todo vacío salvo una celda (típico al cambiar de página) continúa la celda anterior. Usa `<td>` en todas las celdas (nunca `<th>`) y márcala con `data-ia-fila="continuacion"`.
- **Celda cortada entre páginas:** transcribe lo visible tal cual, aunque termine a mitad de frase o con coma colgada. No completes desde tu conocimiento; la continuación va en la fila siguiente.
- **Códigos de catálogo:** `CAT-001` no pasa a `CAT-1`. Exactos, sin renumerar ni inventar el catálogo asociado. Ilegible → `[ilegible]` + `data-ia-duda`.
- **Números en texto corrido:** cada cifra tal cual (`32 dígitos`, `4 guiones`, `36 posiciones`, `31 caracteres`, `15 dígitos`, `Pruebas 00`). No "corrijas" por coherencia; si la descripción contradice otra celda, deja ambos valores y añade `data-ia-duda="posible contradicción numérica"`.
- **Celdas vacías:** no se rellenan con valores inferidos de otras filas. Vacía = vacía.
- **Guion de fin de línea:** colapsa huecos de justificado a un espacio. Solo une palabras partidas por guion si el resultado es inequívoco; en duda: `data-ia-duda="guion de fin de línea"`. Un guion que es parte del término (`02-Transmisión`) se conserva.
- **Comillas:** mantén las del original (`" "` o `' '`), sin normalizar.

## Restricciones Críticas
- **Cero paráfrasis:** No resumas ni cambies la estructura de las oraciones. El texto debe ser el contenido exacto del paper original, solo que purificado de los saltos de línea y ruidos de maquetación del PDF.
- Devuelve el archivo HTML listo y guardado con su nombre correspondiente.

## What not to do / Qué no hacer
- **Do not invent a number. / No inventes ningún número:** un total ilegible o una fecha de vencimiento faltante se señala con su proveedor y número de factura, nunca se adivina. Owners pay from this / De esto pagan los dueños.
  - Aplica a montos, fechas, folios, RUT, porcentajes y números de página/tabla: transcríbelos literal. Si un dígito no se lee en el PDF, marca `[ilegible]` junto al contexto (ej: `proveedor + N° factura`) en vez de completar o redondear.
  - Ante la duda entre dos lecturas (ej: `3` vs `8`, `1` vs `7`), no elijas una: deja `[ilegible]` y conserva el resto exacto para revisión humana.
- **Do not fix typos. / No corrijas erratas del original:** si el PDF trae un error de ortografía, tilde o mayúscula (`otorgamiento`, `ESPECIFICACIONES TECNOLOGICAS` sin tilde), se transcribe tal cual. Corregir también es parafrasear; el humano lo coteja contra el PDF.
- **Do not normalize numbering. / No normalices numeración:** `1.2` y `1.2.` son distintos. Copia el punto final del numeral si está impreso, y hazlo igual en todo el documento. Lo mismo con `a)` / `b)` y `9.1.` del índice.
- **Read index numbers twice. / Todo número de página del índice se lee dos veces:** son dígitos únicos al final de una línea de puntos y se confunden fácil (caso real: `2.2 → 8` leído como `9`, `Vigencia → 35` leído como `36`). La segunda lectura es a mayor resolución. Si tu lectura difiere de una extracción previa, no la sobrescribas en silencio: deja el valor del PDF y marca `data-ia-duda="PDF dice 8, extracción previa decía 9"`.

## Protocolo de doble pasada con arbitraje OCR (re-verificación de páginas ya revisadas)
- **Cuándo:** para medir si una configuración nueva comete menos errores que el ground truth humano (`data-rev="ok"`). Se usa en re-pasadas (ej: págs. 1–14), nunca en la extracción inicial.
- **Regla de archivos temporales:** las pasadas A, B y el arbitraje viven fuera del repo (ej: `%TEMP%/ocr_skill_test/`). El `.html` del repo no se toca hasta que el humano revisa el reporte y lo decide. Nunca sobrescribas el HTML verificado desde un script.
- **Pasada A (ciega):** transcripción fresca a visión de la página, sin abrir el HTML actual ni la pasada anterior. Solo el PDF rasterizado a ≥200 DPI.
- **Pasada B (subagente ciego):** un subagente por página, con el mismo prompt que A, sin acceso a A ni al HTML. Prompt mínimo: *"Transcribe literal la página N del PDF adjunto/raster, sin parafrasear ni normalizar números, tildes o mayúsculas. Devuelve solo bloques de texto en orden."*
- **Comparación A vs B:** alineación por tokens (normaliza solo espacios; conserva tildes, mayúsculas, números y puntuación). **Ignora** diferencias solo de segmentación (`<br>` vs párrafo unido, `<p>` vs `<li>` con texto idéntico): no generan duda.
- **Si A = B:** candidato aceptado, sin `data-ia-duda`.
- **Si A ≠ B (discrepancia real):** tercer voto con OCR Python, solo como desempate, nunca como fuente de verdad:
  1. Rasteriza la página a 300 DPI con PyMuPDF y corre OCR español (`rapidocr_onnxruntime` o `tesseract` con `lang=spa` si está instalado).
  2. Calcula similitud token-level (difflib ratio) de A→OCR y B→OCR y repórtala en el informe diff.
  3. Marca el bloque temporal con `data-ia-duda` siguiendo la convención corta de esta skill (palabra suelta = lectura fresca, `-palabra` = sobra). El detalle largo (qué decía A, qué decía B, ratios OCR) va **solo al reporte**, nunca al motivo: el audio lee únicamente el texto del bloque.
- **Prohibido autocorregir desde OCR:** el OCR es ruidoso (confunde `rn/m`, `0/O`, tildes). Ante A≠B≠OCR, deja el texto de A, marca la duda y describe las tres lecturas en el reporte.
- **Unanimidad ≠ corrección en glifos:** si A y B solo difieren del GT (o entre sí) en comillas rectas/curly, tildes tenues o puntuación fina junto a líderes de puntos, no auto-aceptar: a 200 DPI ambas pasadas fallan igual (caso real: comillas págs. 9/13). Subir a 400 DPI y dejar `data-ia-duda` hasta ojo humano. El OCR Python no dirime glifos (los normaliza); solo puntos/palabras.
- **Evaluación contra ground truth:** alinea el candidato arbitrado con el bloque `data-rev="ok"` del HTML y cuenta: (a) dudas que habrían evitado un error real del HTML, (b) falsos positivos (duda donde el HTML estaba bien), (c) errores que A y B repiten igual. Solo se adopta la configuración nueva si (a) > (b) con (c) documentado.
