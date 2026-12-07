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

En cada PR solo tienes que:

1. Abrir el HTML, poner la fecha en la `🛠️ Herramienta de revisión`, activar `Modo revisión` y marcar los checks. El botón `Copiar datos para PR` te da la lista + el HTML con `data-rev="ok"` para pegar.
2. El JS recalcula el global al cargar. No edites el % a mano.
3. Cuando llegue a `100%`, cambiar `⚠️` por `✅` en el bloque global.

No uses esos bloques para contenido normativo, solo para el estado.
