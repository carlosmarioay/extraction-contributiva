"""Revisión humana en app de escritorio (wrapper del HTML).

Uso:
    python revisar_app.py

Abre el documento renderizado en una ventana (sin navegador externo,
sin servidor, sin sandbox): ves el HTML tal cual, activas el modo
revisión, marcas con clic los bloques cotejados y guardas directo
al archivo. Solo queda comitear.

Requiere: pip install PySide6
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, QUrl, Slot
from PySide6.QtWidgets import (
    QApplication, QDateEdit, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)
from PySide6.QtWebEngineWidgets import QWebEngineView

ROOT = Path(__file__).resolve().parent
HTMLS = sorted(ROOT.glob("*.html"))
if not HTMLS:
    raise SystemExit("No hay .html en la carpeta")
HTML = HTMLS[0]

TAG_RE = re.compile(r"<(p|h1|h2|h3|h4|li|td|th)\b([^>]*)>", re.I)
SEC_RE = re.compile(
    r'(<section\b[^>]*data-page="(?P<pag>\d+)"[^>]*>)(?P<cuerpo>.*?)(?=</section>|<section\b[^>]*data-page="\d+"|\Z)',
    re.I | re.S,
)
BANNER_RE = re.compile(r'(<div class="revision-humana"[^>]*>)(.*?)(</div>)', re.S)

SEL = ".page p, .page h1, .page h2, .page h3, .page h4, .page li, .page td, .page th"
JS_MARCAS = """(function(){
  var out=[];
  document.querySelectorAll('section.page').forEach(function(sec){
    var pag=sec.getAttribute('data-page');
    var items=sec.querySelectorAll('p,h1,h2,h3,h4,li,td,th');
    items.forEach(function(el,i){
      if(el.hasAttribute('data-rev'))
        out.push({pagina:pag,indice:i,fecha:el.getAttribute('data-fecha')||''});
    });
  });
  return JSON.stringify(out);
})()"""
JS_CONTAR = ("(function(){var a=document.querySelectorAll('" + SEL + "').length;"
             "var o=document.querySelectorAll('.page [data-rev=\"ok\"]').length;"
             "return a+'/'+o;})()")


def aplicar_marcas(texto, marcas):
    por_pag = {}
    for m in marcas:
        por_pag.setdefault(str(m["pagina"]), []).append(m)

    def parchear_sec(m):
        pag = m.group("pag")
        if pag not in por_pag:
            return m.group(0)
        objetivos = {x["indice"]: x.get("fecha", "") for x in por_pag[pag]}
        idx = [-1]

        def parchear_tag(t):
            idx[0] += 1
            if idx[0] not in objetivos:
                return t.group(0)
            tag, attrs = t.group(1).lower(), (t.group(2) or "")
            if "data-rev" in attrs:
                return t.group(0)
            fecha = objetivos[idx[0]]
            return f"<{tag}{attrs} data-rev=\"ok\" data-fecha=\"{fecha}\">"

        return m.group(1) + TAG_RE.sub(parchear_tag, m.group("cuerpo"))

    return SEC_RE.sub(parchear_sec, texto)


def contar(texto):
    cuerpos = "".join(m.group("cuerpo") for m in SEC_RE.finditer(texto))
    total = len(TAG_RE.findall(cuerpos))
    ver = len(re.findall(r'<(?:p|h1|h2|h3|h4|li|td|th)\b[^>]*data-rev="ok"', cuerpos, re.I))
    return total, ver


def refrescar_banner(texto):
    total, ver = contar(texto)
    pend = total - ver
    pct = (ver / total * 100) if total else 0
    txt = f"{pct:.2f}" if pct < 1 else (f"{pct:.1f}" if pct < 10 else str(round(pct)))

    def nuevo_banner(m):
        head = m.group(1)
        head = re.sub(r'data-revision="[^"]*"', f'data-revision="{txt}"', head)
        head = re.sub(r'data-total="[^"]*"', f'data-total="{total}"', head)
        head = re.sub(r'data-verificados="[^"]*"', f'data-verificados="{ver}"', head)
        head = re.sub(r'data-pendientes="[^"]*"', f'data-pendientes="{pend}"', head)
        cuerpo = (
            f'\n  <strong>⚠️ Revisión humana: <span class="revision-pct">{txt}%</span></strong>'
            f'<span class="revision-detalle"> — {ver} de {total} bloques verificados ({pend} pendientes).</span>'
            f'\n  <small class="revision-meta">Cálculo automático por JS contando [data-rev="ok"]. Sin marca = pendiente.</small>\n'
        )
        return head + cuerpo + m.group(3)

    return BANNER_RE.sub(nuevo_banner, texto, count=1), ver, total


class RevisarApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Revisión humana — " + HTML.name)
        self.resize(1100, 800)
        self.modo = False

        barra = QWidget()
        lay = QHBoxLayout(barra)
        lay.addWidget(QLabel("Fecha:"))
        self.fecha = QDateEdit(QDate.currentDate())
        self.fecha.setCalendarPopup(True)
        self.fecha.setDisplayFormat("yyyy-MM-dd")
        lay.addWidget(self.fecha)
        self.btn_modo = QPushButton("Activar modo revisión")
        self.btn_modo.clicked.connect(self.alternar_modo)
        lay.addWidget(self.btn_modo)
        self.btn_guardar = QPushButton("Guardar en archivo")
        self.btn_guardar.clicked.connect(self.guardar)
        self.btn_guardar.setEnabled(False)
        lay.addWidget(self.btn_guardar)
        self.lbl = QLabel("cargando…")
        lay.addWidget(self.lbl, stretch=1)

        self.view = QWebEngineView()
        self.view.loadFinished.connect(self.al_arrancar)

        cont = QWidget()
        v = QVBoxLayout(cont)
        v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(barra)
        v.addWidget(self.view, stretch=1)
        self.setCentralWidget(cont)
        self.view.setUrl(QUrl.fromLocalFile(str(HTML)))

    def js(self, code, cb=None):
        if cb is None:
            self.view.page().runJavaScript(code)
        else:
            self.view.page().runJavaScript(code, cb)

    @Slot(bool)
    def al_arrancar(self, ok):
        # Oculta la barra web (el control vive en la app) y actualiza contador.
        self.js("var h=document.getElementById('herramienta-revision');"
                "if(h)h.style.display='none';")
        self.actualizar_contador()
        self.btn_guardar.setEnabled(True)

    def alternar_modo(self):
        f = self.fecha.date().toString("yyyy-MM-dd")
        self.js(f"var i=document.getElementById('rev-fecha');if(i)i.value='{f}';"
                "var b=document.getElementById('rev-modo');if(b)b.click();")
        self.modo = not self.modo
        self.btn_modo.setText("Desactivar modo revisión" if self.modo else "Activar modo revisión")

    def actualizar_contador(self):
        self.js(JS_CONTAR, lambda r: self.lbl.setText(
            f"{r.split('/')[1]}/{r.split('/')[0]} marcados" if r and "/" in r else ""))

    def guardar(self):
        self.js(JS_MARCAS, self.guardar_con_marcas)

    def guardar_con_marcas(self, res):
        try:
            marcas = json.loads(res) if isinstance(res, str) else (res or [])
        except Exception:
            marcas = []
        texto = HTML.read_text(encoding="utf-8")
        _, antes = contar(texto)
        texto = aplicar_marcas(texto, marcas)
        texto, ver, total = refrescar_banner(texto)
        HTML.write_text(texto, encoding="utf-8")
        self.lbl.setText(f"Guardado: {ver}/{total} marcados ({ver - antes} nuevos) — ya puedes comitear")
        self.view.reload()
        if not marcas:
            QMessageBox.information(self, "Sin marcas", "No hay bloques marcados.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = RevisarApp()
    w.show()
    sys.exit(app.exec())
