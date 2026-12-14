"""3.5 beta: duración de los dibujos en la ventana (panel, capa, línea de tiempo, cortar y pegar, exportar, .mkv).
Criterios: docs/specs/2026-12-duracion-dibujos/SPEC.md (CA-1, CA-3..CA-8 en la interfaz).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_35.py   → "B35 OK n/n"
"""
import json, os, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import edicion as E
import dibujos as D
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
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
g.ASK_HOOK = lambda text, options: (options[0][0], [], False, False)
SAVE_TO = []
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (SAVE_TO.pop(0) if SAVE_TO else "", ""))
TMP = tempfile.mkdtemp(prefix="firu35_")
SRC = "v35.mp4"                       # negro, 320×240, 24 cps, 72 cuadros, con audio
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

def seek_frame(w, k):
    w.player.pause = True
    w.player.seek(w.doc.time_of_global_frame(k), "absolute+exact")

def at_frame(w, k):
    for _i in range(60):                 # recién recargada la película, mpv puede no aceptar (o perder) el salto
        try:
            seek_frame(w, k)
        except SystemError:
            yield 150
            continue
        yield from wait(lambda: w.doc.global_frame(w.position()) == k, 1500)
        if w.doc.global_frame(w.position()) == k:
            break
    yield 250
    w._draw_state = None
    w._refresh_draw_ui()

RED = ("lapiz", "#ff0000", 0.06, ((0.1, 0.5), (0.3, 0.5)))       # raya gruesa: el píxel (64, 160) queda rojo
BLUE = ("lapiz", "#0000ff", 0.06, ((0.6, 0.2), (0.8, 0.2)))

def pixel(path, n, x=64, y=160):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{n}),format=rgb24,crop=1:1:{x}:{y}",
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return tuple(r.stdout[:3]) if len(r.stdout) >= 3 else None

def red(px):
    return px is not None and px[0] > 150 and px[1] < 90 and px[2] < 90

def script():
    g.STORE.data["time_mode"] = "cuadros"
    w = g.new_window(); w.show(); w.resize(900, 600)
    w.load_path(SRC)
    yield from wait(lambda: w.sized)
    yield 500
    w._set_notes_open(True)
    w.set_draw_mode(True)
    # --- CA-1: la fila del panel
    yield from at_frame(w, 10)
    w.add_op(RED)
    key = w._draw_key()
    yield 300
    w._refresh_draw_ui()
    p = w.notes
    check("CA-1 el panel tiene «Dura [N] cuadros ☐ Hasta el final» y empieza en 1",
          p.dur_frames.isEnabled() and p.dur_frames.value() == 1 and not p.dur_clip.isChecked()
          and p.dur_clip.text() == "Hasta el final")
    n_undo = len(w.doc.undo_stack)
    p.dur_frames.setValue(10)
    yield 200
    check("CA-1 cambiar el número cambia la duración (un paso de deshacer)",
          w.doc.drawings[key].cuadros == 10 and len(w.doc.undo_stack) == n_undo + 1)
    check("CA-7 el mínimo dice «al menos»", any("al menos" in x.text() for x in p.findChildren(g.QLabel)))
    # --- CA-3: dibujar sobre un cuadro cubierto suma al mismo dibujo; cruces
    yield from at_frame(w, 15)
    check("CA-3 parado en el 15 se ve el dibujo del 10", w.layer.drawing is w.doc.drawings[key])
    w.add_op(RED)
    check("CA-3 dibujar en el 15 suma al mismo dibujo", len(w.doc.drawings) == 1 and len(w.doc.drawings[key].ops) == 2)
    w.undo()
    yield from at_frame(w, 25)
    w.add_op(BLUE)
    k2 = w._draw_key()
    yield 300
    w._refresh_draw_ui()                     # el panel muestra el dibujo nuevo (como lo ve el usuario)
    w.notes.dur_frames.setValue(10)          # 25..34
    yield 100
    w._set_drawing(key, w.doc.drawings[key].con_duracion(20))       # 10..29: se cruza con el azul
    yield from at_frame(w, 27)
    check("CA-3 dos dibujos que se pisan: se ven los dos y el de arriba es el que empieza después",
          w.layer.drawing is w.doc.drawings[k2] and w.layer.below == [w.doc.drawings[key]] and w._draw_key() == k2)
    # --- CA-6: línea de tiempo, lista y Ctrl+→
    check("CA-6 la línea de tiempo tiene una raya por dibujo largo", len(w.timeline.spans) == 2, str(w.timeline.spans))
    texts = [w.notes.list.item(i).text() for i in range(w.notes.list.count())]
    check("CA-6 la lista dice «cuadros 11–30 · nota»", texts and texts[0].startswith("cuadros 11–30") and
          texts[1].startswith("cuadros 26–35"), str(texts))
    yield from at_frame(w, 12)
    w.jump_drawing(1)
    yield from wait(lambda: w.doc.global_frame(w.position()) == 25, 3000)
    check("CA-6 Ctrl+→ salta al inicio del dibujo siguiente", w.doc.global_frame(w.position()) == 25)
    # --- CA-4: cortes
    w._set_drawing(k2, None)
    w.set_draw_mode(False)
    yield from at_frame(w, 14)
    w.mark_in(); yield from at_frame(w, 15); w.mark_out()
    w.delete()
    yield from wait(lambda: w.doc.total_frames() == 70)
    yield from at_frame(w, 12)
    check("CA-4 pegado a la imagen: 20 cuadros menos 2 borrados se ven 18, y el panel dice «(20 en el original)»",
          w.notes.dur_frames.value() == 18 and w.notes.dur_orig.isVisible()
          and "20 en el original" in w.notes.dur_orig.text(), f"{w.notes.dur_frames.value()} {w.notes.dur_orig.text()}")
    p.dur_frames.setValue(19)
    yield 200
    a1 = w.doc.drawings[key].cuadros
    w._refresh_draw_ui()
    p.dur_frames.setValue(18)
    yield 200
    check("revisión: con cuadros borrados, la flechita suma o resta de a uno (21, después 20)",
          a1 == 21 and w.doc.drawings[key].cuadros == 20, f"{a1} {w.doc.drawings[key].cuadros}")
    pd = g.PrefsDialog(w)
    i = pd.c_longcuts.findData("cuadros")
    check("CA-4 Preferencias → Edición tiene «Los dibujos largos, al cortar cuadros»", i >= 0)
    pd.c_longcuts.setCurrentIndex(i)
    pd._save() if hasattr(pd, "_save") else pd.accept()
    yield 200
    check("CA-4 eligiendo «mantienen su cantidad» vuelve a verse 20", E.Doc.long_mode == "cuadros"
          and w.doc.drawing_spans()[0][1] - w.doc.drawing_spans()[0][0] == 20)
    g.STORE.data["long_cuts"] = "imagen"; g.apply_note_frames()
    # --- CA-5: cortar 5 cuadros del medio del dibujo y pegarlos al principio
    w.doc.change_drawings({key: w.doc.drawings[key].con_duracion(20)})
    yield from at_frame(w, 20)
    w.mark_in(); yield from at_frame(w, 24); w.mark_out()
    w.cut()
    yield from wait(lambda: w.doc.total_frames() == 65)
    yield from at_frame(w, 0)
    w.paste()
    yield from wait(lambda: w.doc.total_frames() == 70)
    yield 300
    spans = w.doc.drawing_spans()
    check("CA-5 lo pegado al principio trae su pedazo del dibujo (5 cuadros, del 0 al 4)",
          spans and spans[0][0] == 0 and spans[0][1] == 5, str([(a, b) for a, b, *_r in spans]))
    # --- CA-5b (Juan Manuel, 11/12): copiar sin cortar también lleva el pedazo del dibujo, como copia independiente
    yield from at_frame(w, 1)
    w.mark_in(); yield from at_frame(w, 2); w.mark_out()
    w.copy()
    w.clear_selection()              # 3.6: con el tramo marcado, pegar lo reemplazaría (REQ-36-B1)
    n_before = len(w.doc.drawings)
    k0 = spans[0][2]
    yield from at_frame(w, 40)
    w.paste()
    yield from wait(lambda: w.doc.total_frames() == 72)
    yield 300
    new = [sp for sp in w.doc.drawing_spans() if sp[2] not in (k0, key)]
    ok = len(w.doc.drawings) == n_before + 1 and new and new[0][1] - new[0][0] == 2 and new[0][0] == 40
    if ok:
        w._set_drawing(new[0][2], new[0][3].con_trazo(BLUE))
    check("CA-5 copiar y pegar lleva el pedazo del dibujo (2 cuadros) y la copia es independiente",
          ok and len(w.doc.drawings[k0].ops) == len(new[0][3].ops), str([(a, b) for a, b, *_r in w.doc.drawing_spans()]))
    # --- CA-7: exportar con el dibujo durante sus cuadros (la película entera de nuevo)
    w.doc.modified = False; w.doc.drawings_dirty = False
    w.load_path(SRC)
    yield from wait(lambda: w.doc.total_frames() == 72 and not w.doc.drawings)
    yield 800
    w.doc.change_drawings({w.doc.key_at_frame(10): D.Dibujo((RED,), "diez cuadros").con_duracion(10)})
    yield 200
    mp4 = os.path.join(TMP, "largo.mp4")
    done = []
    w._run_export("h264", mp4, on_success=lambda: done.append(1), success_message=False,
                  overlay_choice=(True, "subtitulos"))
    yield from wait(lambda: done)
    px = {n: pixel(mp4, n) for n in (9, 10, 19, 20)}
    check("CA-7 el dibujo se ve en los cuadros 10 a 19 y no en el 9 ni en el 20",
          not red(px[9]) and red(px[10]) and red(px[19]) and not red(px[20]), str(px))
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "s:0", "-show_entries",
                                   "packet=pts_time,duration_time,size", "-of", "json", mp4],
                                  capture_output=True, text=True).stdout or "{}")
    ev = [(float(q["pts_time"]), float(q.get("duration_time", 0))) for q in j.get("packets", []) if int(q.get("size", 0)) > 2]
    check("CA-7 el subtítulo dura lo mismo que el dibujo (10 cuadros)", len(ev) == 1 and abs(ev[0][1] - 10 / 24) < 0.003,
          str(ev))
    # --- CA-8: .mkv (ida y vuelta con la duración) y exportar sólo los dibujos
    fd = os.path.join(TMP, "solo.firudibujos")
    SAVE_TO.append(fd)
    w.export_drawings_file()
    _m, items = D.importar(fd)
    check("CA-8 exportar sólo los dibujos guarda la duración", [(k, d.cuadros) for k, d in items] == [(10, 10)], str(items))
    mkv = os.path.join(TMP, "con dibujos.mkv")
    SAVE_TO.append(mkv)
    r = w.save_default()
    yield from wait(lambda: w.doc.firu_mkv and os.path.exists(mkv))
    yield 1000
    ds = list(w.doc.drawings.values())
    check("CA-8 guardar .mkv y volver a abrirlo: el dibujo sigue durando 10", r == "async" and len(ds) == 1
          and ds[0].cuadros == 10 and w.doc.drawing_spans()[0][0] == 10, str([(d.cuadros) for d in ds]))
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
print(f"B35 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
