# extraction-contributiva

Skill para extracción literal de PDF a HTML, sin parafrasear.

Foco del repo: `Normativa de Cumplimiento de los Documentos Tributarios Electrónicos_Versión 2.0.pdf` → `.html` con el mismo nombre.

> El `.html` actual es la primera versión generada con IA. Si ves un fallo, corrige directo ese fragmento del HTML.

> ⚠️ **Revisión humana** — ver nota amarilla arriba del `.html`. Se calcula solo con JS contando `data-rev="ok"` (4/8386 bloques). Ver `CONTRIBUTING.md`.

## Uso

1. Activa la skill (`SKILL.md`).
2. Indica el PDF.
3. Se genera el `.html` con el mismo nombre.

Ver reglas en [`SKILL.md`](./SKILL.md).

## Release (HTML + MD)

El `.md` amigable para LLMs se genera automáticamente al publicar un release: `python convertir_md.py` produce `dist/*.md` y el workflow [`.github/workflows/release.yml`](./.github/workflows/release.yml) adjunta el `.html` y el `.md` al release. Para probar sin publicar: pestaña Actions → `Adjuntar HTML y MD al release` → `Run workflow`.
