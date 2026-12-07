"""Bloques normativos: única definición de 'qué es un bloque' y operaciones.

Solo librería estándar. Lo usan revisar_app.py y convertir_md.py.
"""
import re

TAGS = ("p", "h1", "h2", "h3", "h4", "li", "td", "th")
TAG_RE = re.compile(r"<(" + "|".join(TAGS) + r")\b([^>]*)>", re.I)
SEC_RE = re.compile(
    r'(<section\b[^>]*data-page="(?P<pag>\d+)"[^>]*>)(?P<cuerpo>.*?)(?=</section>|\Z)',
    re.I | re.S,
)
BANNER_RE = re.compile(r'(<div class="revision-humana"[^>]*>)(.*?)(</div>)', re.S)

ROOT_HTML = None  # lo fija la app que corresponda


def contar(texto):
    """Devuelve (total, verificados) contando bloques con data-rev="ok"."""
    cuerpos = "".join(m.group("cuerpo") for m in SEC_RE.finditer(texto))
    total = len(TAG_RE.findall(cuerpos))
    ver = len(re.findall(r"<(?:" + "|".join(TAGS) + r")\b[^>]*data-rev=\"ok\"", cuerpos, re.I))
    return total, ver


def progreso(ver, total):
    pct = (ver / total * 100) if total else 0
    if pct < 1:
        return f"{pct:.2f}"
    if pct < 10:
        return f"{pct:.1f}"
    return str(round(pct))


def refrescar_banner(texto):
    total, ver = contar(texto)
    pend = total - ver
    txt = progreso(ver, total)

    def nuevo_banner(m):
        head = m.group(1)
        for k, v in (("revision", txt), ("total", total),
                     ("verificados", ver), ("pendientes", pend)):
            head = re.sub(rf'data-{k}="[^"]*"', f'data-{k}="{v}"', head)
        cuerpo = (
            f'\n  <strong>⚠️ Revisión humana: <span class="revision-pct">{txt}%</span></strong>'
            f'<span class="revision-detalle"> — {ver} de {total} bloques verificados ({pend} pendientes).</span>'
            f'\n  <small class="revision-meta">Cálculo automático por JS contando [data-rev="ok"]. Sin marca = pendiente.</small>\n'
        )
        return head + cuerpo + m.group(3)

    return BANNER_RE.sub(nuevo_banner, texto, count=1), ver, total


def cierre_correspondiente(cuerpo, pos, tag):
    tok = re.compile(r"</?" + tag + r"\b[^>]*>", re.I)
    depth = 1
    for m in tok.finditer(cuerpo, pos):
        depth += -1 if m.group(0).startswith("</") else 1
        if depth == 0:
            return m.start(), m.end()
    return None, None


def aplicar(texto, marcas):
    """Una sola pasada: marca (data-rev) y/o reemplaza el contenido editado.

    marcas: iterable de {pagina, indice, fecha, [editado, inner]}.
    Los índices siguen el orden del DOM (= orden de aparición).
    """
    por_pag = {}
    for m in marcas:
        por_pag.setdefault(str(m["pagina"]), {})[m["indice"]] = m

    def parchear_sec(sec):
        obj = por_pag.get(sec.group("pag"))
        if not obj:
            return sec.group(0)
        cuerpo = sec.group("cuerpo")
        for i, t in reversed(list(enumerate(TAG_RE.finditer(cuerpo)))):
            m = obj.get(i)
            if not m:
                continue
            tag, attrs = t.group(1).lower(), t.group(2) or ""
            if "data-rev" not in attrs:
                attrs += f' data-rev="ok" data-fecha="{m.get("fecha", "")}"'
            fin, inner = t.end(), ""
            if m.get("editado") and m.get("inner") is not None:
                cs, _ = cierre_correspondiente(cuerpo, fin, tag)
                if cs is None:
                    continue
                fin, inner = cs, m["inner"]
            cuerpo = cuerpo[:t.start()] + f"<{tag}{attrs}>" + inner + cuerpo[fin:]
        return sec.group(1) + cuerpo

    return SEC_RE.sub(parchear_sec, texto)
