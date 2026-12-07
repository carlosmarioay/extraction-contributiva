# Ejemplo de contribución (paso a paso)

Este es un PR ficticio para copiar el formato. No cambia la normativa, solo muestra qué tocar.

## Situación

Detectas en la página 2 que el HTML dice:

```html
<tr><td>2.1</td><td>Sujetos</td><td>8</td></tr>
```

Pero en el PDF (página 8) dice `Sujetos obligados`. Es un error de extracción.

## Qué cambias (solo el `.html`, nunca el PDF)

Opción rápida (recomendada): abre el `.html` en el navegador, pon la fecha en la `🛠️ Herramienta de revisión`, pulsa `Activar modo revisión`, marca los checks de los bloques que cotejaste y pulsa `Copiar datos para PR`. Te genera la lista + el HTML con `data-rev` listo para pegar.

Manual: corrige solo el texto exacto del PDF y marca cada bloque:

Antes:

```html
<section class="page" data-page="2" aria-label="Página 2">
<h1>ÍNDICE</h1>
<table>
<tbody>
<tr><td>2.1</td><td>Sujetos</td><td>8</td></tr>
```

Después:

```html
<section class="page" data-page="2" aria-label="Página 2">
<h1 data-rev="ok" data-fecha="2026-12-07">ÍNDICE</h1>
<table>
<tbody>
<tr data-rev="ok" data-fecha="2026-12-07"><td>2.1</td><td>Sujetos obligados</td><td>8</td></tr>
```

Notas:
- Corrige solo el texto exacto del PDF (`Sujetos` → `Sujetos obligados`).
- Marca con `data-rev="ok" data-fecha="AAAA-MM-DD"` cada bloque que cotejaste (`h1`, `tr`).
- No agregues bloques por página. El `%` global se recalcula solo por JS al cargar.
- Un PR = una corrección.

## Descripción sugerida del PR

```
Corrige "Sujetos" → "Sujetos obligados" (p.2, contra PDF p.8)

- Marca h1 + 1 fila con data-rev="ok"
- Verificado contra PDF, sin paráfrasis
```

## Qué NO hacer

- No editar el `.pdf`.
- No parafrasear ni resumir.
- No tocar `.playwright-mcp/` ni logs locales (ya están en `.gitignore`).
- No agregar estilos nuevos para contenido normativo, solo `data-rev`.
