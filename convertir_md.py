"""Convierte el HTML normativo a Markdown amigable para LLMs.

Uso:
    python convertir_md.py [archivo.html ...]

Sin argumentos convierte todos los *.html de la carpeta (salvo el
propio entorno). Genera dist/<nombre>.md con solo el contenido
normativo: sin barras de revisión, sin herramienta, sin scripts.
Solo librería estándar.
"""
import html as ihtml
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

TAG_RE = re.compile(r"<(p|h1|h2|h3|h4|li|td|th)\b([^>]*)>", re.I)
SEC_RE = re.compile(
    r'(<section\b[^>]*data-page="(?P<pag>\d+)"[^>]*>)(?P<cuerpo>.*?)(?=</section>|<section\b[^>]*data-page="\d+"|\Z)',
    re.I | re.S,
)


def contar(texto):
    cuerpos = "".join(m.group("cuerpo") for m in SEC_RE.finditer(texto))
    total = len(TAG_RE.findall(cuerpos))
    ver = len(re.findall(r'<(?:p|h1|h2|h3|h4|li|td|th)\b[^>]*data-rev="ok"', cuerpos, re.I))
    return total, ver


class Aplanador(HTMLParser):
    """Aplana HTML de una celda/bloque a texto (br -> salto, resto se ignora)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes = []

    def handle_starttag(self, tag, attrs):
        if tag == "br":
            self.partes.append("\n")

    def handle_data(self, data):
        self.partes.append(data)

    def texto(self):
        t = "".join(self.partes)
        t = t.replace("\xa0", " ")
        return re.sub(r"[ \t]+", " ", t).strip()


def plano(fragmento):
    p = Aplanador()
    p.feed(fragmento)
    return p.texto()


class Documento(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bloques = []          # ("h"|"p"|"li"|"tabla", ...)
        self._pila = []
        self._tabla = None        # lista de filas
        self._fila = None
        self._celda = None        # [tag, partes]
        self._omitir = 0          # dentro de script/style
        self._pagina = None

    # ---------- utilidades ----------
    def _clase(self, attrs):
        for k, v in attrs:
            if k == "class":
                return v or ""
        return ""

    def _dentro_tabla(self):
        return self._tabla is not None

    # ---------- parseo ----------
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._omitir += 1
            return
        if self._omitir:
            return
        d = dict(attrs)
        if tag == "section" and "page" in (d.get("class", "")):
            m = re.search(r'data-page="(\d+)"', self.get_starttag_text())
            self._pagina = m.group(1) if m else "?"
            self.bloques.append(("pagina", self._pagina))
            return
        if self._pagina is None:
            return  # fuera de contenido normativo
        cls = self._clase(attrs)
        if "revision-humana" in cls or "herramienta-revision" in cls or "chk-rev" in cls:
            self._pila.append(("ignorar",))
            return
        if tag == "table":
            self._tabla = []
            return
        if tag == "tr" and self._tabla is not None:
            self._fila = []
            return
        if tag in ("td", "th") and self._fila is not None:
            self._celda = [tag, []]
            return
        if tag == "br":
            self._texto("\n")
            return
        if tag in ("h1", "h2", "h3", "h4", "p", "li"):
            self._pila.append((tag, []))
            return
        # inline (code, strong, span...): se conserva su texto
        self._pila.append(("inline", []))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._omitir = max(0, self._omitir - 1)
            return
        if self._omitir:
            return
        if tag == "section":
            self._pagina = None
            return
        if tag == "table" and self._tabla is not None:
            self.bloques.append(("tabla", self._tabla))
            self._tabla = None
            return
        if tag == "tr" and self._fila is not None:
            self._tabla.append(self._fila)
            self._fila = None
            return
        if tag in ("td", "th") and self._celda is not None:
            t, partes = self._celda
            self._fila.append((t, self._limpia("".join(partes))))
            self._celda = None
            return
        if not self._pila:
            return
        top = self._pila.pop()
        if top[0] == "ignorar":
            return
        if top[0] == "inline":
            self._texto("".join(top[1]))
            return
        if top[0] in ("h1", "h2", "h3", "h4", "p", "li"):
            txt = self._limpia("".join(top[1]))
            if txt:
                self.bloques.append((top[0], txt))

    def handle_data(self, data):
        if self._omitir or self._pagina is None:
            return
        self._texto(data)

    def _texto(self, s):
        if self._celda is not None:
            self._celda[1].append(s)
        elif self._pila:
            self._pila[-1][1].append(s)

    @staticmethod
    def _limpia(s):
        s = s.replace("\xa0", " ")
        s = re.sub(r"[ \t]*\n[ \t]*", "\n", s)
        return re.sub(r"[ \t]{2,}", " ", s).strip(" \t")

    # ---------- markdown ----------
    def markdown(self, titulo, ver, total):
        pend = total - ver
        pct = (ver / total * 100) if total else 0
        out = [f"# {titulo}", "",
               f"> Revisión humana: {ver}/{total} bloques ({pct:.2f}%). "
               "MD generado automáticamente desde el HTML para lectura de LLMs.",
               ""]
        for b in self.bloques:
            if b[0] == "pagina":
                out += [f"<!-- página {b[1]} -->", ""]
            elif b[0] in ("h1", "h2", "h3", "h4"):
                n = int(b[0][1])
                for i, lin in enumerate(b[1].split("\n")):
                    lin = lin.strip()
                    if lin:
                        out.append(f"{'#' * n} {lin}" if i == 0 else lin)
                out.append("")
            elif b[0] == "p":
                out.append(b[1].replace("\n", "  \n"))
                out.append("")
            elif b[0] == "li":
                out.append(f"- {b[1]}")
            elif b[0] == "tabla":
                filas = [[c[1].replace("\n", "<br>") for c in f] for f in b[1]]
                if not filas:
                    continue
                ncol = max(len(f) for f in filas)
                filas = [f + [""] * (ncol - len(f)) for f in filas]
                head = filas[0]
                out.append("| " + " | ".join(head) + " |")
                out.append("| " + " | ".join(["---"] * ncol) + " |")
                for f in filas[1:]:
                    out.append("| " + " | ".join(f) + " |")
                out.append("")
        # compacta saltos múltiples
        txt = "\n".join(out)
        return re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"


def convertir(path: Path) -> Path:
    texto = path.read_text(encoding="utf-8")
    total, ver = contar(texto)
    doc = Documento()
    doc.feed(texto)
    m = re.search(r"<title>(.*?)</title>", texto, re.S)
    titulo = plano(m.group(1)) if m else path.stem
    DIST.mkdir(exist_ok=True)
    dest = DIST / (path.stem + ".md")
    dest.write_text(doc.markdown(titulo, ver, total), encoding="utf-8")
    return dest


if __name__ == "__main__":
    archivos = [Path(a) for a in sys.argv[1:]] or sorted(ROOT.glob("*.html"))
    for a in archivos:
        if a.name == "revisar_app.py":
            continue
        d = convertir(a)
        print(f"{a.name} -> {d.relative_to(ROOT)}")
