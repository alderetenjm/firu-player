"""Ctrl+Z deshace y Ctrl+Shift+Z / Ctrl+Y rehacen (con el teclado de verdad, vía QTest)."""
import os, sys, locale
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import firuplayer as g
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer, Qt
from PySide6.QtTest import QTest
app = QApplication(sys.argv)
locale.setlocale(locale.LC_NUMERIC, "C"); g.STORE = g.Store()
w = g.new_window(); w.show()
T = [0]; res = []
def at(f, dt=500): T[0] += dt; QTimer.singleShot(T[0], f)
def n(): return w.doc.total_frames()
def key(k, mods):
    w.activateWindow(); w.raise_()
    QTest.qWaitForWindowActive(w, 1000)
    tgt = QApplication.focusWidget() or w
    print("activa:", w.isActiveWindow(), "foco:", type(tgt).__name__)
    QTest.keyClick(tgt, k, mods)
at(lambda: w.load_path("work.mov"), 300)
at(lambda: (w.player.__setattr__("pause", True), w.go_to_frame(5)), 1500)
at(lambda: (w.clear_selection(), w.delete(), res.append(("borrado", n()))), 600)
at(lambda: (key(Qt.Key_Z, Qt.ControlModifier), ), 600)
at(lambda: res.append(("Ctrl+Z", n())), 400)
at(lambda: key(Qt.Key_Z, Qt.ControlModifier | Qt.ShiftModifier), 400)
at(lambda: res.append(("Ctrl+Shift+Z", n())), 400)
at(lambda: key(Qt.Key_Z, Qt.ControlModifier), 400)
at(lambda: key(Qt.Key_Y, Qt.ControlModifier), 400)
at(lambda: res.append(("Ctrl+Z, Ctrl+Y", n())), 400)
def fin():
    print(res)
    ok = [r[1] for r in res] == [res[0][1], res[0][1] + 1, res[0][1], res[0][1]]
    print("REHACER", "OK" if ok else "FALLA")
    app.exit(0 if ok else 1)
at(fin, 400)
app.exec()
