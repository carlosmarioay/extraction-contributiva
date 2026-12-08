"""Bloques normativos: única definición de 'qué es un bloque' y operaciones.

Solo librería estándar. Lo usan revisar_app.py y convertir_md.py.
"""
import re

TAGS = ("p", "h1", "h2", "h3", "h4", "li", "td", "th")
TAG_RE = re.compile(r"<(" + "|".join(TAGS) + r")\b([^>]*)>", re.I)
DUDA_RE = re.compile(r"""data-ia-duda\s*=\s*"[^"]*\"""", re.I)
SEC_RE = re.compile(
    r'(<section\b[^>]*data-page="(?P<pag>\d+)"[^>]*>)(?P<cuerpo>.*?)(?=</section>|\Z)',
    re.I | re.S,
)
BANNER_RE = re.compile(r'(<div class="revision-humana"[^>]*>)(.*?)(</div>)', re.S)


def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def contar(texto):
    """Devuelve (total, verificados) contando bloques con data-rev="ok"."""
    cuerpos = "".join(m.group("cuerpo") for m in SEC_RE.finditer(texto))
    total = len(TAG_RE.findall(cuerpos))
    ver = len(re.findall(r"<(?:" + "|".join(TAGS) + r")\b[^>]*data-rev=\"ok\"", cuerpos, re.I))
    return total, ver


def contar_dudas(texto):
    """Devuelve cuántos bloques llevan data-ia-duda (controversia IA por revisar)."""
    cuerpos = "".join(m.group("cuerpo") for m in SEC_RE.finditer(texto))
    return len(DUDA_RE.findall(cuerpos))


def progreso(ver, total):
    pct = (ver / total * 100) if total else 0
    if pct < 1:
        return f"{pct:.2f}"
    if pct < 10:
        return f"{pct:.1f}"
    return str(round(pct))


def refrescar_banner(texto):
    total, ver = contar(texto)
    dudas = contar_dudas(texto)
    pend = total - ver
    txt = progreso(ver, total)

    def nuevo_banner(m):
        head = m.group(1)
        for k, v in (("revision", txt), ("total", total),
                     ("verificados", ver), ("pendientes", pend),
                     ("dudas", dudas)):
            if f'data-{k}=' in head:
                head = re.sub(rf'data-{k}="[^"]*"', f'data-{k}="{v}"', head)
            else:
                head = head.rstrip(">") + f' data-{k}="{v}">'
        dudas_txt = f"{dudas} dudas IA" if dudas else "sin dudas IA"
        cuerpo = (
            f'\n  <strong>⚠️ Revisión humana: <span class="revision-pct">{txt}%</span></strong>'
            f'<span class="revision-detalle"> — {ver} de {total} bloques verificados ({pend} pendientes).</span>'
            f' <span class="revision-dudas">{"⚠️ " + dudas_txt if dudas else dudas_txt}</span>'
            f'\n  <small class="revision-meta">Cálculo automático por JS contando [data-rev="ok"]. Sin marca = pendiente. [data-ia-duda] = controversia IA por revisar.</small>\n'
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


def _texto_propio(cuerpo, oe, tag, tope=200):
    """Texto del propio elemento (hasta su cierre), sin etiquetas."""
    cs, _ = cierre_correspondiente(cuerpo, oe, tag)
    frag = cuerpo[oe:cs] if cs is not None else cuerpo[oe:oe + tope]
    return _norm(re.sub(r"<[^>]+>", " ", frag))[:80]


def _sincronizar_duda(attrs, m):
    """Sincroniza data-ia-duda según lo que trae el DOM.

    La IA deja data-ia-duda="motivo" cuando duda; el humano al verificar
    (marcado=true) la resuelve y el atributo debe salir.
    Si la marca no trae la clave 'duda' (marcas viejas), no se toca.
    """
    if "duda" not in m:
        return attrs, False
    duda = (m.get("duda") or "").strip()
    # Verificado por humano = duda resuelta, manda.removeAttribute en el JS.
    if m.get("marcado"):
        duda = ""
    if duda:
        duda = duda.replace('"', "'")[:200]
        if 'data-ia-duda=' in attrs:
            nuevo = re.sub(r'data-ia-duda="[^"]*"', f'data-ia-duda="{duda}"', attrs)
        else:
            nuevo = attrs + f' data-ia-duda="{duda}"'
    else:
        nuevo = re.sub(r'\s*data-ia-duda="[^"]*"', "", attrs)
    return nuevo, (nuevo != attrs)


def aplicar(texto, marcas):
    """Una sola pasada: marca, desmarca y/o reemplaza el contenido editado.

    marcas: iterable de {pagina, indice, fecha, marcado, [editado, inner, viejo, duda]}.
    'duda' es el motivo de data-ia-duda que deja la IA (None = sin duda/resuelta).
    Los índices siguen el orden del DOM (= orden de aparición). Si una edición
    movió bloques, se reubica por huella de texto (viejo) y lo que no cuadra
    se omite en vez de marcar mal.
    Devuelve (texto_nuevo, aplicados, omitidos).
    """
    por_pag = {}
    for m in marcas:
        por_pag.setdefault(str(m["pagina"]), {})[m["indice"]] = m
    aplicados = omitidos = 0

    def parchear_sec(sec):
        nonlocal aplicados, omitidos
        obj = por_pag.get(sec.group("pag"))
        if not obj:
            return sec.group(0)
        cuerpo = sec.group("cuerpo")
        spans = [(t.start(), t.end(), t.group(1).lower(), t.group(2) or "")
                 for t in TAG_RE.finditer(cuerpo)]
        ops = []
        for i, m in obj.items():
            j = i if i < len(spans) else None
            if j is not None and m.get("viejo") and m.get("editado"):
                if m["viejo"] not in _texto_propio(cuerpo, spans[j][1], spans[j][2]):
                    j = next((k for k in range(max(0, i - 12), min(len(spans), i + 13))
                               if m["viejo"] in _texto_propio(cuerpo, spans[k][1], spans[k][2])), None)
            if j is None:
                omitidos += 1
                continue
            os_, oe, tag, attrs = spans[j]
            editado = m.get("editado") and m.get("inner") is not None
            if editado:
                cs, _ = cierre_correspondiente(cuerpo, oe, tag)
                if cs is None:
                    omitidos += 1
                    continue
                attrs, _duda_cambio = _sincronizar_duda(attrs, m)
                if cuerpo[oe:cs] == m["inner"] and "data-rev" in attrs and not _duda_cambio:
                    continue  # ya está igual: no tocar
                if "data-rev" not in attrs:
                    attrs += f' data-rev="ok" data-fecha="{m.get("fecha", "")}"'
                ops.append((os_, cs, f"<{tag}{attrs}>" + m["inner"], True))
            elif m.get("marcado"):
                if "data-rev" not in attrs:
                    attrs += f' data-rev="ok" data-fecha="{m.get("fecha", "")}"'
                elif m.get("fecha") and f'data-fecha="{m.get("fecha")}"' not in attrs:
                    attrs = re.sub(r'data-fecha="[^"]*"',
                                    f'data-fecha="{m.get("fecha")}"', attrs)
                attrs, _ = _sincronizar_duda(attrs, m)
                if f"<{tag}{attrs}>" == cuerpo[os_:oe]:
                    continue  # apertura idéntica: nada que parchear
                ops.append((os_, oe, f"<{tag}{attrs}>", False))
            else:
                nuevo_attrs = re.sub(r'\s*data-(?:rev|fecha)="[^"]*"', "", attrs)
                nuevo_attrs, _ = _sincronizar_duda(nuevo_attrs, {**m, "marcado": False} if "duda" in m else {})
                # Al desmarcar se conservan las dudas IA pendientes.
                if "duda" in m and m.get("duda"):
                    duda_txt = str(m.get("duda")).replace('"', "'")[:200]
                    if "data-ia-duda" not in nuevo_attrs:
                        nuevo_attrs += f' data-ia-duda="{duda_txt}"'
                if nuevo_attrs != attrs:
                    ops.append((os_, oe, f"<{tag}{nuevo_attrs}>", False))
                else:
                    continue
            aplicados += 1
        for os_, fin, nuevo_ini, _edit in sorted(ops, reverse=True):
            cuerpo = cuerpo[:os_] + nuevo_ini + cuerpo[fin:]
        return sec.group(1) + cuerpo

    return SEC_RE.sub(parchear_sec, texto), aplicados, omitidos
