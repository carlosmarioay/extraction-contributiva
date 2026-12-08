"""Convierte el HTML normativo a Markdown amigable para LLMs.

Uso:
    python convertir_md.py [archivo.html ...]

Sin argumentos convierte todos los *.html de la carpeta. Genera
dist/<nombre>.md con solo el contenido normativo: sin barras de
revisión, sin herramienta, sin scripts. Solo librería estándar.
"""
import html as ihtml
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from bloques import TAGS, contar, contar_dudas, progreso

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

HEADS = tuple(t for t in TAGS if t.startswith("h"))
BLOQUES_TXT = ("p", "li")


def plano(fragmento):
    s = re.sub(r"<[^>]+>", " ", fragmento)
    return re.sub(r"\s+", " ", ihtml.unescape(s)).strip()


class Documento(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bloques = []          # ("h"|"p"|"li"|"tabla", ..., duda?)
        self._pila = []
        self._tabla = None        # lista de filas
        self._fila = None
        self._celda = None        # [tag, partes, duda]
        self._omitir = 0          # dentro de script/style
        self._pagina = None

    # ---------- parseo ----------
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._omitir += 1
            return
        if self._omitir:
            return
        d = dict(attrs)
        if tag == "section" and "page" in d.get("class", "").split():
            self._pagina = d.get("data-page", "?")
            self.bloques.append(("pagina", self._pagina))
            return
        if self._pagina is None:
            return  # fuera de contenido normativo
        cls = d.get("class", "")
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
            self._celda = [tag, [], d.get("data-ia-duda", "").strip()]
            return
        if tag == "br":
            self._texto("\n")
            return
        if tag in TAGS and tag not in ("td", "th"):
            self._pila.append((tag, [], d.get("data-ia-duda", "").strip()))
            return
        # inline (code, strong, span...): se conserva su texto
        self._pila.append(("inline", []))

    def handle_endtag(self, tag):
        if tag in ("br", "img", "hr", "input", "meta", "link"):
            return  # void: <br/> genera endtag sin starttag que lo empareje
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
            t, partes = self._celda[0], self._celda[1]
            duda = self._celda[2] if len(self._celda) > 2 else ""
            self._fila.append((t, self._limpia("".join(partes)), duda))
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
        if top[0] in HEADS + BLOQUES_TXT:
            txt = self._limpia("".join(top[1]))
            duda = top[2] if len(top) > 2 else ""
            if txt:
                self.bloques.append((top[0], txt, duda))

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
    @staticmethod
    def _con_duda(txt, duda):
        duda = (duda or "").strip()
        if not duda:
            return txt
        return f"⚠️ **[duda IA: {duda}]** {txt}"

    def markdown(self, titulo, ver, total, dudas=0):
        out = [f"# {titulo}", "",
               f"> Revisión humana: {ver}/{total} bloques ({progreso(ver, total)}%). "
               + (f"{dudas} dudas IA pendientes. " if dudas else "Sin dudas IA. ")
               + "MD generado automáticamente desde el HTML para lectura de LLMs.",
               ""]
        for b in self.bloques:
            if b[0] == "pagina":
                out += [f"<!-- página {b[1]} -->", ""]
            elif b[0] in HEADS:
                n = int(b[0][1])
                duda = b[2] if len(b) > 2 else ""
                for i, lin in enumerate(b[1].split("\n")):
                    lin = lin.strip()
                    if lin:
                        if i == 0:
                            out.append(self._con_duda(f"{'#' * n} {lin}", duda) if i == 0 else lin)
                        else:
                            out.append(lin)
                out.append("")
            elif b[0] == "p":
                duda = b[2] if len(b) > 2 else ""
                out.append(self._con_duda(b[1].replace("\n", "  \n"), duda))
                out.append("")
            elif b[0] == "li":
                duda = b[2] if len(b) > 2 else ""
                out.append(self._con_duda(f"- {b[1]}", duda))
            elif b[0] == "tabla":
                filas = [[(c[1].replace("\n", "<br>") + (f"<br>⚠️ duda IA: {c[2]}" if len(c) > 2 and c[2] else "")) for c in f] for f in b[1]]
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
    dudas = contar_dudas(texto)
    doc = Documento()
    doc.feed(texto)
    m = re.search(r"<title>(.*?)</title>", texto, re.S)
    titulo = plano(m.group(1)) if m else path.stem
    DIST.mkdir(exist_ok=True)
    dest = DIST / (path.stem + ".md")
    dest.write_text(doc.markdown(titulo, ver, total, dudas), encoding="utf-8")
    return dest


if __name__ == "__main__":
    archivos = [Path(a) for a in sys.argv[1:]] or sorted(ROOT.glob("*.html"))
    for a in archivos:
        d = convertir(a)
        print(f"{a.name} -> {d.relative_to(ROOT)}")
