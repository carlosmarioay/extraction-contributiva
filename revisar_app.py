"""Revisión humana en app de escritorio (wrapper del HTML).

Uso (ambiente uv, una sola vez: `uv sync`):
    uv run python revisar_app.py

Abre el documento renderizado en una ventana (sin navegador externo,
sin servidor, sin sandbox): ves el HTML tal cual, activas el modo
revisión, marcas con clic los bloques cotejados y guardas directo
al archivo. Solo queda comitear.
"""
import json
import sys
from pathlib import Path

from PySide6.QtCore import QDate, QUrl, Slot
from PySide6.QtWidgets import (
    QApplication, QDateEdit, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)
from PySide6.QtWebEngineWidgets import QWebEngineView

from bloques import aplicar, contar, contar_dudas, refrescar_banner

ROOT = Path(__file__).resolve().parent
HTMLS = sorted(ROOT.glob("*.html"))
if not HTMLS:
    raise SystemExit("No hay .html en la carpeta")
HTML = HTMLS[0]

JS_MARCAS = "JSON.stringify(window.recogerMarcas())"


class RevisarApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Revisión humana — " + HTML.name)
        self.resize(1100, 800)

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

    @Slot(bool)
    def al_arrancar(self, ok):
        # Oculta la barra web (el control vive en la app) y actualiza contador.
        self.view.page().runJavaScript(
            "var h=document.getElementById('herramienta-revision');"
            "if(h)h.style.display='none';")
        self.actualizar_contador()
        self.btn_modo.setText("Activar modo revisión")
        self.actualizar_contador()
        self.btn_guardar.setEnabled(True)

    def alternar_modo(self):
        # El estado real vive en la página (un reload lo apaga): se lee del DOM.
        f = self.fecha.date().toString("yyyy-MM-dd")
        self.view.page().runJavaScript(
            f"var i=document.getElementById('rev-fecha');if(i)i.value='{f}';"
            "var b=document.getElementById('rev-modo');if(b)b.click();"
            "document.body.classList.contains('modo-revision')",
            lambda on: self.btn_modo.setText(
                "Desactivar modo revisión" if on else "Activar modo revisión"))

    def actualizar_contador(self):
        self.view.page().runJavaScript(
            "(function(){var b=document.querySelector('.revision-humana');"
            "return b?b.getAttribute('data-verificados')+'/'+b.getAttribute('data-total')+'/'+(b.getAttribute('data-dudas')||'0'):''})()",
            lambda r: self.lbl.setText(
                f"{r.split('/')[0]}/{r.split('/')[1]} marcados · {r.split('/')[2]} dudas IA" if r and r.count("/") == 2 else ""))

    def guardar(self):
        self.view.page().runJavaScript(JS_MARCAS, self.guardar_con_marcas)

    def guardar_con_marcas(self, res):
        if res is None:
            QMessageBox.critical(self, "Sin datos",
                                 "La página no devolvió marcas. Recarga y reintenta; no se escribió nada.")
            return
        try:
            marcas = json.loads(res or "[]")
        except Exception:
            QMessageBox.critical(self, "Datos inválidos",
                                 "No se entendió la respuesta de la página; no se escribió nada.")
            return
        texto = HTML.read_text(encoding="utf-8")
        _, antes = contar(texto)
        dudas_antes = contar_dudas(texto)
        texto, aplicados, omitidos = aplicar(texto, marcas)
        texto, ver, total = refrescar_banner(texto)
        dudas_despues = contar_dudas(texto)
        HTML.write_text(texto, encoding="utf-8")
        extra = f", {omitidos} omitidas" if omitidos else ""
        dudas_txt = f" · dudas IA: {dudas_antes}→{dudas_despues}" if "duda" in (res or "").lower() or dudas_antes or dudas_despues else ""
        self.lbl.setText(f"Guardado: {ver}/{total} marcados ({ver - antes:+d}{extra}{dudas_txt}) — ya puedes comitear")
        self.view.reload()
        if not marcas:
            QMessageBox.information(self, "Sin marcas", "No hay bloques marcados.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = RevisarApp()
    w.show()
    sys.exit(app.exec())
