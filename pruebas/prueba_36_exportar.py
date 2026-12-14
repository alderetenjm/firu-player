"""3.6 beta: exportar en segundo plano, en fila, con el perrito. Criterios: docs/specs/2026-12-3.6/SPEC.md (CA-E1, CA-E2,
y la parte de CA-A5 que dice que la marca del modo dibujo no sale en lo exportado).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_36_exportar.py  → "E36 OK n/n"
(El ícono junto al reloj no se puede probar con Xvfb: no hay bandeja del sistema.)
"""
import os, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import exportar as X
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, Qt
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
ANSWERS = []
ASKED = []
def hook(text, options):
    ASKED.append(text)
    a = ANSWERS.pop(0) if ANSWERS else options[0][0]
    return None if a is None else (a, [], False, False)
g.ASK_HOOK = hook
TMP = tempfile.mkdtemp(prefix="firu36e_")
SRC = "v36e.mp4"                      # 1280×720, 30 cps, 20 s, con audio: exportar a ProRes tarda unos segundos
if not os.path.exists(SRC):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000", "-t", "20", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", SRC], check=True)

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def wait(cond, ms=60000):
    t0 = time.monotonic()
    while not cond() and time.monotonic() - t0 < ms / 1000:
        yield 100

def pixel(path, n, x, y):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{n}),format=rgb24,crop=1:1:{x}:{y}",
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return tuple(r.stdout[:3]) if len(r.stdout) >= 3 else None

def script():
    w = g.new_window(); w.show(); w.resize(900, 600)
    w.load_path(SRC)
    yield from wait(lambda: w.sized)
    yield 600
    w2 = g.new_window(); w2.show(); w2.resize(700, 500)
    w2.load_path(SRC)
    yield from wait(lambda: w2.sized)
    yield 400
    w.set_draw_mode(True)                     # (CA-A5: exportar estando en modo dibujo)
    out1, out2 = os.path.join(TMP, "uno.mov"), os.path.join(TMP, "dos.mov")
    order = []
    X.EXPORTS.finished.connect(lambda j, ok: order.append((j.name, ok, time.monotonic())))
    starts = {}
    w._run_export("prores", out1, success_message=False)
    j1 = X.EXPORTS.running
    yield 300
    w._run_export("prores", out2, success_message=False)
    starts["dos_en_fila"] = len(X.EXPORTS.waiting)
    yield from wait(lambda: j1.fraction > 0.05, 20000)
    yield 300
    dlg = j1.dlg
    check("CA-E1 el progreso no bloquea la ventana (no es modal)", dlg is not None and dlg.isVisible()
          and not dlg.isModal() and dlg.windowModality() == Qt.NonModal and w.isEnabled())
    check("CA-E1 el título de la ventana dice «Exportando N %» y «(1 en fila)»",
          w.windowTitle().startswith("Exportando ") and "(1 en fila)" in w.windowTitle(), w.windowTitle())
    check("CA-E1 abajo se ve la franja con la barrita", w.export_strip.isVisible()
          and w.export_strip.value() > 0 and w.export_strip.geometry().bottom() == w.stage.height() - 1,
          str(w.export_strip.geometry()))
    check("CA-E1 la otra ventana no muestra la franja", not w2.export_strip.isVisible())
    check("CA-E1 la segunda exportación espera en fila", starts["dos_en_fila"] == 1 and X.EXPORTS.waiting
          and X.EXPORTS.waiting[0].out == out2)
    check("revisión: la ventanita tiene «Seguir en segundo plano» al lado de «Cancelar»",
          dlg.b_bg is not None and dlg.b_bg.isVisible() and dlg.b_bg.text() == "Seguir en segundo plano")
    f0 = dlg.dog.frame
    s0 = w.export_strip.frame
    yield 1000
    df, ds = dlg.dog.frame - f0, w.export_strip.frame - s0
    check("CA-E2 el perrito se mueve a unas 10 imágenes por segundo (ventanita y franja)",
          dlg.dog.timer.isActive() and 6 <= df <= 12 and 6 <= ds <= 12, f"{df} y {ds} en 1 s")
    # cerrar el progreso: pregunta; «Seguir en segundo plano»
    ANSWERS[:] = ["seguir"]
    ASKED.clear()
    dlg.close()
    yield 300
    check("CA-E1 cerrar el progreso pregunta y «Seguir en segundo plano» la esconde y sigue exportando",
          ASKED and "Todavía se está exportando" in ASKED[0] and not dlg.isVisible() and X.EXPORTS.running is j1
          and not j1.canceled, str(ASKED))
    yield from wait(lambda: X.EXPORTS.running is not None and X.EXPORTS.running.out == out2, 90000)
    yield 300
    j2 = X.EXPORTS.running
    check("revisión: en segundo plano la que sigue en la fila no abre la ventanita", j2.dlg is None)
    from edicion import uniq
    check("revisión: los archivos temporales llevan un número distinto cada vez", uniq() != uniq())
    yield from wait(lambda: len(order) >= 2, 90000)
    yield 500
    check("CA-E1 las dos terminan, una atrás de la otra", [o[0] for o in order] == ["uno.mov", "dos.mov"]
          and all(o[1] for o in order) and os.path.getsize(out1) > 0 and os.path.getsize(out2) > 0, str(order))
    check("CA-E2 al terminar el perrito se para y la franja se va", not w.export_strip.isVisible()
          and not w.export_strip.timer.isActive() and not w.windowTitle().startswith("Exportando"), w.windowTitle())
    pts = [(1, 300), (640, 1), (1278, 400), (640, 718)]        # el borde de la imagen, donde iría la marca
    got = [(pixel(out1, 5, x, y), pixel(SRC, 5, x, y)) for x, y in pts]
    check("CA-A5 exportado en modo dibujo: sin el borde rojo (el borde es igual al original)",
          all(a and b and max(abs(u - v) for u, v in zip(a, b)) < 40 for a, b in got), str(got))
    w.set_draw_mode(False)
    # guardar (.mkv / sobrescribir) no espera la fila y bloquea su ventana
    out5 = os.path.join(TMP, "guardar.mov")
    order.clear()
    w._run_export("prores", out5, success_message=False, modal=True)
    j5 = X.EXPORTS.saving[0] if X.EXPORTS.saving else None
    yield 300
    check("revisión: guardar corre aparte de la fila y su ventanita bloquea la ventana",
          j5 is not None and X.EXPORTS.running is None and j5.dlg is not None
          and j5.dlg.windowModality() == Qt.WindowModal and j5.dlg.b_bg is None and w._exporting_here(),
          f"{j5} {X.EXPORTS.running} {j5 and j5.dlg} {j5 and j5.dlg and j5.dlg.windowModality()} {w._exporting_here()}")
    j5.dlg.close()                           # la X no pregunta ni cancela
    yield 200
    check("revisión: en guardar, la X no corta", not j5.canceled and j5.dlg is not None and not ASKED[1:])
    yield from wait(lambda: order, 90000)
    check("revisión: guardar termina bien", order and order[0][1] and os.path.getsize(out5) > 0, str(order))
    # cancelar desde la pregunta: corta y borra el archivo a medias
    out3 = os.path.join(TMP, "tres.mov")
    order.clear()
    w._run_export("prores", out3, success_message=False)
    j3 = X.EXPORTS.running
    yield from wait(lambda: os.path.exists(out3) and j3.fraction > 0.05, 20000)
    ANSWERS[:] = ["cancelar"]
    j3.dlg.close()
    yield from wait(lambda: order, 20000)
    yield 300
    check("CA-E1 «Cancelar exportación» la corta y borra el archivo", order and not order[0][1]
          and not os.path.exists(out3), str(order))
    # Esc en el progreso también pregunta; «Volver» deja todo como estaba
    out4 = os.path.join(TMP, "cuatro.mov")
    order.clear()
    w._run_export("prores", out4, success_message=False)
    j4 = X.EXPORTS.running
    yield 500
    ANSWERS[:] = [None]
    j4.dlg.reject()
    yield 200
    check("CA-E1 «Volver» deja la ventanita y la exportación", j4.dlg is not None and j4.dlg.isVisible()
          and not j4.canceled)
    # cerrar la ventana mientras exporta: «Seguir en segundo plano» la esconde y se cierra al terminar
    ANSWERS[:] = ["seguir"]
    w.doc.modified = False
    w.close()
    yield 300
    check("CA-E1 cerrar la ventana mientras exporta: pregunta y se esconde (no se cierra)",
          not w.isVisible() and w in g.WINDOWS and X.EXPORTS.running is j4)
    yield from wait(lambda: order, 90000)
    yield 800
    check("CA-E1 al terminar, el archivo está y la ventana escondida se cerró", order and order[0][1]
          and os.path.getsize(out4) > 0 and w not in g.WINDOWS and w2 in g.WINDOWS, str(order))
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
print(f"E36 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
