"""3.0 beta: pantalla completa sin menú ni botones de ventana, y cursor de la línea de tiempo visible.
Correr desde pruebas/videos con xvfb-run → "VENTANA30 OK n/n"."""
import os, sys, locale, tempfile
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="firucfg_")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import firuplayer as g, tema
_o = g.mpv.MPV.__init__
g.mpv.MPV.__init__ = lambda self, *a, **k: (k.__setitem__("ao", "null"), _o(self, *a, **k))[1]
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage, QColor
app = QApplication(sys.argv); app.setStyle(g.AppStyle("Fusion")); locale.setlocale(locale.LC_NUMERIC, "C")
g.STORE = g.Store(); g.apply_theme(); g.THUMBS = g.ThumbnailWorker()
g.STORE.data["onboarding"] = {"hecho": True, "aviso": True}
checks = []
def check(n, ok, extra=""):
    checks.append((n, bool(ok))); print(("OK   " if ok else "FALLA"), n, extra)

def lum(c): return 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()

def script():
    w = g.new_window(); w.show(); w.resize(960, 600)
    w.load_path("g640.mp4"); yield 1200
    check("ventana normal: se ve el menú y los botones", w.mbar.isVisible() and w.b_close.isVisible() and w.lbl_title.isVisible())
    w.toggle_fullscreen(); yield 600
    check("pantalla completa: sin menú Archivo ni botones de ventana", w.isFullScreen() and not w.mbar.isVisible()
          and not w.b_min.isVisible() and not w.b_close.isVisible() and not w.lbl_title.isVisible())
    w.toggle_fullscreen(); yield 600
    check("al salir vuelven el menú y los botones", not w.isFullScreen() and w.mbar.isVisible() and w.b_close.isVisible())
    # --- cursor de la línea de tiempo --------------------------------------------------------------------------------------
    for name, theme in (("oscuro", tema.DARK), ("claro", tema.LIGHT)):
        tema.T = theme
        tl = g.Timeline(); tl.resize(600, 34); tl.duration = 10; tl.position = 4; tl.dark = True
        img = QImage(600, 34, QImage.Format_ARGB32); img.fill(QColor(32, 32, 35)); tl.render(img)
        x = int(tl._x(4))
        head, done, track = QColor(img.pixel(x, 17)), QColor(img.pixel(x - 40, 17)), QColor(img.pixel(x + 40, 17))
        check(f"tema {name}: el cursor se distingue de lo recorrido y del resto de la barra",
              abs(lum(head) - lum(done)) > 60 and abs(lum(head) - lum(track)) > 60 and
              abs(lum(done) - lum(track)) > 30, f"{lum(head):.0f} {lum(done):.0f} {lum(track):.0f}")
    w.player.pause = True
    for x in list(g.WINDOWS):
        x.doc.modified = False
    app.exit(0)

gen = script()
def step():
    try: ms = next(gen)
    except StopIteration: return
    except Exception as e:
        import traceback; traceback.print_exc(); check("sin excepción", False, repr(e)); app.exit(1); return
    QTimer.singleShot(ms, step)
QTimer.singleShot(500, step)
app.exec()
n = sum(1 for _n, ok in checks if ok)
print(f"VENTANA30 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
