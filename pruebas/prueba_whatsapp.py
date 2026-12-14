import os, sys
import sys, locale, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import firuplayer as g, tema, whatsapp as WA
_o=g.mpv.MPV.__init__
def _i(self,*a,**k):
    k["ao"]="null"; _o(self,*a,**k)
g.mpv.MPV.__init__=_i
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PySide6.QtCore import QTimer
from PySide6.QtGui import QDesktopServices
abiertos=[]
QDesktopServices.openUrl = staticmethod(lambda url: (abiertos.append(url.toString()), True)[1])
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (print("¡NO DEBERÍA PREGUNTAR DÓNDE GUARDAR!"), ("",""))[1])
QMessageBox.warning = staticmethod(lambda *a, **k: print("WARN:", a[2]))
app = QApplication(sys.argv); app.setStyle("Fusion"); locale.setlocale(locale.LC_NUMERIC, "C"); g.STORE = g.Store()
g.STORE.data["whatsapp_open"]="auto"
tema.system_is_dark = lambda app: False
g.apply_theme(); g.THUMBS = g.ThumbnailWorker()
app.aboutToQuit.connect(WA.cleanup)
w = g.new_window(); w.load_path("largo.mp4")
QTimer.singleShot(2500, lambda: w.export("whatsapp"))
def check():
    d = [x for x in app.topLevelWidgets() if isinstance(x, WA.SendDialog) and x.isVisible()]
    md = app.clipboard().mimeData()
    print("ventanita visible:", bool(d))
    if d:
        p = d[0].path
        print("archivo temporal:", p, "| existe:", os.path.exists(p), f"| {os.path.getsize(p)/1e6:.1f} MB")
        print("portapapeles:", [u.toLocalFile() for u in md.urls()] == [p])
        d[0].grab().save("v9_whatsapp.png")
        global TMP; TMP = os.path.dirname(p)
    print("se abrió:", abiertos)
import time
T0 = time.monotonic()
def poll():
    # Espera la ventanita hasta 60 s (antes eran 16 s fijos: en el runner de Linux de Actions a veces no alcanzaba).
    d = [x for x in app.topLevelWidgets() if isinstance(x, WA.SendDialog) and x.isVisible()]
    if d or time.monotonic() - T0 > 60:
        print(f"ventanita después de {time.monotonic() - T0:.1f} s")
        QTimer.singleShot(500, check)
        QTimer.singleShot(1500, app.quit)
    else:
        QTimer.singleShot(250, poll)
QTimer.singleShot(3000, poll)
TMP = ""
app.exec()
print("carpeta temporal borrada al cerrar:", bool(TMP) and not os.path.exists(TMP))
