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

## Restricciones Críticas
- **Cero paráfrasis:** No resumas ni cambies la estructura de las oraciones. El texto debe ser el contenido exacto del paper original, solo que purificado de los saltos de línea y ruidos de maquetación del PDF.
- Devuelve el archivo HTML listo y guardado con su nombre correspondiente.
