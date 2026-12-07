# Cómo contribuir

La primera versión del HTML se hizo con IA. Si ves un error de extracción, corrige ese fragmento del `.html` y abre un PR.

- No se edita el PDF.
- Mantén las palabras originales.
- Un PR por corrección.
- Ver ejemplo completo en [`EJEMPLO-CONTRIBUCION.md`](./EJEMPLO-CONTRIBUCION.md).

## Nota de revisión humana (después de cada PR)

Solo 2 niveles, con CSS distinto y **no son parte del PDF**. El % **se calcula solo con JS**: cuenta bloques con `data-rev="ok"` vs total (`p,h1,h2,h3,h4,li,td,th` dentro de `.page`). Los sin marca = pendientes.

1. Bloque global `.revision-humana` arriba del todo (amarillo). El JS sobrescribe `.revision-pct`, `.revision-detalle` y `data-*`:
```html
<div class="revision-humana" role="note" aria-label="Estado de revisión humana" data-revision="0.05" data-total="8386" data-verificados="4" data-pendientes="8382" data-fecha="2026-12-07">
  <strong>⚠️ Revisión humana: <span class="revision-pct">0.05%</span></strong><span class="revision-detalle"> — 4 de 8386 bloques verificados (8382 pendientes).</span>
  <small class="revision-meta">Última actualización: 2026-12-07 · Cálculo automático por JS contando [data-rev="ok"]. Sin marca = pendiente.</small>
</div>
```

2. Marca por línea/bloque: añade `data-rev="ok" data-fecha="..."` al `p`, `h1`, `h2`, `li`, `td/th` que ya cotejaste. No cambia el texto, solo agrega borde verde + etiqueta `✓ verificado` vía CSS `::after`:
```html
<p data-rev="ok" data-fecha="2026-12-07">MINISTERIO DE HACIENDA</p>
```

3. Si encontraste un **error**: corrige el texto exacto según el PDF y luego márcalo con `data-rev` como cualquier bloque revisado:
```html
<tr data-rev="ok" data-fecha="2026-12-07"><td>2.1</td><td>Sujetos obligados</td><td>8</td></tr>
```

En cada PR solo tienes que (con o sin herramienta):

1. Marcar lo cotejado: con la app (`python revisar_app.py`) o a mano (ver abajo). Se pinta verde y el % se recalcula solo.
2. Comitear.

## Cómo usar la herramienta (`revisar_app.py`) — opcional

La herramienta es **opcional**: facilita marcar y guardar, pero **no es necesario usarla**. Puedes editar a mano respetando este formato para que el conteo salga bien:

- Agrega `data-rev="ok" data-fecha="AAAA-MM-DD"` en la etiqueta de apertura del bloque (`<p>`, `<h1>`, `<td>`, etc.), sin tocar el texto:
```html
<p data-rev="ok" data-fecha="2026-12-07">MINISTERIO DE HACIENDA</p>
```
- No toques el banner `.revision-humana` ni el `%`: el JS los recalcula solo al cargar contando los `data-rev="ok"`.
- Sin marca = pendiente. No inventes atributos ni cambies el orden de las etiquetas.

Si la usas, es un wrapper de escritorio con el documento renderizado (PySide6 + Chromium embebido). Sin navegador externo, sin servidor, sin sandbox: ves el HTML tal cual, marcas con clic y guarda directo al archivo.

### Opción A — con uv (recomendada, ambiente reproducible)

Una sola vez:

```sh
uv sync
```

Cada vez:

```sh
uv run python revisar_app.py
```

### Opción B — con tu Python (sin uv)

```sh
pip install PySide6
python revisar_app.py
```

### Uso (igual en ambas opciones)

1. Pon la `Fecha` y pulsa `Activar modo revisión`.
2. Haz clic en cada bloque correcto (se pinta verde). Si tiene un **error**, haz **doble clic**, corrige el texto según el PDF y guarda: se marca solo como revisado.
3. Pulsa `Guardar en archivo`. Parchea el `.html` en disco (correcciones + `data-rev="ok" data-fecha="..."`, sin reformatear) y recarga la vista.
4. Revisa con `git diff` (deben salir solo tus líneas) y comitea.

Notas:
- No edites el `%` a mano, lo recalcula el JS al cargar.
- Cuando llegue a `100%`, cambia `⚠️` por `✅` en el bloque global.

No uses esos bloques para contenido normativo, solo para el estado.
