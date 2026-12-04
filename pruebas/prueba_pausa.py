import os, sys
import sys, locale, time, traceback; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import firuplayer as g
_o=g.mpv.MPV.__init__
def _i(self,*a,**k):
    k["ao"]="null"; _o(self,*a,**k)
g.mpv.MPV.__init__=_i
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer, Qt
from PySide6.QtTest import QTest
app = QApplication(sys.argv); locale.setlocale(locale.LC_NUMERIC, "C"); g.STORE = g.Store()
w = g.new_window(); w.load_path("largo.mp4"); w.activateWindow()
T0=time.time()
w.player.observe_property("pause", lambda n,v: print(f"{time.time()-T0:5.2f} mpv pause={v}", flush=True))
orig=g.PlayerWindow.toggle_play
def tp(self):
    print(f"{time.time()-T0:5.2f} toggle_play llamado desde:", " <- ".join(f"{f.name}" for f in traceback.extract_stack()[-4:-1]), flush=True)
    orig(self)
w.toggle_play=lambda: tp(w)
for i in range(4):
    QTimer.singleShot(2000+i*1500, lambda: (print(f"{time.time()-T0:5.2f} >>> ESPACIO", flush=True), QTest.keyClick(w, Qt.Key_Space)))
QTimer.singleShot(9000, app.quit)
app.exec()
