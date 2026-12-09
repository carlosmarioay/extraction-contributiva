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

from PySide6.QtCore import QDate, QLocale, QObject, QUrl, Slot
from PySide6.QtTextToSpeech import QTextToSpeech
from PySide6.QtWebChannel import QWebChannel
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


class PuenteAudio(QObject):
    """Puente QWebChannel: el JS le manda el texto del bloque.

    El motivo de la duda NO se lee (solo se muestra en pantalla con el
    resaltado naranja); la voz lee únicamente el texto del bloque para
    cotejarlo contra el PDF.
    """

    def __init__(self, hablar):
        super().__init__()
        self._hablar = hablar

    @Slot(str, str)
    def leer(self, texto, _duda):
        if texto:
            self._hablar(texto)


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
        self.btn_leer = QPushButton("🔊 Leer dudas")
        self.btn_leer.setToolTip("Lee en voz alta los bloques con data-ia-duda, uno por uno (Shift+clic lee cualquier bloque)")
        self.btn_leer.clicked.connect(self.leer_dudas)
        self.btn_leer.setEnabled(False)
        lay.addWidget(self.btn_leer)
        self.btn_stop = QPushButton("⏹")
        self.btn_stop.setToolTip("Detener lectura")
        self.btn_stop.clicked.connect(self.detener_audio)
        self.btn_stop.setEnabled(False)
        lay.addWidget(self.btn_stop)
        self.lbl = QLabel("cargando…")
        lay.addWidget(self.lbl, stretch=1)

        # Voz (QTextToSpeech): se prefiere motor con voz en español.
        self.tts = self._crear_tts()
        self.cola_audio = []
        self.modo_dudas = False
        self.total_dudas_audio = 0
        if self.tts is not None:
            self.tts.stateChanged.connect(self._audio_cambio)
        else:
            self.btn_leer.setToolTip("Sin motor de voz disponible")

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
        # Puente de audio para Shift+clic (solo funciona en esta app, no en navegador).
        self.puente = PuenteAudio(self._hablar)
        self.canal = QWebChannel(self.view.page())
        self.canal.registerObject("puenteAudio", self.puente)
        self.view.page().setWebChannel(self.canal)
        self.view.page().runJavaScript(
            "var s=document.createElement('script');"
            "s.src='qrc:///qtwebchannel/qwebchannel.js';"
            "s.onload=function(){new QWebChannel(qt.webChannelTransport,"
            "function(ch){window.puenteAudio=ch.objects.puenteAudio;});};"
            "document.head.appendChild(s);")
        self.actualizar_contador()
        self.btn_modo.setText("Activar modo revisión")
        self.actualizar_contador()
        self.btn_guardar.setEnabled(True)
        self.btn_leer.setEnabled(self.tts is not None)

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

    # ---------- lectura en voz alta (QTextToSpeech) ----------
    def _crear_tts(self):
        for eng in QTextToSpeech.availableEngines():
            if eng == "mock":
                continue
            try:
                tts = QTextToSpeech(eng)
            except Exception:
                continue
            es = [v for v in tts.availableVoices()
                  if v.language() == QLocale.Language.Spanish]
            if es:
                tts.setVoice(es[0])
                tts.setRate(0.0)
                tts.setVolume(1.0)
                return tts
            tts.deleteLater()
        try:
            return QTextToSpeech()
        except Exception:
            return None

    def _hablar(self, texto):
        if self.tts is None or not (texto or "").strip():
            return
        if self.tts.state() == QTextToSpeech.State.Speaking:
            self.cola_audio.append(texto)
        else:
            self.tts.say(texto)
        self.btn_stop.setEnabled(True)

    def _audio_cambio(self, estado):
        if estado != QTextToSpeech.State.Ready:
            return
        if self.cola_audio:
            self.tts.say(self.cola_audio.pop(0))
            if self.modo_dudas:
                idx = self.total_dudas_audio - len(self.cola_audio) - 1
                self.view.page().runJavaScript(f"window.irADuda({idx})")
                self.lbl.setText(f"🔊 {idx + 1}/{self.total_dudas_audio} dudas")
        else:
            self.btn_stop.setEnabled(False)
            self.modo_dudas = False
            self.actualizar_contador()

    def detener_audio(self):
        self.cola_audio.clear()
        self.modo_dudas = False
        if self.tts is not None:
            self.tts.stop()
        self.btn_stop.setEnabled(False)
        self.actualizar_contador()

    def leer_dudas(self):
        self.view.page().runJavaScript(
            "JSON.stringify(window.leerDudasLista())", self.leer_dudas_recibidas)

    def leer_dudas_recibidas(self, res):
        try:
            dudas = json.loads(res or "[]")
        except Exception:
            return
        if not dudas:
            QMessageBox.information(self, "Sin dudas", "No hay bloques con data-ia-duda.")
            return
        self.cola_audio.clear()
        self.modo_dudas = True
        self.total_dudas_audio = len(dudas)
        self.view.page().runJavaScript("window.irADuda(0)")
        for d in dudas:
            self._hablar(f"{d['texto']}")
        self.lbl.setText(f"🔊 1/{len(dudas)} dudas")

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
