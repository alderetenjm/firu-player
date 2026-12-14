"""3.6 beta: la nota (Tab, Enter), «Hasta el final», el aviso y la marca del modo dibujo, pegar que reemplaza, copiar
los dibujos de un tramo y la bitácora. Criterios: docs/specs/2026-12-3.6/SPEC.md (CA-A1..A6, CA-B1..B3).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_36.py   → "B36 OK n/n"
"""
import os, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import diagnostico
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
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
LOG = []
diagnostico.TRACE = lambda *what: LOG.append(" ".join(str(x) for x in what))
BEEPS = []
QApplication.beep = staticmethod(lambda: BEEPS.append(1))
SRC = "v36.mp4"                       # negro, 320×240, 24 cps, 72 cuadros, con audio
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

def at_frame(w, k):
    for _i in range(60):
        try:
            w.player.pause = True
            w.player.seek(w.doc.time_of_global_frame(k), "absolute+exact")
        except SystemError:
            yield 150
            continue
        yield from wait(lambda: w.doc.global_frame(w.position()) == k, 1500)
        if w.doc.global_frame(w.position()) == k:
            break
    yield 250
    w._draw_state = None
    w._refresh_draw_ui()

def mark(w, ka, kb):
    """Marcar los cuadros [ka, kb)."""
    w._set_sel(max(0.0, (ka - 0.5) / 24), min(w.doc.duration, (kb - 0.5) / 24))   # como I y O: entre cuadros

RED = ("lapiz", "#ff0000", 0.06, ((0.1, 0.5), (0.3, 0.5)))

def focus_note(w):
    w.activateWindow()
    w.notes.edit.setFocus()
    app.processEvents()

def script():
    g.STORE.data["time_mode"] = "cuadros"
    w = g.new_window(); w.show(); w.resize(900, 600)
    w.load_path(SRC)
    yield from wait(lambda: w.sized)
    yield 500
    w._set_notes_open(True)
    w.set_draw_mode(True)
    yield from at_frame(w, 10)
    w.add_op(RED)
    key = w._draw_key()
    yield 300
    w._refresh_draw_ui()
    p = w.notes
    # --- CA-A1: Tab en la nota
    focus_note(w)
    yield 100
    QTest.keyClicks(p.edit, "hola")
    QTest.keyClick(p.edit, Qt.Key_Tab)
    yield 300
    check("CA-A1 Tab en la nota: se guarda sin tabulador, sale de la nota y cambia el modo",
          w.doc.drawings[key].nota == "hola" and not p.edit.hasFocus() and not w.draw_mode,
          repr((w.doc.drawings[key].nota, p.edit.hasFocus(), w.draw_mode)))
    w.set_draw_mode(True)
    g.STORE.data.setdefault("shortcuts", {})["modo_dibujo"] = ["F2"]
    w.apply_shortcuts()
    yield 100
    focus_note(w)
    QTest.keyClicks(p.edit, " y")
    QTest.keyClick(p.edit, Qt.Key_F2)
    yield 300
    check("CA-A1 con el atajo cambiado a F2, F2 hace lo mismo (y Tab no escribe)",
          w.doc.drawings[key].nota == "hola y" and not w.draw_mode, repr((w.doc.drawings[key].nota, w.draw_mode)))
    g.STORE.data["shortcuts"].pop("modo_dibujo")
    w.apply_shortcuts()
    w.set_draw_mode(True)
    yield 100
    # --- CA-A2: Enter / Shift+Enter
    focus_note(w)
    p.edit.moveCursor(p.edit.textCursor().MoveOperation.End)
    QTest.keyClick(p.edit, Qt.Key_Return, Qt.ShiftModifier)
    QTest.keyClicks(p.edit, "chau")
    QTest.keyClick(p.edit, Qt.Key_Return)
    yield 300
    check("CA-A2 Shift+Enter hace otro renglón y Enter termina la nota (sale y queda guardada)",
          w.doc.drawings[key].nota == "hola y\nchau" and not p.edit.hasFocus() and w.draw_mode,
          repr((w.doc.drawings[key].nota, p.edit.hasFocus(), w.draw_mode)))
    # --- CA-A3 / CA-A6
    check("CA-A3 la casilla dice «Hasta el final»", p.dur_clip.text() == "Hasta el final", p.dur_clip.text())
    lab = p.frames_lab
    need = lab.heightForWidth(lab.width()) if lab.wordWrap() else lab.sizeHint().height()
    fits = lab.fontMetrics().horizontalAdvance(lab.text()) <= lab.width() or (lab.wordWrap() and lab.height() >= need)
    check("CA-A6 «Al exportar, cada nota dura al menos» se lee entero", lab.isVisible() and fits,
          f"ancho {lab.width()} alto {lab.height()} necesita {need}")
    # --- CA-A5: la marca
    yield from at_frame(w, 40)
    w.layer.update()
    yield 200
    img = w.layer.grab().toImage()
    r = w.layer.video_rect().intersected(w.layer.rect().toRectF())
    dpr = img.devicePixelRatio()
    def px(x, y):
        return QColor(img.pixel(int(x * dpr), int(y * dpr)))
    def is_red(c):
        return c.red() > 200 and c.green() < 80 and c.blue() < 80
    check("CA-A5 en modo dibujo hay un borde rojo alrededor de la imagen",
          is_red(px(r.left() + 1, r.center().y())) and is_red(px(r.center().x(), r.bottom() - 1)),
          str(px(r.left() + 1, r.center().y()).getRgb()))
    g.STORE.data["draw_mark"] = "punto"
    w.apply_prefs()
    yield 200
    img = w.layer.grab().toImage()
    check("CA-A5 con «punto», un punto rojo en la esquina y sin borde",
          is_red(px(r.right() - 17, r.top() + 17)) and not is_red(px(r.left() + 1, r.center().y())))
    g.STORE.data["draw_mark"] = "borde"
    w.apply_prefs()
    w.set_draw_mode(False)
    yield 200
    img = w.layer.grab().toImage()
    check("CA-A5 fuera de modo dibujo no hay marca", not is_red(px(r.left() + 1, r.center().y())))
    # --- CA-A4: el aviso
    w.set_draw_mode(True)
    yield from at_frame(w, 40)
    BEEPS.clear()
    w.delete()
    yield 400
    check("CA-A4 Supr sin dibujo en modo dibujo: suena y baja la barrita «Estás en modo dibujo»",
          len(BEEPS) == 1 and w.warn_bar.isVisible() and "modo dibujo" in w.warn_bar.lbl.text())
    check("CA-A4 la película no cambió (en modo dibujo Supr no borra cuadros)", w.doc.total_frames() == 72)
    yield 3200
    check("CA-A4 la barrita se va sola a los 3 s", not w.warn_bar.isVisible())
    w.paste()
    yield 300
    check("CA-A4 Ctrl+V sin dibujos copiados también avisa", len(BEEPS) == 2 and w.warn_bar.isVisible())
    w.warn_bar.b_never.click()
    yield 200
    w.copy()
    yield 300
    check("CA-A4 «No volver a mostrar»: queda sólo el sonido", g.pref("draw_warn") == "sonido" and len(BEEPS) == 3
          and not w.warn_bar.isVisible())
    # --- CA-B1: pegar que reemplaza
    w.set_draw_mode(False)
    w._set_drawing(key, None)
    yield 200
    orig = [(s.path, s.start, s.end, s.uid) for s in w.doc.segments]
    mark(w, 0, 5)
    w.copy()
    mark(w, 20, 30)
    yield from at_frame(w, 50)
    w.paste()
    yield from wait(lambda: w.doc.total_frames() == 67, 5000)
    yield 500
    k20 = w.doc.key_at_frame(20)
    check("CA-B1 pegar con un tramo marcado lo reemplaza (72 − 10 + 5 = 67 cuadros)", w.doc.total_frames() == 67,
          str(w.doc.total_frames()))
    check("CA-B1 lo pegado está donde empezaba el tramo y nada queda marcado",
          k20 is not None and k20[0] != orig[0][3] and k20[1] == 0 and w.doc.key_at_frame(25) == (orig[0][3], 30)
          and w.sel is None and w.doc.global_frame(w.position()) == 20, repr((k20, w.doc.key_at_frame(25), w.sel)))
    w.undo()
    yield 500
    check("CA-B1 un Ctrl+Z vuelve todo", [(s.path, s.start, s.end, s.uid) for s in w.doc.segments] == orig)
    # --- CA-B2: copiar los dibujos de un tramo en modo dibujo y pegarlos en otra ventana
    w.set_draw_mode(True)
    yield from at_frame(w, 10)
    w.add_op(RED)
    w._note_edited(w._draw_key(), "diez")
    yield from at_frame(w, 14)
    w.add_op(RED)
    w._note_edited(w._draw_key(), "catorce")
    yield from at_frame(w, 20)
    w.add_op(RED)                                # fuera del tramo
    mark(w, 8, 16)
    w.copy()
    w2 = g.new_window(); w2.show(); w2.resize(900, 600)
    w2.load_path(SRC)
    yield from wait(lambda: w2.sized)
    yield 500
    w2.set_draw_mode(True)
    yield from at_frame(w2, 30)
    w2.paste()
    yield 300
    got = sorted((a, d.nota) for a, _k, d in w2.doc.visible_drawings())
    check("CA-B2 en modo dibujo, Ctrl+C del tramo y Ctrl+V en el cuadro 30 de otra ventana: dibujos en 30 y 34",
          got == [(30, "diez"), (34, "catorce")], str(got))
    check("CA-B2 la película no cambia de largo y no lleva el video", w2.doc.total_frames() == 72
          and len(w2.doc.segments) == 1)
    w2.undo()
    yield 200
    check("CA-B2 pegar los dibujos es un solo paso de deshacer", not w2.doc.drawings)
    # --- CA-B3: bitácora
    text = "\n".join(LOG)
    want = ["copiar: modo dibujo tramo cuadros 8–15", "pegar: modo video reemplaza el tramo cuadros 20–29",
            "deshacer: modo video", "pegar: modo dibujo", "modo dibujo: no se puede borrar"]
    check("CA-B3 la bitácora anota copiar, pegar, borrar y deshacer con el modo y el tramo",
          all(x in text for x in want), str([x for x in want if x not in text]))
    ed = os.path.join(tempfile.mkdtemp(prefix="firu36_"), "Demo 1.firuedit")
    w.doc.save_edit(ed)
    LOG.clear()
    w.copy()
    check("CA-B3 la ventana de un .firuedit se anota con su nombre", any("[Demo 1.firuedit cuadro" in x for x in LOG),
          LOG[-1] if LOG else "")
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
print(f"B36 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
