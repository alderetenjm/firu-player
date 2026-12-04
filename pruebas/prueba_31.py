"""3.1 beta: arreglos del feedback del usuario sobre la 2.0 beta 3 (29/11).
Correr desde pruebas/videos (después de generar_videos.sh):
    xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_31.py      → "B31 OK n/n"
Cubre: mpv sin scripts Lua, dial ajustado al cuadro también durante el arrastre, audio sólo de la ventana activa,
exportar sale del modo dibujo (y confirma el texto) antes de abrir la ventana del nombre, bitácora de exportar,
vigilante de cuelgues y el clic que activa la ventana cuando Windows avisa la activación tarde."""
import os, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PySide6.QtCore import QTimer, QPoint, QPointF, Qt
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
    diagnostico.TRACE = diagnostico.Trace(tdir, "prueba")
    bitacora = lambda: (tdir / "actividad.log").read_text(encoding="utf-8")

    w = g.new_window(); w.show(); w.resize(960, 600)
    w.load_path("v2997.mp4")
    yield 1200

    # --- 1. sin scripts Lua -------------------------------------------------------------------------------------
    check("mpv sin scripts Lua (load-scripts=no, ytdl=no) en el reproductor y en el del sonido de la barra",
          w.player.load_scripts is False and w.scrub_player.load_scripts is False and w.player.ytdl is False)

    # --- 2. dial: durante el arrastre, la imagen es el cuadro que cuenta la barra; al soltar no se mueve ---------
    fps = w._fps()
    tl = w.timeline
    y = tl.height() // 2
    during, after = [], []
    for n in (9, 99, 49, 129):
        x0 = int(round(tl._x((n + 0.5) / fps)))
        QTest.mousePress(tl, Qt.LeftButton, Qt.NoModifier, QPoint(x0 - 60, y))
        yield 150
        for x in (x0 - 30, x0 - 9, x0 + 13, x0 + 4, x0):
            QTest.mouseMove(tl, QPoint(x, y))
            yield 350                                      # que mpv llegue a mostrarlo
            want = w.doc.global_frame(tl.position)
            if shown(w) != want:
                during.append((n, x - x0, want, shown(w)))
        want = w.doc.global_frame(tl.position)
        before = shown(w)
        QTest.mouseRelease(tl, Qt.LeftButton, Qt.NoModifier, QPoint(x0, y))
        yield 600
        if shown(w) != want or before != want:
            after.append((n, want, before, shown(w)))
    check("dial: mientras se arrastra, la imagen es la del cuadro que dice la barra (29,97 cps)", not during,
          str(during))
    check("dial: al soltar la imagen no se mueve", not after, str(after))
    # el mismo cuadro no se vuelve a pedir
    seeks = []
    orig_cmd = w.cmd
    w.cmd = lambda *a: (seeks.append(a) if a and a[0] == "seek" else None, orig_cmd(*a))[1]
    w._scrub_start()
    t = w.doc.time_of_global_frame(40) + 0.4 / fps
    for d in (0.0, 0.1, 0.2, 0.3):
        w._after_seek()
        w._scrub_to(t + d / fps)
        yield 80
    n_same = len(seeks)
    w._scrub_end()
    w.cmd = orig_cmd
    check("dial: moverse dentro del mismo cuadro no repite el salto", n_same == 1, str(seeks))
    yield 500

    # --- 3. audio: sólo la ventana activa ------------------------------------------------------------------------
    w2 = g.new_window(); w2.show()
    w2.load_path("v2997.mp4")
    yield 1200
    w.activateWindow(); w.raise_()
    yield 400
    g.LAST_ACTIVE = w; g.refresh_audio_focus()            # (en Xvfb sin gestor de ventanas la activación no llega sola)
    check("audio: con dos ventanas suena sólo la activa", w.player.mute is False and w2.player.mute is True,
          f"{w.player.mute} {w2.player.mute}")
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QFocusEvent
    w2.eventFilter(w2, QEvent(QEvent.WindowActivate))     # lo mismo que pasa al activar la otra ventana
    check("audio: al activar la otra ventana, el sonido pasa a ésa", w.player.mute is True and w2.player.mute is False
          and g.LAST_ACTIVE is w2)
    g.STORE.data["audio_active_only"] = False; g.refresh_audio_focus()
    check("audio: con la preferencia apagada suenan las dos", w.player.mute is False and w2.player.mute is False)
    g.STORE.data["audio_active_only"] = True; g.refresh_audio_focus()
    w.toggle_mute()
    check("audio: M silencia todas", w.player.mute is True and w2.player.mute is True and g.pref("mute") is True)
    w.toggle_mute()
    check("audio: M otra vez vuelve a sonar la activa (y la otra sigue callada)",
          w2.player.mute is False and w.player.mute is True)
    w2.close()
    yield 300
    check("audio: al cerrar la activa, la que queda vuelve a sonar", w.player.mute is False and g.LAST_ACTIVE is w)

    # --- 4. exportar: sale del modo dibujo, confirma el texto y pausa antes de la ventana del nombre --------------
    w.go_to_frame(30)
    yield 600
    w.set_draw_mode(True)
    w.tool = "texto"
    w.layer._start_text(QPoint(120, 120))
    w.layer.editor.setText("hola")
    yield 200
    seen = {}
    def fake_dialog(*a, **k):
        seen.update(draw=w.draw_mode, pause=w.player.pause, editor=w.layer.editor,
                    drawings=len(w.doc.visible_drawings()))
        return "", ""
    orig = QFileDialog.getSaveFileName
    QFileDialog.getSaveFileName = staticmethod(fake_dialog)
    w.player.pause = False
    w.export("h264")
    yield 300
    QFileDialog.getSaveFileName = orig
    check("exportar: antes de la ventana del nombre ya salió del modo dibujo y está en pausa",
          seen.get("draw") is False and seen.get("pause") is True, str(seen))
    check("exportar: el texto a medio escribir quedó como dibujo", seen.get("editor") is None and
          seen.get("drawings", 0) >= 1, str(seen))
    txt = bitacora()
    check("bitácora: anota el modo dibujo y cada paso de exportar",
          "modo dibujo" in txt and "exportar: preparar | modo dibujo" in txt
          and "abro la ventana del nombre" in txt and "ventana del nombre cerrada (cancelado)" in txt, txt[-400:])
    # exportar de verdad (con el dibujo): la bitácora anota las imágenes y FFmpeg
    out = os.path.abspath("b31_export.mp4")
    if os.path.exists(out):
        os.remove(out)
    QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (out, ""))
    w.export("h264")
    for _ in range(60):
        yield 500
        if "terminó FFmpeg" in bitacora():
            break
    QFileDialog.getSaveFileName = orig
    txt = bitacora()
    check("exportar con dibujos: se exporta y la bitácora anota imágenes, arranque y fin de FFmpeg",
          os.path.exists(out) and "imágenes listas" in txt and "arranca FFmpeg" in txt and "código 0" in txt,
          txt[-500:])

    # --- 5. el clic que activa la ventana, cuando Windows avisa la activación después del clic ------------------
    w.player.pause = True
    w._swallow_press = False                       # el botón se apretó antes de que llegara la activación…
    w._act_click_at = time.monotonic()             # …y la activación llegó con el botón todavía apretado
    w._video_clicked()
    check("clic que activa (activación tardía): no hace play", w.player.pause is True)
    w._swallowed_at -= 2.0
    w._video_clicked()
    check("el clic siguiente sí hace play", w.player.pause is False)
    w.player.pause = True
    yield 200

    # --- 6. vigilante de cuelgues ---------------------------------------------------------------------------------
    hang = pathlib.Path(tempfile.mkdtemp(prefix="firuhang_")) / "errores.log"
    f = open(hang, "a", encoding="utf-8", buffering=1)
    g.start_hang_watch(f, seconds=2)
    yield 1200
    time.sleep(3.5)                                # el hilo principal trabado 3,5 s
    yield 1500
    content = hang.read_text(encoding="utf-8")
    txt = bitacora()
    check("vigilante: si se traba, errores.log tiene dónde estaba cada hilo (el principal en prueba_31)",
          "prueba_31.py" in content and "Thread" in content and "CUELGUE" in content, content[:300])
    check("vigilante: la bitácora anota el cuelgue y que volvió a responder",
          "CUELGUE: el programa no responde" in txt and "CUELGUE terminado" in txt)
    g._HANG_WATCH[2]()
    yield 100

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
n = sum(1 for _n, ok in checks if ok)
print(f"B31 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
