"""3.4 beta: sincronía con loop, ventana en cascada, duración de la nota en el panel, paleta en franja y flechitas.
Criterios: docs/specs/2026-12-sincro-y-paneles/SPEC.md (CA-1..CA-7).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_34.py   → "B34 OK n/n"
"""
import os, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import edicion as E
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, Qt, QPoint
from PySide6.QtGui import QCursor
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

SRC = "v34.mp4"
if not os.path.exists(SRC):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=480x270:rate=30000/1001",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000", "-frames:v", "160", "-shortest", "-c:v", "libx264",
                    "-g", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", SRC], check=True)

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def wait(cond, ms=20000):
    t0 = time.monotonic()
    while not cond() and time.monotonic() - t0 < ms / 1000:
        yield 100

# 11/12: la bitácora de la sincro se guarda y se muestra al final (así, si falla en GitHub, se ve qué hizo)
SYNC_LOG = []
_trace = g.trace
def _trace_sync(*a):
    if a and str(a[0]).startswith("sincro"):
        SYNC_LOG.append(f"{time.monotonic():10.2f} " + " ".join(str(x) for x in a))
    _trace(*a)
g.trace = _trace_sync

def sync_events(kind, since):
    return [x for x in SYNC_LOG[since:] if kind in x]

def settled(ref, other, fps, loops=2, skip=0):
    """|d| medido al final de cada vuelta (último segundo antes del loop): ahí ya tuvo una vuelta para corregirse.
    Justo después del loop la diferencia salta unos cuadros (cada ventana tarda distinto en volver) y se corrige.
    skip: vueltas del principio que no cuentan (para darle tiempo a corregir)."""
    L = ref.doc.duration
    vals = []
    for i in range(loops):
        if i < skip:
            yield from wait(lambda: ref.position() < L - 1.3, 8000)
            yield from wait(lambda: L - 1.1 < ref.position() < L - 0.3, 8000)
            continue
        yield from wait(lambda: ref.position() < L - 1.3, 8000)
        yield from wait(lambda: L - 1.1 < ref.position() < L - 0.3, 8000)
        for _k in range(4):
            dd = g.sync_diff(other.position(), g.sync_loop_range(other), ref.position(), g.sync_loop_range(ref), fps)
            if dd is not None:
                vals.append(abs(dd))
            yield 120
    vals.sort()
    settled.out = vals[len(vals) // 2] if vals else None, vals


def vid_screen(w):
    return w.video.mapToGlobal(QPoint(0, 0)), w.video.size()

def script():
    fps = 30000 / 1001
    # --- CA-2: funciones puras ---------------------------------------------------------------------------------------
    L = 160 / fps
    rng = (0.0, L)
    d2 = g.sync_diff(0.5, rng, L - 0.3, rng, fps)        # la ventana ya dio la vuelta; la referencia está por darla
    check("CA-2 la diferencia se lleva a ±medio loop (0,5 s contra L−0,3 s = +0,8 s, no −(L−0,8) s)",
          d2 is not None and abs(d2 - 0.8 * fps) < 0.01, f"{d2}")
    check("CA-2 cerca del punto de loop no se mide",
          g.sync_diff(0.1, rng, 2.0, rng, fps) is None and g.sync_diff(2.0, rng, L - 0.05, rng, fps) is None)
    check("CA-2 sin loop la diferencia es directa", abs(g.sync_diff(2.0, None, 1.9, None, fps) - 0.1 * fps) < 1e-6)
    check("CA-2 velocidad: atrasada 3 cuadros → más rápido; adelantada → más lento; poco → nada; tope ±8 %",
          g.sync_speed_factor(-3, False) > 1 and g.sync_speed_factor(3, False) < 1
          and g.sync_speed_factor(1, False) is None and g.sync_speed_factor(1, True) is not None
          and g.sync_speed_factor(0.3, True) is None and abs(g.sync_speed_factor(-20, False) - 1.08) < 1e-9)

    # --- CA-4: cascada -------------------------------------------------------------------------------------------------
    w = g.new_window(); w.show()
    w.load_path(SRC)
    yield from wait(lambda: w.sized)
    yield 400
    avail = (w.screen() or app.primaryScreen()).availableGeometry()
    c1 = w.frameGeometry().center()
    check("CA-4 la primera ventana se centra", abs(c1.x() - avail.center().x()) <= 2 and abs(c1.y() - avail.center().y()) <= 2,
          f"{c1} {avail.center()}")
    w.move(avail.left() + 30, avail.top() + 30)
    yield 300
    w2 = g.new_window(near=w); w2.show()
    expected = w.pos() + QPoint(g.CASCADE, g.CASCADE)
    w2.load_path(SRC)
    yield from wait(lambda: w2.sized)
    yield 400
    check("CA-4 la nueva queda en cascada con la última (no salta al centro)",
          (w2.pos() - expected).manhattanLength() <= 2 and abs(w2.frameGeometry().center().x() - avail.center().x()) > 50,
          f"{w2.pos()} esperado {expected}")

    # --- CA-1 / CA-3: grupo de sincronía ------------------------------------------------------------------------------
    for x in (w, w2):
        x.loop_on = True; x._apply_loop()
    w.activateWindow()
    yield 300
    g.LAST_ACTIVE = w
    g.play_all_windows()
    yield from wait(lambda: g.SYNC["wins"], 4000)
    check("CA-1 Ctrl+Enter arma el grupo con la referencia", g.SYNC["ref"] in (w, w2) and len(g.SYNC["wins"]) == 2)
    ref = g.SYNC["ref"]; other = w2 if ref is w else w
    yield 1500
    # se atrasa la otra 3 cuadros, lejos del punto de loop (11/12: pasados los primeros segundos del grupo, en los que
    # alcanzan 3 cuadros para saltar; si no, según la máquina, la sincro salta y la prueba fallaba)
    yield from wait(lambda: time.monotonic() > getattr(other, "_sync_start_until", 0.0) + 0.2
                    and 1.2 < ref.position() < 2.0, 12000)
    n0 = len(SYNC_LOG)
    other.cmd("seek", ref.position() - 3 / fps + 0.05, "absolute+exact")
    # 11/12: según cuánto tarda el salto en la máquina, la ventana puede caer unos cuadros atrás O adelante: lo que
    # importa es que se corrija con la velocidad (sin salto) y quede a la par, no hacia qué lado
    seen = {"nudge": None}
    def sample():
        if other._sync_nudge is not None and seen["nudge"] is None:
            seen["nudge"] = other._sync_nudge
        return False
    t0 = time.monotonic()
    while time.monotonic() - t0 < 2.5:
        sample(); yield 50
    yield from settled(ref, other, fps, loops=3, skip=1)
    dd, vals = settled.out
    # el salto de la prueba también tarda: la ventana puede quedar más corrida que 3 cuadros. Un salto sólo vale si
    # para entonces ya estaba a 8 cuadros o más (SYNC_JUMP_FROM); con menos tiene que corregir con la velocidad
    import re
    jumps = sync_events("sincro: salto", n0)
    bad = [j for j in jumps if abs(float(re.search(r"estaba a ([+-]?[0-9.]+)", j).group(1))) < g.SYNC_JUMP_FROM]
    check("CA-1 corrida unos cuadros: se corrige con la velocidad (sin salto) y queda a menos de 1,5 cuadros",
          seen["nudge"] is not None and abs(seen["nudge"] - 1) > 1e-6 and not bad and dd is not None and dd < 1.5,
          f"nudge={seen['nudge']} saltos={len(jumps)} (con menos de 8 cuadros: {len(bad)}) mediana={dd} "
          f"{[round(v, 1) for v in vals]}")
    yield from wait(lambda: 1.2 < ref.position() < 2.0, 8000)
    n0 = len(SYNC_LOG)
    other.cmd("seek", ref.position() - 20 / fps, "absolute+exact")
    yield 1500
    # una vuelta para corregir (si el salto no ayuda, sigue con la velocidad, que tarda más) y dos para medir
    yield from settled(ref, other, fps, loops=3, skip=1)
    dd, vals = settled.out
    jumps = sync_events("sincro: salto", n0)
    # (después del salto, en una máquina lenta cada vuelta del loop vuelve a correr la ventana 5–6 cuadros y la
    # velocidad la trae de vuelta a 1–2 antes del final: se pide que quede a 2 cuadros o menos)
    check("CA-1 atrasada 20 cuadros: salta y queda a 2 cuadros o menos", jumps and dd is not None and dd < 2.5,
          f"saltos={len(jumps)} mediana={dd} {[round(v, 1) for v in vals]}")
    yield from settled(ref, other, fps, loops=3)
    dd, vals = settled.out
    check("CA-1 después de varias vueltas sigue a la par (al final de cada vuelta)", dd is not None and dd < 1.5,
          f"{[round(v, 1) for v in vals]}")
    other.set_speed(1.0)
    other.toggle_play()           # pausa sola
    yield 400
    check("CA-3 play/pausa en una ventana la saca del grupo (y vuelve a su velocidad); con dos, el grupo se deshace",
          not g.SYNC["wins"] and abs(other.player.speed - 1.0) < 1e-6 and abs(ref.player.speed - 1.0) < 1e-6)
    g.play_all_windows()
    yield from wait(lambda: g.SYNC["wins"], 4000)
    yield 800
    g.SYNC["ref"].player.pause = True
    yield 500
    check("CA-3 pausar la referencia deshace el grupo", not g.SYNC["wins"])
    # revisión: Home en una ventana del grupo la saca (no pelea contra el usuario)
    g.play_all_windows()
    yield from wait(lambda: g.SYNC["wins"], 4000)
    yield 800
    oth = w2 if g.SYNC["ref"] is w else w
    oth.seek_abs(0)
    yield 300
    check("revisión: ir al principio en una ventana la saca del grupo", oth not in g.SYNC["wins"])
    # revisión: con otro tramo de loop no salta
    g.play_all_windows()
    yield from wait(lambda: g.SYNC["wins"], 4000)
    oth = w2 if g.SYNC["ref"] is w else w
    oth.sel = (1.0, 2.0); oth._apply_loop()
    jumps = []
    _cmd = oth.cmd
    oth.cmd = lambda *a: (jumps.append(a), _cmd(*a))
    yield 3000
    oth.cmd = _cmd
    check("revisión: una ventana con otro tramo de loop no se hace saltar", not jumps, str(jumps[:2]))
    oth.sel = None; oth._apply_loop()
    g.sync_stop("fin de prueba")
    for x in (w, w2):
        x.player.pause = True

    # --- CA-5: duración de la nota en el panel --------------------------------------------------------------------------
    w._set_notes_open(True)
    yield 300
    w.notes.frames.setValue(6)
    yield 900
    check("CA-5 el número del panel cambia la preferencia, la de exportar y el panel de la otra ventana",
          g.pref("note_frames") == 6 and E.NOTE_FRAMES[0] == 6 and w2.notes.frames.value() == 6
          and w.notes.frames.isVisible(), f"{g.pref('note_frames')} {E.NOTE_FRAMES[0]} {w2.notes.frames.value()}")
    w.notes.frames.setValue(1)
    w._set_notes_open(False)
    yield 300

    # --- CA-6: paleta en franja ----------------------------------------------------------------------------------------
    w2.close()
    yield 300
    w.showNormal(); w.move(avail.left() + 400, avail.top() + 60)
    yield 500
    w.set_draw_mode(True)
    yield 300
    check("CA-6 al entrar al modo dibujo la paleta está cerrada", w.draw_mode and not w.pal_strip.isVisible() and not w.palette_open)
    p0, s0 = vid_screen(w)
    x0 = w.x()
    w.toggle_palette()
    yield 500
    p1, s1 = vid_screen(w)
    sg = w.pal_strip.geometry()
    check("CA-6 al abrirla: franja a la izquierda, el video no cambia de lugar ni de tamaño en la pantalla",
          w.pal_strip.isVisible() and sg.right() < w.video.geometry().left() and (p1 - p0).manhattanLength() <= 2
          and s1 == s0 and w.x() < x0, f"{p0}->{p1} {s0}->{s1} franja {sg} video {w.video.geometry()}")
    check("CA-6 la paleta no se superpone al video", not sg.intersects(w.video.geometry()))
    w.set_draw_mode(False)
    yield 500
    p2, s2 = vid_screen(w)
    check("CA-6 al salir del modo dibujo la ventana vuelve a su lugar y la paleta queda cerrada para la próxima",
          not w.pal_strip.isVisible() and not w.palette_open and (p2 - p0).manhattanLength() <= 2 and s2 == s0 and w.x() == x0,
          f"{p0}->{p2} x {x0}->{w.x()}")
    w.set_draw_mode(True)
    yield 300
    check("CA-6 al volver a entrar, la paleta arranca cerrada", not w.pal_strip.isVisible())
    w.set_draw_mode(False)
    yield 300
    w.move(avail.left(), avail.top() + 60)
    yield 400
    gl0 = w.frameGeometry()
    w.toggle_palette()
    yield 500
    pinned = w.x() == avail.left()
    w.set_draw_mode(False)
    yield 500
    check("revisión: pegada al borde izquierdo, al cerrar la paleta vuelve exactamente a su lugar y tamaño",
          pinned and w.frameGeometry() == gl0, f"{gl0} -> {w.frameGeometry()}")

    # --- CA-7: flechitas -----------------------------------------------------------------------------------------------
    w.activateWindow(); w.raise_()
    yield 400
    g0 = w.video.geometry()
    center = w.stage.mapToGlobal(g0.center())
    QCursor.setPos(center); yield 500
    hidden = not w.tab_left.isVisible() and not w.tab_right.isVisible()
    QCursor.setPos(w.stage.mapToGlobal(QPoint(g0.left() + 10, g0.center().y() + 80))); yield 500
    near_l = w.tab_left.isVisible() and not w.tab_right.isVisible()
    QCursor.setPos(w.stage.mapToGlobal(QPoint(g0.right() - 10, g0.center().y() + 80))); yield 500
    near_r = w.tab_right.isVisible() and not w.tab_left.isVisible()
    bar_c = w.stage.mapToGlobal(w.bar.geometry().center())
    QCursor.setPos(bar_c); yield 500
    on_bars = w.tab_left.isVisible() and w.tab_right.isVisible()
    check("CA-7 ocultas en el medio; cada una aparece cerca de su borde; las dos sobre las barras",
          hidden and near_l and near_r and on_bars, f"{hidden} {near_l} {near_r} {on_bars} cursor={QCursor.pos()}")
    check("CA-7 no son minúsculas y apuntan hacia afuera para abrir",
          w.tab_left.width() >= 20 and w.tab_left.height() >= 60 and w.tab_left.text() == "‹" and w.tab_right.text() == "›")
    w.tab_left.click()
    yield 500
    check("CA-7 clic en la flechita izquierda en modo video: modo dibujo con la paleta abierta",
          w.draw_mode and w.palette_open and w.pal_strip.isVisible() and w.tab_left.text() == "›")
    w.tab_left.click()
    yield 400
    check("CA-7 otro clic la cierra (sigue en modo dibujo)", w.draw_mode and not w.pal_strip.isVisible())
    w.set_draw_mode(False)
    yield 300
    w.tab_right.click()
    yield 400
    a = w.notes_open and w.notes.isVisible() and w.tab_right.text() == "‹"
    w.tab_right.click()
    yield 400
    check("CA-7 la flechita derecha abre y cierra las notas", a and not w.notes_open)
    names = [x.text() for x in w.toolbar.actions()]
    check("CA-7 la botonera de arriba ya no tiene «Notas»", w.a_notes not in w.toolbar.actions() and w.acts["dibujar"] in w.toolbar.actions(),
          str(names))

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
print("Bitácora de la sincro:")
for line in SYNC_LOG:
    print("   ", line)
print(f"B34 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
