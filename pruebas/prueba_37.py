"""3.7 beta: notas como subtítulo al reproducir, Enter en las casillas, recorte (cifras, candados, vista previa, «Crop»),
la ventana se ajusta al girar y recortar, Preferencias entra en la pantalla y el panel de notas.
Criterios: docs/requisitos/REQUISITOS-3.7.md.
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_37.py   → "B37 OK n/n"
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

import idioma
import recorte as RC
import sonido
from PySide6.QtCore import QPointF, QPoint
from PySide6.QtGui import QImage, QWheelEvent
from PySide6.QtWidgets import QScrollArea, QPushButton

def typed(sp, text, key=Qt.Key_Return):
    """Escribir en una casilla como a mano y apretar Enter."""
    sp.window().activateWindow()
    sp.setFocus()
    app.processEvents()
    sp.selectAll()
    QTest.keyClicks(sp, text)
    if key is not None:
        QTest.keyClick(sp, key)
    app.processEvents()

def script():
    g.STORE.data["time_mode"] = "cuadros"
    g.STORE.data["rot_size"] = "seguir"
    TMP = tempfile.mkdtemp(prefix="firu37_")
    w = g.new_window(); w.show()
    w.load_path(SRC)
    yield from wait(lambda: w.sized)
    yield 500
    # --- REQ-37-01: notas de 1 cuadro, al reproducir
    NOTES = {10: "diez", 30: "treinta", 50: "cincuenta"}
    import dibujos as D
    for k, t in NOTES.items():
        w._set_drawing(w.doc.key_at_frame(k), D.Dibujo((RED,), t, 1.0))
    done = []
    out = os.path.join(TMP, "notas.mp4")
    w._run_export("h264", out, on_success=lambda: done.append(1), success_message=False,
                  overlay_choice=(True, "subtitulos"))
    yield from wait(lambda: done)
    x = g.new_window(); x.show(); x.load_path(out)
    yield from wait(lambda: x.sized)
    yield 600
    yield from at_frame(x, 30)
    on = x.sub_lbl.isVisible() and x.sub_lbl.text()
    yield from at_frame(x, 31)
    check("REQ-37-01 en pausa la nota se ve sólo en su cuadro", on == "treinta" and not x.sub_lbl.isVisible(), repr(on))
    seen = {}
    yield from at_frame(x, 0)
    x.player.pause = False
    t0 = time.monotonic()
    while time.monotonic() - t0 < 6 and not x.at_end():
        if x.sub_lbl.isVisible():
            seen.setdefault(x.sub_lbl.text(), []).append(time.monotonic())
        yield 20
    long = {k: round(v[-1] - v[0], 2) for k, v in seen.items()}
    check("REQ-37-01 al reproducir se ven todas las notas de 1 cuadro, un rato cada una", sorted(seen) == sorted(NOTES.values())
          and all(0.4 < v < 1.6 for v in long.values()), str(long))
    x.player.pause = True
    x.close()
    # --- REQ-37-02 / 09: panel de notas
    w.set_draw_mode(True)
    w._set_notes_open(True)
    yield from at_frame(w, 10)
    p = w.notes
    typed(p.dur_frames, "12")
    yield 300
    w._refresh_draw_ui()
    c = p.dur_clip
    check("REQ-37-02 «Hasta el final» en su propio renglón, con lugar de sobra", c.isVisible()
          and c.y() > p.dur_frames.geometry().bottom() and c.width() >= c.sizeHint().width() * 1.5,
          f"{c.geometry().getRect()} pide {c.sizeHint().width()}")
    rows = [p.list.item(i).text() for i in range(p.list.count())]
    check("REQ-37-09 el rango va sin «cuadros»", rows[0].startswith("11–22  ·  diez"), str(rows))
    check("REQ-37-04 Enter en la duración del panel confirma y suelta la casilla", not p.dur_frames.hasFocus()
          and w.doc.drawings[w.doc.key_at_frame(10)].cuadros == 12)
    w._set_notes_open(False)
    w.set_draw_mode(False)
    # --- REQ-37-03: la marca se pinta al entrar, sin abrir ningún panel
    LOG.clear()
    w.set_draw_mode(True)
    yield 1200
    check("REQ-37-03 al entrar en modo dibujo la marca se pinta y queda en la bitácora",
          any("marca de modo dibujo: pintada" in l for l in LOG), str(LOG[-2:]))
    w.set_draw_mode(False)
    yield 200
    # --- REQ-37-04/05/06: la ventanita de recortar
    dlg = RC.CropDialog(854, 482, None, w)
    dlg.show()
    yield 200
    typed(dlg.s["izq"], "120")
    check("REQ-37-04 Enter en Recortar confirma el número y no cierra", dlg.isVisible() and dlg.value() == (120, 0, 0, 0),
          str(dlg.value()))
    typed(dlg.s["arriba"], "500")
    m = dlg.max_lbl["arriba"].text()
    check("REQ-37-05 se escriben 3 cifras arriba; si se pasa, baja al máximo y lo dice", dlg.s["arriba"].value() == 466
          and "466" in m, f"{dlg.s['arriba'].value()} {m!r}")
    typed(dlg.s["der"], "1234", None)
    check("REQ-37-05 se pueden escribir 4 cifras", "1234" in dlg.s["der"].text(), dlg.s["der"].text())
    QTest.keyClick(dlg.s["der"], Qt.Key_Return)
    check("REQ-37-05 …y queda el máximo contando el otro lado", dlg.s["der"].value() == 854 - 16 - 120, str(dlg.s["der"].value()))
    dlg.set_crop(None)
    dlg.lock_v.setChecked(True)
    typed(dlg.s["abajo"], "9999")
    check("REQ-37-05 con el candado, los dos lados quedan iguales y entran", dlg.s["arriba"].value() == dlg.s["abajo"].value() == 232
          and dlg.value() == (0, 0, 232, 232), str(dlg.value()))
    check("REQ-37-06 cada candado dice qué lados junta", "↕" in dlg.lock_v.text() and "↔" in dlg.lock_h.text()
          and dlg.lock_v.text() != dlg.lock_h.text())
    dlg.close()
    idioma.set_language("en")
    dlg = RC.CropDialog(854, 482, None, w)
    en = (dlg.b_ok.text(), dlg.windowTitle(), g._("Girar, espejar y recortar"), g._("Recortar a la selección"))
    idioma.set_language("es")
    dlg.close()
    check("REQ-37-06 en inglés el botón dice «Crop» (y recortar el largo sigue siendo «Trim»)",
          en == ("Crop", "Crop", "Rotate, flip and crop", "Trim to selection"), str(en))
    check("REQ-37-07 el menú se llama «Girar, espejar y recortar» y tiene «Recortar bordes…»",
          w.rotate_menu.title() == "Girar, espejar y recortar"
          and any(a.text() == "Recortar bordes…" for a in w.rotate_menu.actions()))
    # --- REQ-37-04: ecualizador y Preferencias
    eq = sonido.EqDialog({}, 0, w)
    eq.eq["on"] = True
    eq.eq["bands"][0] = 5.0
    eq._load()
    eq.show()
    yield 200
    got = []
    eq.general_delay_changed.connect(got.append)
    typed(eq.s_general, "250")
    check("REQ-37-04 Enter en el desfase sólo confirma los ms", got == [250] and eq.eq["on"] and eq.eq["bands"][0] == 5.0
          and eq.isVisible(), f"{got} {eq.eq['on']} {eq.eq['bands'][0]}")
    eq.close()
    pd = g.PrefsDialog(w)
    pd.show()
    pd.tabs.setCurrentIndex(1)
    yield 200
    typed(pd.s_undo, "150")
    check("REQ-37-04 Enter en una casilla de Preferencias no cierra la ventana", pd.isVisible() and pd.s_undo.value() == 150)
    # --- REQ-37-08: Preferencias
    areas = pd.findChildren(QScrollArea)
    ok = next(b for b in pd.findChildren(QPushButton) if b.text() == "Aceptar")
    avail = w.screen().availableGeometry()
    pd.resize(pd.width(), 5000)
    yield 200
    bottom = ok.mapTo(pd, QPoint(0, ok.height())).y()
    check("REQ-37-08 Preferencias no pasa del alto de la pantalla y «Aceptar» queda adentro", pd.height() <= avail.height()
          and bottom <= pd.height() and len(areas) >= 4, f"{pd.height()} de {avail.height()}, botón hasta {bottom}")
    pd.resize(pd.width(), 420)
    yield 200
    a = pd.tabs.currentWidget()
    check("REQ-37-08 en una pantalla baja entra y se llega a todo con la barra", pd.height() == 420
          and a.verticalScrollBar().maximum() > 0 and a.widget().width() <= a.viewport().width(), str(pd.height()))
    pd.setFocus()
    v0 = pd.c_fit.currentIndex()
    c = pd.c_fit
    ev = QWheelEvent(QPointF(5, 5), QPointF(c.mapToGlobal(QPoint(5, 5))), QPoint(0, -120), QPoint(0, -120), Qt.NoButton,
                     Qt.NoModifier, Qt.NoScrollPhase, False)
    s0 = a.verticalScrollBar().value()
    app.sendEvent(c, ev)
    check("REQ-37-08 la rueda sobre una lista baja la pestaña y no cambia la opción", c.currentIndex() == v0
          and a.verticalScrollBar().value() > s0, f"{v0}->{c.currentIndex()} {s0}->{a.verticalScrollBar().value()}")
    pd.close()
    # --- REQ-37-10: la vista previa no agranda
    def shown(win):
        r = win.layer.video_rect()
        return r.width() / win.doc.full_size()[0] if win.layer.crop_preview else r.width() / win.doc.frame_size()[0]
    w.resize(700, 525)
    yield 300
    size0, sc0 = w.size(), shown(w)
    w.preview_crop((60, 60, 0, 40))
    yield 400
    r = w.layer.video_rect()
    check("REQ-37-10 al elegir el recorte la imagen y la ventana no cambian de tamaño", w.size() == size0
          and abs(shown(w) - sc0) < 0.01 and w.doc.crop is None and w.player.dwidth == 320, f"{size0} {w.size()}")
    img2 = QImage(w.layer.size(), QImage.Format_ARGB32_Premultiplied)
    img2.fill(Qt.white)
    w.layer.render(img2, QPoint(), w.layer.rect(), g.QWidget.RenderFlag(0))
    def lum(ix, iy):
        return img2.pixelColor(int(r.left() + ix * r.width() / 320), int(r.top() + iy * r.height() / 240)).lightness()
    check("REQ-37-10 lo que se saca se ve oscurecido y lo demás no", lum(20, 100) < 110 and lum(160, 225) < 110
          and lum(160, 100) > 240, f"{lum(20, 100)} {lum(160, 225)} {lum(160, 100)}")
    # --- REQ-37-11: la ventana se ajusta y la imagen queda a la misma escala
    w.end_crop_preview()
    yield 300
    # 1200×900, o lo que entre: la pantalla del Windows de Actions es de 1024×768
    avail = w.screen().availableGeometry()
    u = min(300, int(avail.width() * 0.93 / 4), int(avail.height() * 0.93 / 3)) // 4 * 4
    big, small = (4 * u, 3 * u), (3 * u, 3 * u * 3 // 4)
    w.resize(*big)
    yield 400
    sc = shown(w)
    w.set_crop((40, 40, 0, 60))
    yield from wait(lambda: w.player.dwidth == 240, 8000)
    yield 400
    check("REQ-37-11 al recortar, la ventana se achica desde los bordes y la imagen sigue a la misma escala",
          (w.video.width(), w.video.height()) == small and abs(shown(w) - sc) < 0.02,
          f"{w.video.size().toTuple()} escala {sc:.2f} → {shown(w):.2f}")
    w.preview_crop(w.doc.crop)
    yield 500
    check("REQ-37-10 si ya estaba recortado se ve entero, a la misma escala", abs(w.layer.video_rect().width() / 320 - sc) < 0.02
          and w.player.dwidth == 320, f"{w.layer.video_rect().width() / 320:.2f}")
    w.end_crop_preview()
    yield 500
    check("REQ-37-10 cancelar vuelve a como estaba", (w.video.width(), w.video.height()) == small
          and w.player.dwidth == 240 and w.doc.crop == (40, 40, 0, 60), f"{w.video.size().toTuple()}")
    w.undo()
    yield from wait(lambda: w.player.dwidth == 320, 8000)
    yield 300
    check("REQ-37-11 deshacer el recorte devuelve el tamaño de la ventana", (w.width(), w.height()) == big, str(w.size().toTuple()))
    w.transform("girar", 90)
    yield 700
    tall = w.size().toTuple()
    avail = w.screen().availableGeometry()
    inside = avail.contains(w.frameGeometry())
    check("REQ-37-11 al girar 90° la ventana queda vertical y entra en la pantalla", w.video.height() > w.video.width()
          and abs(w.width() - max(g.MIN_W, w.height() * 3 / 4)) <= 1
          and inside, f"{tall} {w.frameGeometry().getRect()}")
    w.transform("girar", 90)
    yield 700
    check("REQ-37-11 al girar otra vez vuelve al tamaño del principio", (w.width(), w.height()) == big, str(w.size().toTuple()))
    w.showMaximized()
    yield 600
    m0 = w.size()
    w.transform("girar", 90)
    yield 600
    check("REQ-37-11 maximizada no se toca", w.isMaximized() and w.size() == m0)
    for y in list(g.WINDOWS):
        y.doc.modified = False
        y.doc.drawings_dirty = False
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
print(f"B37 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
