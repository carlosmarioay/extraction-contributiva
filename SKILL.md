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
- Formato obligatorio: `data-ia-duda` en la etiqueta de apertura del bloque, motivo corto en español (máx. ~200 caracteres).
```html
<p data-ia-duda="total ilegible, 3 vs 8">Total a pagar: $[ilegible]</p>
<td data-ia-duda="fecha borrosa, vence 2026-??-??">2026-??-??</td>
```
  - Motivos típicos: `numero ilegible`, `3 vs 8`, `fecha borrosa`, `sello tapa el monto`, `tabla cortada`.
  - Incluye siempre el contexto que permita ubicarlo (proveedor + N° factura / página + sección si aplica).
  - Un bloque con `data-ia-duda` **nunca** lleva `data-rev="ok"`: la marca `ok` solo la pone el humano al resolver la duda (al verificar, la duda se retira).
  - El CSS/JS de `assets/` ya sabe contar y resaltar estas dudas (`⚠️ duda IA`) y `convertir_md.py` las pasa al MD como `⚠️ [duda IA: motivo]`.

## Restricciones Críticas
- **Cero paráfrasis:** No resumas ni cambies la estructura de las oraciones. El texto debe ser el contenido exacto del paper original, solo que purificado de los saltos de línea y ruidos de maquetación del PDF.
- Devuelve el archivo HTML listo y guardado con su nombre correspondiente.

## What not to do / Qué no hacer
- **Do not invent a number. / No inventes ningún número:** un total ilegible o una fecha de vencimiento faltante se señala con su proveedor y número de factura, nunca se adivina. Owners pay from this / De esto pagan los dueños.
  - Aplica a montos, fechas, folios, RUT, porcentajes y números de página/tabla: transcríbelos literal. Si un dígito no se lee en el PDF, marca `[ilegible]` junto al contexto (ej: `proveedor + N° factura`) en vez de completar o redondear.
  - Ante la duda entre dos lecturas (ej: `3` vs `8`, `1` vs `7`), no elijas una: deja `[ilegible]` y conserva el resto exacto para revisión humana.
