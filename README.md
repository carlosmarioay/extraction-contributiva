# Extracción contributiva — Normativa DTE verificada por humanos

Este repo mantiene la **versión HTML fiel y literal** de la *Normativa de Cumplimiento de los Documentos Tributarios Electrónicos (v2.0)*, y su **verificación humana progresiva** contra el PDF original.

La primera extracción la generó una IA. Cada bloque del HTML se coteja a mano contra el PDF y se marca como revisado. El porcentaje global se calcula solo a partir de esas marcas.

> ⚠️ **Revisión humana: 0.06%** — 5 de 8386 bloques verificados. Ver la nota amarilla arriba del `.html` y el proceso en [`CONTRIBUTING.md`](./CONTRIBUTING.md).

## Contenido

| Archivo | Qué es |
|---|---|
| `Normativa ... Versión 2.0.pdf` | Fuente oficial. **No se edita.** |
| `Normativa ... Versión 2.0.html` | Extracción literal navegable + marcas de revisión (`data-rev="ok"`, `data-ia-duda`) y % automático por JS. Sin CSS/JS inline. |
| `assets/revision.css` | Estilo de páginas, banner, marcas verdes y dudas IA naranjas. |
| `assets/revision.js` | Conteo, modo revisión, editor y `window.recogerMarcas()` (incluye `duda`). |
| `revisar_app.py` | App de escritorio (opcional) para ver, corregir y marcar bloques con clic. |
| `convertir_md.py` | Genera `dist/*.md` (versión amigable para LLMs) desde el HTML, con `⚠️ [duda IA]` cuando aplica. |
| `EJEMPLO-CONTRIBUCION.md` | Ejemplo paso a paso de una contribución. |

## Cómo contribuir

La app es **opcional**: puedes hacer todo a mano editando el `.html` (ver formato en `CONTRIBUTING.md`). Con app:

1. `uv sync` una vez, luego `uv run python revisar_app.py`.
2. Coteja contra el PDF: clic para marcar lo correcto; **doble clic para corregir** un error y se marca solo.
3. `Guardar en archivo` y comitea. Un PR = una corrección. El % se recalcula solo.

Reglas: no se edita el PDF, se mantienen las palabras originales, sin paráfrasis.

## Release (HTML + MD + assets)

Al publicar un release, el workflow [`.github/workflows/release.yml`](./.github/workflows/release.yml) genera el `.md` con `convertir_md.py` y adjunta el `.html` + el `.md` + `assets/` al release (el HTML sin sus `assets/` pierde estilo y conteo).
