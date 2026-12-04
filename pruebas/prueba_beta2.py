"""2.0 beta 2: arreglos del feedback del usuario (23/11).
Correr desde pruebas/videos (después de generar_videos.sh):  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_beta2.py
→ "BETA2 OK n/n". Hace falta ffmpeg (genera un video de 29,97 cps)."""
import os, subprocess, sys, locale, tempfile, time, json
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import dibujos as D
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
g.ASK_HOOK = lambda text, options: (options[0][0], [], False, False)

if not os.path.exists("v2997.mp4"):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30000/1001",
                    "-frames:v", "160", "-c:v", "libx264", "-pix_fmt", "yuv420p", "v2997.mp4"], check=True)

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def shown(w):
    return w.doc.global_frame(w.player.time_pos or 0.0)

def script():
    import pathlib
    import diagnostico
    tdir = pathlib.Path(tempfile.mkdtemp(prefix="firutrace_"))
    t1 = diagnostico.Trace(tdir, "prueba"); t1("algo"); t1.close_clean()
    t2 = diagnostico.Trace(tdir, "prueba")
    check("bitácora: un cierre normal no se marca como cierre de golpe", t2.abnormal is None)
    t2("se corta acá")                               # (sin close_clean = el programa se cerró de golpe)
    t3 = diagnostico.Trace(tdir, "prueba")
    check("bitácora: un cierre de golpe se guarda aparte (cierre-anormal.log)", t3.abnormal is not None and
          "se corta acá" in (tdir / "cierre-anormal.log").read_text(encoding="utf-8"))
    diagnostico.TRACE = t3
    # --- crash log -----------------------------------------------------------------------------------------------
    g.install_crash_log(g.STORE.path.parent)
    try:
        raise ValueError("prueba")
    except ValueError:
        sys.excepthook(*sys.exc_info())
    log = (g.STORE.path.parent / "errores.log")
    check("errores.log: un error queda anotado y avisa sin cerrar", log.exists() and "ValueError: prueba" in
          log.read_text(encoding="utf-8") and msgs)
    msgs.clear()

    # --- abrir no reproduce solo ---------------------------------------------------------------------------------
    w = g.new_window(); w.show(); w.resize(960, 600)
    w.load_path("v2997.mp4")
    yield 1200
    check("abrir un video lo deja en pausa", w.player.pause is True and (w.player.time_pos or 0) < 0.1)
    g.STORE.data["play_on_open"] = True
    w2 = g.new_window(); w2.show()
    w2.load_path("v2997.mp4")
    yield 1200
    check("con «Reproducir al abrir» prendido sí reproduce", w2.player.pause is False)
    g.STORE.data["play_on_open"] = False
    w2.player.pause = True
    check("ventana nueva: queda corrida respecto de la anterior (se nota que se abrió otra)",
          (w2.pos() - w.pos()).x() == g.CASCADE and (w2.pos() - w.pos()).y() == g.CASCADE, str((w.pos(), w2.pos())))

    # --- el clic que activa la ventana no es play ----------------------------------------------------------------
    w.player.pause = True
    w._swallow_press = True
    w._video_clicked()
    check("el clic que activa la ventana no hace play", w.player.pause is True)
    w._swallowed_at -= 2.0                          # (pasó más que un doble clic)
    w._video_clicked()
    check("el clic siguiente sí hace play", w.player.pause is False)
    w.player.pause = True
    g.STORE.data["click_activates_play"] = True
    w._swallow_press = True
    w._video_clicked()
    check("con la preferencia prendida, el clic que activa también hace play", w.player.pause is False)
    g.STORE.data["click_activates_play"] = False
    w.player.pause = True
    yield 200

    # --- soltar la barra en un cuadro no lo corre uno -------------------------------------------------------------
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    fps = w._fps()
    bad = []
    tl = w.timeline
    for n in (9, 99, 49, 129):
        for fr in (0.1, 0.5, 0.9):
            x = int(round(tl._x((n + fr) / fps)))
            y = tl.height() // 2
            QTest.mousePress(tl, Qt.LeftButton, Qt.NoModifier, QPoint(x, y))      # arrastre de verdad (el mouse)
            for dx in (-40, -15, 25, 8, 0):
                QTest.mouseMove(tl, QPoint(x + dx, y))
                yield 40
            QTest.mouseMove(tl, QPoint(x, y))
            yield 120
            QTest.mouseRelease(tl, Qt.LeftButton, Qt.NoModifier, QPoint(x, y))
            yield 700
            want = w.doc.global_frame(tl.position)          # el cuadro que cuenta la barra
            if shown(w) != want:
                bad.append((n, fr, want, shown(w)))
    check("soltar la barra (arrastre con el mouse, 29,97 cps) deja el cuadro que cuenta la barra, no el siguiente",
          not bad, str(bad))
    w.player.pause = True

    # --- Ctrl+Enter: todas en el mismo cuadro y juntas -----------------------------------------------------------
    w.go_to_frame(60); w2.go_to_frame(5)
    w2.player.pause = False                       # ésta ya reproducía, atrasada
    yield 500
    w.activateWindow(); w.raise_()
    yield 300
    g.play_all_windows()
    yield 1500
    f1, f2 = shown(w), shown(w2)
    check("Ctrl+Enter: las dos reproducen, alineadas al cuadro de la ventana activa", not w.player.pause
          and not w2.player.pause and abs(f1 - f2) <= 2 and f1 >= 60, f"{f1} {f2}")
    w.player.pause = True; w2.player.pause = True

    # --- la bitácora anota lo que se hace, y la carpeta se puede abrir desde el menú --------------------------------
    w.timeline.position = 2.0
    w._scrub_start(); w._scrub_to(2.0); w._scrub_end()
    w.toggle_play(); w.toggle_play()
    txt = (tdir / "actividad.log").read_text(encoding="utf-8")
    check("bitácora: anota el arrastre, la suelta y el play", "barra: empieza" in txt and "barra: suelta" in txt
          and "play/pausa" in txt and "cuadro" in txt)
    from PySide6.QtGui import QDesktopServices
    opened = []
    QDesktopServices.openUrl = staticmethod(lambda u: opened.append(u.toLocalFile()))
    from PySide6.QtWidgets import QMenu
    helpm = [m for m in w.findChildren(QMenu) if "yuda" in m.title()][0]
    act = [a for a in helpm.actions() if "carpeta" in a.text().lower()]
    check("Ayuda tiene «Abrir la carpeta de preferencias y registros»", bool(act))
    act[0].trigger()
    check("…y abre la carpeta de preferencias (donde está errores.log)", opened and
          os.path.samefile(opened[0], g.STORE.path.parent), str(opened))
    seen2 = []
    g.ASK_HOOK = lambda text, options: (seen2.append(text), ("abrir", [], False, False))[1]
    opened.clear()
    g.warn_abnormal_exit(g.STORE.path.parent)
    check("tras un cierre de golpe avisa y ofrece abrir la carpeta", seen2 and opened)
    g.ASK_HOOK = lambda text, options: (options[0][0], [], False, False)

    # --- recuperar: el mismo video ya abierto no abre otra ventana -----------------------------------------------
    n_before = len(g.WINDOWS)
    key = w.doc.key_at_frame(20)
    w.doc.change_drawings({key: D.Dibujo(ops=(("lapiz", "#ff0000", 0.01, ((0.1, 0.1), (0.6, 0.5))),), nota="hola")})
    w._after_drawing_change()
    w.rec_timer.stop()
    w._write_recovery() if hasattr(w, "_write_recovery") else w.rec_timer.timeout.emit()
    yield 400
    rp = w.rec_path
    check("se escribió el archivo de recuperación", rp and os.path.exists(rp))
    # cierro «a la fuerza»: queda el archivo, y una ventana nueva con el mismo video SIN dibujos
    keep = rp
    w.doc.drawings = {}; w.doc.undo_stack.clear()
    w.rec_path = None
    wins_now = len(g.WINDOWS)
    got = g.restore_recovery(keep)
    check("recuperar con el video ya abierto: usa esa ventana (no abre otra)", got is w and len(g.WINDOWS) == wins_now,
          f"{len(g.WINDOWS)} vs {wins_now}")
    check("recuperar: el dibujo y la nota quedaron en el cuadro 21", w.doc.drawings and
          list(w.doc.drawings.values())[0].nota == "hola" and w.doc.visible_drawings()[0][0] == 20)
    # tras reiniciar la PC un pid se repite: el archivo de otra corrida con mi mismo pid igual se ofrece
    d = g.STORE.path.parent / "recuperar"
    d.mkdir(exist_ok=True)
    other = d / f"{os.getpid()}-1234.json"
    other.write_text(open(keep, encoding="utf-8").read(), encoding="utf-8")
    seen = []
    g.ASK_HOOK = lambda text, options: (seen.append(text), ("descartar", [], False, False))[1]
    g.check_recovery()
    check("recuperación: un archivo con el mismo pid de una corrida anterior igual se ofrece", bool(seen))
    g.ASK_HOOK = lambda text, options: (options[0][0], [], False, False)

    # --- el desplegable del tamaño de texto es oscuro -------------------------------------------------------------
    t_light = g.tema.set_theme(False)             # Windows en tema claro (el caso del usuario)
    app.setPalette(g.tema.palette(t_light))
    app.setStyleSheet(g.tema.stylesheet(t_light))
    w.set_draw_mode(True)
    yield 400
    c = w.palette.size
    c.showPopup()
    yield 400
    img = c.view().viewport().grab().toImage()       # la lista misma (no el marco)
    px = img.pixelColor(img.width() - 4, img.height() - 4)
    check("desplegable del tamaño de texto: fondo oscuro", px.lightness() < 90, px.name())
    c.hidePopup()
    w.set_draw_mode(False)
    yield 200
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
QTimer.singleShot(1000, step)
app.exec()
try:
    import diagnostico
    if os.environ.get("VER_BITACORA"):
        print(open(diagnostico.TRACE.path, encoding="utf-8").read()[-3500:])
except Exception as e:
    print("sin bitácora", e)
n = sum(1 for _n, ok in checks if ok)
print(f"BETA2 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
