"""3.6 beta: recortar bordes en la ventana (candaditos, proporciones, vista en vivo, deshacer, exportar con dibujos).
Criterios: docs/specs/2026-12-3.6/SPEC.md (CA-D1).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_36_recorte.py   → "R36 OK n/n"
"""
import os, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import exportar as X
import recorte as RC
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer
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
g.ASK_HOOK = lambda text, options: (options[0][0], [], False, False)   # con los dibujos, sin notas
TMP = tempfile.mkdtemp(prefix="firu36r_")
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

def pixel(path, n, x, y):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{n}),format=rgb24,crop=1:1:{x}:{y}",
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return tuple(r.stdout[:3]) if len(r.stdout) >= 3 else None

def red(px):
    return px is not None and px[0] > 150 and px[1] < 90 and px[2] < 90

def script():
    w = g.new_window(); w.show(); w.resize(900, 600)
    w.load_path(SRC)
    yield from wait(lambda: w.sized)
    yield 600
    # --- la ventanita: candaditos y proporciones
    dlg = RC.CropDialog(320, 240, None, w)
    seen = []
    dlg.preview.connect(seen.append)
    dlg.lock_h.setChecked(True)
    dlg.s["izq"].setValue(30)
    check("CA-D1 candadito cerrado: izquierda copia a derecha", dlg.s["der"].value() == 30 and seen[-1] == (30, 30, 0, 0),
          str(seen[-1:]))
    dlg.lock_h.setChecked(False)
    dlg.s["der"].setValue(40)
    check("CA-D1 candadito abierto: cada lado suelto", dlg.s["izq"].value() == 30 and dlg.value() == (30, 40, 0, 0))
    dlg.lock_v.setChecked(True)
    dlg.s["abajo"].setValue(11)
    check("CA-D1 arriba y abajo con candadito; los impares quedan pares", dlg.s["arriba"].value() == 10
          and dlg.value() == (30, 40, 10, 10))
    dlg.set_ratio(1, 1)
    check("CA-D1 botón 1:1 recorta centrado", dlg.value() == (40, 40, 0, 0) and "240 × 240" in dlg.lbl.text(),
          dlg.lbl.text())
    dlg.close()
    # --- vista en vivo sin tocar la edición (3.7: la imagen entera, con lo que se saca oscurecido)
    w.preview_crop((40, 40, 20, 20))
    yield 400
    check("CA-D1 la vista en vivo no cambia la edición ni el tamaño de la imagen", "crop=" not in str(w.player["vf"])
          and w.doc.crop is None and w.layer.crop_preview == (320, 240, None, (40, 40, 20, 20)), str(w.player["vf"]))
    w.end_crop_preview()
    yield 300
    # --- un dibujo, recortar, exportar: el dibujo sigue en el mismo lugar de la imagen
    w.set_draw_mode(True)
    w.player.pause = True
    w.player.seek(w.doc.time_of_global_frame(5), "absolute+exact")
    yield from wait(lambda: w.doc.global_frame(w.position()) == 5, 5000)
    yield 300
    w.add_op(("lapiz", "#ff0000", 0.03, ((0.5, 0.5), (0.6, 0.5))))       # píxeles (160..192, 160) del original
    w.set_draw_mode(False)
    n0 = len(w.doc.undo_stack)
    ok = w.set_crop((40, 40, 20, 20))
    yield from wait(lambda: w.player.dwidth == 240, 8000)
    yield 300
    check("CA-D1 recortar: un paso de deshacer y mpv muestra 240 × 200", ok and len(w.doc.undo_stack) == n0 + 1
          and (w.player.dwidth, w.player.dheight) == (240, 200), f"{w.player.dwidth}x{w.player.dheight}")
    out = os.path.join(TMP, "recortado.mp4")
    w._run_export("h264", out, success_message=False, overlay_choice=(True, "no"))
    yield from wait(lambda: X.EXPORTS.running is None and os.path.exists(out), 60000)
    yield 300
    px_in, px_out = pixel(out, 5, 160 - 40 + 10, 160 - 20), pixel(out, 5, 30, 30)
    check("CA-D1 en el exportado el dibujo está en el mismo punto de la imagen (corrido por el recorte)",
          red(px_in) and not red(px_out), f"{px_in} {px_out}")
    # revisión: el archivo de recuperación (cierre inesperado) guarda el recorte y el desfase
    w.doc.audio_delay = 120
    w.doc.drawings_dirty = True
    w._write_recovery()
    rp = w.rec_path
    w3 = g.restore_recovery(rp) if rp else None
    yield 800
    check("revisión: la recuperación vuelve con el recorte y el desfase", w3 is not None and w3 is not w
          and w3.doc.crop == w.doc.crop and w3.doc.audio_delay == 120, f"{rp} {w3 and (w3.doc.crop, w3.doc.audio_delay)}")
    if w3 is not None:
        w3.doc.modified = False; w3.doc.drawings_dirty = False; w3.close()
    w.doc.audio_delay = 0
    w.undo()
    yield from wait(lambda: w.player.dwidth == 320, 8000)
    check("CA-D1 Ctrl+Z vuelve al tamaño original", w.doc.crop is None and w.player.dwidth == 320)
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
print(f"R36 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
