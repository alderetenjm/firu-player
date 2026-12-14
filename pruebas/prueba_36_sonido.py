"""3.6 beta: sonido en la ventana (volumen arriba de 100 %, ecualizador y desfase en vivo, casillas al exportar).
Criterios: docs/specs/2026-12-3.6/SPEC.md (CA-C1..C3). Cómo suena de verdad no se puede probar acá (ao=null).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_36_sonido.py   → "S36 OK n/n"
"""
import os, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import exportar as X
import sonido as S
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor
msgs = []
QMessageBox.information = staticmethod(lambda *a, **k: msgs.append(a[2] if len(a) > 2 else ""))
QMessageBox.warning = staticmethod(lambda *a, **k: msgs.append(a[2] if len(a) > 2 else ""))
app = QApplication(sys.argv)
app.setApplicationName(g.APP_ID)
app.setStyle(g.AppStyle("Fusion"))
locale.setlocale(locale.LC_NUMERIC, "C")
g.STORE = g.Store()
g.apply_theme()
g.THUMBS = g.ThumbnailWorker()
g.ASK_HOOK = lambda text, options: (options[0][0], [], False, False)
OFFERS = []
S.SOUND_HOOK = lambda offer: (OFFERS.append(sorted(offer)), {k: True for k in offer})[1]
TMP = tempfile.mkdtemp(prefix="firu36s_")
JOBS = []
_add = X.EXPORTS.add
X.EXPORTS.add = lambda job: (JOBS.append(job), _add(job))[1]
SAVE_TO = []
g.STORE.data["native_dialogs"] = True
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (SAVE_TO.pop(0) if SAVE_TO else "", ""))
SRC = "v36.mp4"
if not os.path.exists(SRC):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x240:r=24",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000", "-frames:v", "72", "-shortest", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", SRC], check=True)

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def wait(cond, ms=30000):
    t0 = time.monotonic()
    while not cond() and time.monotonic() - t0 < ms / 1000:
        yield 150

def script():
    w = g.new_window(); w.show(); w.resize(900, 600)
    w.load_path(SRC)
    yield from wait(lambda: w.sized)
    yield 600
    # --- CA-C1: volumen
    check("CA-C1 de fábrica el volumen llega a 150 % (barrita y mpv)", w.vol.maximum() == 150
          and int(w.player["volume-max"]) == 150, f"{w.vol.maximum()} {w.player['volume-max']}")
    g.STORE.data["vol_max"] = 300
    w._apply_vol_max()
    w.vol.setValue(250)
    yield 200
    check("CA-C1 con la preferencia en 300 %, llega a 300 y mpv suena a 250", w.vol.maximum() == 300
          and int(w.player["volume-max"]) == 300 and int(w.player.volume) == 250)
    w.vol.setValue(100)
    w.vol.resize(28, 120)
    sl = g.sonido.VolumeSlider(g.Qt.Vertical)
    sl.setRange(0, 200)
    sl.setValue(180)
    sl.resize(30, 210)
    img = sl.grab().toImage()
    def col(v):
        y = int(sl.height() - 6 - v / 200 * (sl.height() - 12))
        return QColor(img.pixel(15, y))
    c50, c150 = col(50), col(150)
    check("CA-C1 la barrita se pinta verde hasta 100 y naranja arriba", c50.green() > 150 and c50.red() < 120
          and c150.red() > 200 and c150.green() < 190 and c150.blue() < 80, f"{c50.getRgb()} {c150.getRgb()}")
    # --- CA-C2: ecualizador en vivo
    dlg = g.show_eq_dialog()
    yield 300
    check("CA-C2 la ventanita queda abierta y no es modal", dlg.isVisible() and not dlg.isModal())
    dlg.sliders[0].setValue(-10)
    yield 300
    af = w.player["af"]
    check("CA-C2 mover una banda prende el ecualizador y mpv lo tiene en vivo (también el del arrastre)",
          g.pref("eq")["on"] and "equalizer=f=60" in str(af) and "equalizer=f=60" in str(w.scrub_player["af"]), str(af))
    dlg.toggle_on()
    yield 200
    check("CA-C2 «Apagar» lo saca sin perder el ajuste", not g.pref("eq")["on"] and not w.player["af"]
          and g.pref("eq")["bands"][0] == -10 and dlg.b_onoff.text() == "Prender")
    dlg.toggle_on()
    dlg.c_simple.setChecked(True)
    yield 100
    dlg.simple_sliders[1].setValue(5)
    yield 200
    b = g.pref("eq")["bands"]
    check("CA-C2 el modo simple: «medios» mueve sus 3 bandas", dlg.simple.isVisible() and not dlg.full.isVisible()
          and b[3:6] == [5, 5, 5] and b[0] == -10, str(b))
    dlg.flat()
    yield 200
    check("CA-C2 «Plano» pone todo en 0 (y mpv sin filtro)", all(x == 0 for x in g.pref("eq")["bands"])
          and not w.player["af"])
    # --- CA-C3: desfase
    dlg.s_general.setValue(100)
    dlg.s_file.setValue(50)
    yield 300
    check("CA-C3 el desfase de mpv es el general más el de este archivo", abs(float(w.player["audio-delay"]) - 0.15) < 1e-6
          and w.doc.audio_delay == 50 and w.doc.modified, str(w.player["audio-delay"]))
    check("CA-C3 la ventanita muestra el nombre del archivo", "v36.mp4" in dlg.lbl_file.text())
    w.audio_target = None
    w._audio_preview(1.0)
    st = w.audio_target or (w.audio_start, w.audio_end)
    check("CA-C3 al arrastrar suena el audio corrido 150 ms", abs((st[0] + st[1]) / 2 - (1.0 - 0.15 + 0.5 / 24)) < 0.01,
          str(st))
    dlg.s_general.setValue(0)
    # --- exportar: las casillas
    dlg.sliders[0].setValue(-6)
    w.vol.setValue(130)
    yield 200
    out = os.path.join(TMP, "con sonido.mp4")
    SAVE_TO.append(out)
    w.export("h264")
    yield 300
    args = " ".join(JOBS[-1].args) if JOBS else ""
    check("CA-C1/C2/C3 al exportar ofrece «Subir el volumen», «Con ecualizador» y «Con el desfase»",
          OFFERS and OFFERS[-1] == ["delay", "eq", "volume"], str(OFFERS))
    check("CA-C1/C2/C3 el audio exportado lleva el desfase, el ecualizador y el volumen",
          "adelay=delays=50" in args and "equalizer=f=60" in args and "volume=1.3" in args)
    yield from wait(lambda: X.EXPORTS.running is None and os.path.exists(out), 60000)
    yield 300
    w.vol.setValue(100)
    w.doc.audio_delay = 0
    dlg.flat()
    dlg.toggle_on()
    OFFERS.clear()
    out2 = os.path.join(TMP, "sin nada.mp4")
    SAVE_TO.append(out2)
    w.export("h264")
    yield 300
    check("CA-C1 sin nada que llevar, no pregunta", not OFFERS, str(OFFERS))
    yield from wait(lambda: X.EXPORTS.running is None, 60000)
    for x in list(g.WINDOWS):
        x.doc.modified = False
        x.doc.drawings_dirty = False
    app.quit()

gen = script()
def step():
    try:
        ms = next(gen)
    except StopIteration:
        return
    except Exception as e:
        import traceback; traceback.print_exc()
        check("la prueba no falló por una excepción", False, repr(e)); app.quit(); return
    QTimer.singleShot(ms, step)
QTimer.singleShot(500, step)
app.exec()
n = sum(1 for _n, ok in checks if ok)
print(f"S36 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
