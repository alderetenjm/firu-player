"""Dibujos y notas (2.0): criterios de aceptación CA-01 a CA-17 de docs/specs/2026-11-dibujos/SPEC.md.

Correr desde pruebas/videos:  xvfb-run -a python3 ../prueba_dibujos.py      → "DIBUJOS OK n/n"
"""
import json, os, shutil, subprocess, sys, locale, tempfile, time
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import dibujos as D
import dibujo_vista as V
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PySide6.QtCore import QTimer, Qt, QPoint, QPointF
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
infos = []
QMessageBox.information = staticmethod(lambda *a, **k: infos.append(a[2] if len(a) > 2 else ""))
QMessageBox.warning = staticmethod(lambda *a, **k: print("WARN:", a[2] if len(a) > 2 else a))
about = []
g.AboutDialog.exec = lambda self: about.append(self.info_html())
SAVE = {"path": ""}
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (SAVE["path"], ""))
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (SAVE["path"], ""))
app = QApplication(sys.argv)
app.setApplicationName(g.APP_ID)
app.setStyle(g.AppStyle("Fusion"))
locale.setlocale(locale.LC_NUMERIC, "C")
g.STORE = g.Store()
g.apply_theme()
g.THUMBS = g.ThumbnailWorker()
OUT = tempfile.mkdtemp(prefix="firuout_")

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

asked, answers = [], []
def hook(text, options):
    asked.append(text)
    r = answers.pop(0) if answers else (options[0][0], [], False, False)
    print("  PREGUNTA:", text.replace("\n", " "), "->", r[0] if r else None)
    return r
g.ASK_HOOK = hook

# los pasos van en fila: cada uno arranca cuando terminó el anterior (busy() / done() para los que esperan)
STEPS, BUSY = [], [0]
def at(f, dt=600):
    STEPS.append((f, dt))
def busy():
    BUSY[0] += 1
def done():
    BUSY[0] -= 1
def run_next():
    if BUSY[0]:
        QTimer.singleShot(300, run_next)
        return
    if not STEPS:
        return
    f, dt = STEPS.pop(0)
    QTimer.singleShot(dt, lambda: (f(), QTimer.singleShot(50, run_next)))

def drag(layer, pts):
    QTest.mousePress(layer, Qt.LeftButton, Qt.NoModifier, pts[0])
    for p in pts[1:]:
        QTest.mouseMove(layer, p)
    QTest.mouseRelease(layer, Qt.LeftButton, Qt.NoModifier, pts[-1])

def frame_px(path, n, x, y, W):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{n})", "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    i = (y * W + x) * 3
    return tuple(raw[i:i + 3])

def red(c):
    return c[0] > 180 and c[1] < 90 and c[2] < 90

w = g.new_window()
w.show()
w.resize(960, 600)
w.load_path("plano2.mp4")                 # 72 cuadros, 1280x720

# ---------------------------------------------------------------- CA-01 modo dibujo con Tab
def ca01():
    busy()
    w.player.pause = False
    w.activateWindow()
    QTest.qWaitForWindowActive(w, 1000)
    def go():
        QTest.keyClick(QApplication.focusWidget() or w, Qt.Key_Tab)
        check("CA-01 Tab prende el modo dibujo y pausa (3.4: la paleta arranca cerrada; se abre con la flechita)",
              w.draw_mode and w.player.pause and not w.pal_strip.isVisible())
        w.go_to_frame(10)
        QTimer.singleShot(800, done)
    QTimer.singleShot(700, go)
at(ca01, 2500)

def ca01b():
    L = w.layer
    c = L.video_rect().center().toPoint()
    drag(L, [c - QPoint(60, 0), c, c + QPoint(60, 0)])
    key = w._draw_key()
    d = w.doc.drawings.get(key)
    check("CA-01 arrastrar agrega un trazo al cuadro actual",
          d is not None and len(d.ops) == 1 and d.ops[0][0] == "lapiz" and w.doc.frame_of_key(key) == 10,
          str(w.doc.frame_of_key(key) if key else None))
    QTest.keyClick(QApplication.focusWidget() or w, Qt.Key_Tab)
    check("CA-01 otro Tab vuelve al modo video (el clic vuelve a ser play/pausa)",
          not w.draw_mode and L.testAttribute(Qt.WA_TransparentForMouseEvents) and not w.palette.isVisible())
at(ca01b, 1500)

# ---------------------------------------------------------------- CA-02 coordenadas con zoom
def ca02():
    w.set_draw_mode(True)
    w.video.set_zoom(1.0)                 # 2x, centrado
    L = w.layer
    c = QPointF(w.video.width() / 2, w.video.height() / 2)
    x, y = L.to_image(c)
    check("CA-02 con zoom 2x el centro de la ventana es el centro de la imagen",
          abs(x - 0.5) < 0.01 and abs(y - 0.5 * 720 / 1280) < 0.01, f"{x:.3f},{y:.3f}")
    r = L.video_rect()
    check("CA-02 el rectángulo de la imagen crece con el zoom",
          abs(r.width() / w.video._fit_size()[0] - 2.0) < 0.01, f"{r.width():.0f}")
    w.video.reset_zoom()
at(ca02)

# ---------------------------------------------------------------- CA-03 / CA-04 render
def ca03():
    d = D.Dibujo((("lapiz", "#ff0000", 0.05, ((0.2, 0.2), (0.8, 0.2))),), "", 0.5)
    img = V.render_image(d, 640, 360)
    a = img.pixelColor(320, 128).alpha()
    check("CA-03 transparencia al 50 %: el trazo queda a medias", 110 <= a <= 145, str(a))
    t = D.Dibujo((("texto", "#000000", 0.1, True, 0.1, 0.1, "Hola"),))
    img = V.render_image(t, 640, 360)
    cols = {img.pixelColor(x, y).name() for x in range(40, 330, 2) for y in range(60, 140, 2)
            if img.pixelColor(x, y).alpha() > 250}
    check("CA-04 texto negro con reborde blanco", "#000000" in cols and "#ffffff" in cols, str(len(cols)))
    check("CA-04 el reborde es del color contrario", V.contrast("#ffffff").name() == "#000000"
          and V.contrast("#101010").name() == "#ffffff")
at(ca03)

# ---------------------------------------------------------------- CA-06 se ve sólo en su cuadro y en pausa
def ca06():
    busy()
    w.set_draw_mode(False)
    w.player.pause = True
    w.go_to_frame(10)
    def k():
        w._refresh_draw_ui()
        on = w.layer.drawing is not None
        img = w.layer.grab().toImage()
        r = w.layer.video_rect()
        px = img.pixelColor(int(r.center().x()), int(r.center().y()))
        check("CA-06 parado en el cuadro 10 se ve el dibujo", on and px.red() > 180 and px.alpha() > 200,
              f"{px.name()} a={px.alpha()}")
        w.go_to_frame(11)
        QTimer.singleShot(700, k1)
    def k1():
        w._refresh_draw_ui()
        n11 = w.layer.drawing is None
        w.go_to_frame(9)
        QTimer.singleShot(700, lambda: (w._refresh_draw_ui(), check(
            "CA-06 en los cuadros 9 y 11 no se ve", n11 and w.layer.drawing is None), k2()))
    def k2():
        w.go_to_frame(10)
        def play():
            w.player.pause = False
            QTimer.singleShot(150, lambda: (w._refresh_draw_ui(), check(
                "CA-06 reproduciendo no se muestra", w.layer.drawing is None), setattr(w.player, "pause", True),
                done()))
        QTimer.singleShot(700, play)
    QTimer.singleShot(800, k)
at(ca06, 900)

# ---------------------------------------------------------------- CA-07 panel de notas
def ca07():
    busy()
    w.go_to_frame(10)
    def go():
        w0, v0 = w.width(), w.video.width()
        QTest.keyClick(QApplication.focusWidget() or w, Qt.Key_N)
        QTimer.singleShot(300, lambda: after(w0, v0))
    def after(w0, v0):
        check("CA-07 N abre el panel a la derecha y la ventana se agranda (el video no se achica)",
              w.notes_open and w.notes.isVisible() and w.width() == w0 + g.NotesPanel.WIDTH
              and abs(w.video.width() - v0) <= 2, f"{w0}->{w.width()} video {v0}->{w.video.width()}")
        w.notes.edit.setPlainText("subir el brazo")      # (como si lo escribiera el usuario)
        w.notes.flush()
        d = w.doc.drawings.get(w._draw_key())
        check("CA-07 la nota se escribe en el panel", d is not None and d.nota == "subir el brazo")
        w.go_to_frame(30)
        QTimer.singleShot(700, jump)
    def jump():
        w._refresh_draw_ui()
        it = w.notes.list.item(0)
        check("CA-07 la lista muestra el dibujo con su nota", it is not None and "subir el brazo" in it.text(),
              it.text() if it else "")
        w.notes.list.itemClicked.emit(it)
        QTimer.singleShot(800, lambda: (check("CA-07 elegir la nota va a su cuadro",
                                              w.doc.global_frame(w.position()) == 10,
                                              str(w.doc.global_frame(w.position()))), fs()))
    def fs():
        w.toggle_fullscreen()
        QTimer.singleShot(800, lambda: (check("CA-07 pantalla completa con el panel abierto: el video no lo tapa",
                                              w.isFullScreen() and w.video.width() == w.stage.width()
                                              - g.NotesPanel.WIDTH and w.notes.isVisible(),
                                              f"{w.video.width()} de {w.stage.width()}"),
                                        w.toggle_fullscreen(), QTimer.singleShot(800, done)))
    QTimer.singleShot(700, go)
at(ca07, 3500)

# ---------------------------------------------------------------- CA-15 copiar según el modo
def ca15():
    busy()
    w.set_draw_mode(False)
    w.go_to_frame(9)
    def go():
        w.sel = (w.doc.cut_before(w.position()), w.doc.cut_after(w.doc.time_of_global_frame(11) + 0.01))
        w.copy()
        w.sel = None                 # 3.6: con el tramo marcado, pegar lo reemplazaría (REQ-36-B1)
        w.go_to_frame(0)
        QTimer.singleShot(700, paste)
    def paste():
        w.paste()
        # 3.5 (Juan Manuel, 11/12): copiar y pegar en modo video lleva también el dibujo (copia independiente)
        vis = w.doc.visible_drawings()
        check("CA-15 en modo video se pega el video con una copia independiente del dibujo (3.5)",
              len(vis) == 2 and vis[0][1] != vis[1][1] and vis[0][2] == vis[1][2], str(len(vis)))
        k = w.doc.visible_drawings()[0][0]
        w.set_draw_mode(True)
        # (después de pegar, mpv recarga la película: se espera a que termine antes de moverse)
        QTimer.singleShot(1000, lambda: (w.go_to_frame(k), QTimer.singleShot(800, lambda: dcopy(k))))
    def dcopy(k):
        w.copy()
        w.go_to_frame(k + 5)
        QTimer.singleShot(800, lambda: dpaste(k))
    def dpaste(k):
        w.paste()
        w.add_op(("flecha", "#00ff00", 0.01, (0.1, 0.1, 0.3, 0.3)))
        a = w.doc.drawings[w.doc.key_at_frame(k)]
        b = w.doc.drawings.get(w.doc.key_at_frame(k + 5))
        check("CA-15 en modo dibujo Ctrl+C/V copia el dibujo, y las copias son independientes",
              b is not None and len(b.ops) == 2 and len(a.ops) == 1)
        w.undo(); w.undo(); w.undo()  # la flecha, el dibujo pegado, el pegado de video con sus dibujos (3.6: un paso)
        w.set_draw_mode(False)
        QTimer.singleShot(1200, done)
    QTimer.singleShot(700, go)
at(ca15, 4500)

# ---------------------------------------------------------------- CA-10 / CA-11 / CA-12 exportar con dibujos
def ca10():
    busy()
    asked.clear()
    k = w.doc.visible_drawings()[0][0]
    out = os.path.join(OUT, "con_dibujos.mp4")
    SAVE["path"] = out
    answers[:] = [("con", [], False, False), ("subtitulos", [], False, False)]
    w.export("h264")
    def wait(n=0):
        dlg = [x for x in app.topLevelWidgets() if isinstance(x, g.QProgressDialog) and x.isVisible()]
        if (dlg or not os.path.exists(out)) and n < 120:
            QTimer.singleShot(500, lambda: wait(n + 1))
            return
        check("CA-10 pregunta con / sin dibujos y qué hacer con las notas", len(asked) == 2, str(asked))
        W = 1280
        y = int(0.5 * 720)
        p = [frame_px(out, n, 640, y, W) for n in (k - 1, k, k + 1)]
        check("CA-10 exportado: el dibujo sólo en su cuadro", red(p[1]) and not red(p[0]) and not red(p[2]),
              str(p))
        nb = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                             "stream=nb_read_frames", "-of", "csv=p=0", out], capture_output=True,
                            text=True).stdout.strip()
        check("CA-10 misma cantidad de cuadros", nb == str(w.doc.total_frames()), nb + " vs " + str(w.doc.total_frames()) + " " + str([(os.path.basename(s.path), s.frame_count()) for s in w.doc.segments]))
        info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-of", "json",
                                          out], capture_output=True, text=True).stdout)
        subs = [s for s in info["streams"] if s["codec_type"] == "subtitle"]
        check("CA-12 notas como subtítulo (mov_text)", subs and subs[0]["codec_name"] == "mov_text")
        ch = [c for c in info.get("chapters", []) if c.get("tags", {}).get("title") == "subir el brazo"]
        check("CA-12 un capítulo en el cuadro dibujado", ch and abs(float(ch[0]["start_time"]) - k / 24) < 0.02,
              str(info.get("chapters")))
        dlg = g.ExportDialog(w, dict(g.F.DEFAULT_CUSTOM, fps="30"), lock_fps=True)
        check("CA-11 con dibujos no se pueden cambiar los cps", not dlg.c_fps.isEnabled()
              and dlg.options()["fps"] == "orig")
        dlg.deleteLater()
        ca12b()
    QTimer.singleShot(1500, wait)

def ca12b():
    out = os.path.join(OUT, "notas_aparte.mp4")
    SAVE["path"] = out
    answers[:] = [("con", [], False, False), ("archivo", [], False, False)]
    w.export("h264")
    def wait(n=0):
        txt = os.path.join(OUT, "notas_aparte_notas.txt")
        if not os.path.exists(txt) and n < 120:
            QTimer.singleShot(500, lambda: wait(n + 1))
            return
        check("CA-12 notas en un archivo de texto al lado", os.path.exists(txt) and
              "subir el brazo" in open(txt, encoding="utf-8").read())
        QTimer.singleShot(1000, done)
    QTimer.singleShot(1500, wait)
at(ca10, 6500)

# ---------------------------------------------------------------- CA-13 exportar / importar sólo los dibujos
w2 = None
def ca13():
    global w2
    busy()
    f = os.path.join(OUT, "plano2.firudibujos")
    SAVE["path"] = f
    w.export_drawings_file()
    # 3.2 (REQ-C1-10): exportar los dibujos a otro archivo no es guardar el trabajo: al cerrar sigue preguntando
    check("CA-13 exportar sólo los dibujos (y sigue habiendo cambios sin guardar)", os.path.exists(f) and w.doc.drawings_dirty)
    w2 = g.new_window(near=w)
    w2.load_path("frames.mov")            # 320x240, 96 cuadros
    def go():
        k10 = w2.doc.key_at_frame(10)
        w2.doc.change_drawings({k10: D.Dibujo((("flecha", "#00ff00", 0.01, (0, 0, 0.1, 0.1)),))})
        data = json.load(open(f, encoding="utf-8"))
        data["dibujos"].append(dict(data["dibujos"][0], cuadro=200))      # uno más allá del final
        json.dump(data, open(f, "w", encoding="utf-8"))
        infos.clear()
        asked.clear()
        answers[:] = [("juntar", [], False, False)]
        n = w2.import_drawings(f)
        d = w2.doc.drawings.get(k10)
        check("CA-13 importa en el mismo cuadro y pregunta si ya había un dibujo",
              n == 1 and asked and d is not None and len(d.ops) == 2, f"{n} {asked}")
        lap = [op for op in d.ops if op[0] == "lapiz"][0]
        y0 = lap[3][0][1]
        check("CA-13 otra proporción (16:9 → 4:3): queda centrado en lo alto",
              abs(y0 - (0.5 * 720 / 1280 + (240 / 320 - 720 / 1280) / 2)) < 0.01, f"{y0:.3f}")
        check("CA-13 avisa los que quedaron afuera", any("1 " in m and "final" in m for m in infos), str(infos))
        done()
    QTimer.singleShot(1500, go)
at(ca13, 6000)

# ---------------------------------------------------------------- CA-08 / CA-09 avisos y recuperación
def ca09():
    busy()
    w2.doc.drawings_dirty = True
    w2._after_drawing_change()
    def after():
        rp = w2.rec_path
        check("CA-09 se escribe el archivo de recuperación", rp and os.path.exists(rp))
        fake = os.path.join(os.path.dirname(rp), "999999-1.json")
        shutil.copy(rp, fake)
        asked.clear()
        answers[:] = [("recuperar", [], False, False)]
        n0 = len(g.WINDOWS)
        g.check_recovery()
        rw = g.WINDOWS[-1]
        check("CA-09 al arrancar ofrece recuperar y abre la ventana con los dibujos",
              asked and len(g.WINDOWS) == n0 + 1 and len(rw.doc.visible_drawings()) == 1
              and len(rw.doc.visible_drawings()[0][2].ops) == 2
              and not os.path.exists(fake), str(len(g.WINDOWS) - n0))
        rw.doc.drawings_dirty = False
        rw.close()
        answers[:] = [None]
        w2.close()
        check("CA-08 cerrar con dibujos sin exportar pregunta; «Cancelar» no cierra", w2.isVisible())
        answers[:] = [("descartar", [], False, False)]
        w2.close()
        check("CA-08 «Cerrar sin guardar» cierra y borra la recuperación", not w2.isVisible()
              and not os.path.exists(rp))
        done()
    QTimer.singleShot(1600, after)
at(ca09, 3000)

# ---------------------------------------------------------------- CA-14 re-render
def ca14():
    busy()
    src = os.path.join(OUT, "rerender.mov")
    shutil.copy("frames.mov", src)
    w3 = g.new_window(near=w)
    w3.load_path(src)
    def go():
        w3.doc.change_drawings({w3.doc.key_at_frame(5): D.Dibujo((("flecha", "#00ff00", 0.01, (0, 0, .1, .1)),))})
        asked.clear()
        answers[:] = [("borrar", [], False, False)]
        shutil.copy("plano2.mp4", src)            # "se volvió a renderizar"
        QTimer.singleShot(3500, lambda: (check("CA-14 re-render: pregunta y «Borrar» saca los dibujos",
                                               asked and "cambió" in asked[0] and not w3.doc.drawings,
                                               str(asked)),
                                         setattr(w3.doc, "drawings_dirty", False), w3.close(), done()))
    QTimer.singleShot(1500, go)
at(ca14, 3000)

# ---------------------------------------------------------------- CA-16 Ctrl+Enter / CA-17 Acerca de
def ca16():
    busy()
    wa, wb = g.new_window(near=w), g.new_window(near=w)
    wa.load_path("largo.mp4")
    wb.load_path("largo.mp4")
    def go():
        for x in g.WINDOWS:
            if not x.doc.empty:
                x.player.pause = True
        wb.activateWindow()
        QTest.qWaitForWindowActive(wb, 1000)
        QTest.keyClick(QApplication.focusWidget() or wb, Qt.Key_Return, Qt.ControlModifier)
        QTimer.singleShot(400, lambda: (check("CA-16 Ctrl+Enter en cualquier ventana: reproducen todas",
                                              all(not x.player.pause for x in (w, wa, wb)),
                                              str([x.player.pause for x in (w, wa, wb)])),
                                        [setattr(x.player, "pause", True) for x in (w, wa, wb)], done()))
    QTimer.singleShot(1800, go)
at(ca16, 2500)

def rev():
    busy()
    w.set_draw_mode(True)
    w.player.pause = True
    w.go_to_frame(40)
    def go():
        w.tool = "texto"
        L = w.layer
        c = L.video_rect().center().toPoint()
        QTest.mouseClick(L, Qt.LeftButton, Qt.NoModifier, c)
        ed = L.editor
        QTest.keyClicks(ed, "hola")
        QTest.keyClick(ed, Qt.Key_Escape)
        check("revisión: Esc en el texto lo cancela sin salir del modo dibujo", w.draw_mode and L.editor is None
              and w.doc.key_at_frame(40) not in w.doc.drawings)
        QTest.mouseClick(L, Qt.LeftButton, Qt.NoModifier, c)
        QTest.keyClicks(L.editor, "chau")
        QTest.keyClick(L.editor, Qt.Key_Tab)
        d = w.doc.drawings.get(w.doc.key_at_frame(40))
        check("revisión: Tab en el texto lo deja puesto (no cambia de modo)", w.draw_mode and d is not None
              and d.ops[-1][-1] == "chau")
        w.tool = "lapiz"
        w.set_draw_mode(False)
        # cortar y pegar (mover) lleva los dibujos
        w.sel = (w.doc.cut_before(w.position()), w.doc.cut_after(w.position()))
        n0 = len(w._visible())
        w.cut()
        QTimer.singleShot(900, paste)
    def paste():
        w.go_to_frame(0)
        QTimer.singleShot(800, lambda: (w.paste(), check("revisión: cortar y pegar (mover) se lleva el dibujo",
                                                         any(k == 0 for k, _key, _d in w.doc.visible_drawings()),
                                                         str([k for k, _a, _b in w.doc.visible_drawings()])),
                                        QTimer.singleShot(900, done)))
    QTimer.singleShot(900, go)
at(rev, 1000)

def ca17():
    w.show_about()
    check("CA-17 Acerca de: versión 3.7 beta y fecha y hora de compilación",
          about and "3.7 beta" in about[0] and "Compilado" in about[0], about[0][-60:] if about else "")
at(ca17, 3000)

def finish():
    bad = [n for n, ok in checks if not ok]
    print(f"DIBUJOS OK {len(checks) - len(bad)}/{len(checks)}" if not bad else "FALLARON:\n  " + "\n  ".join(bad))
    for x in list(g.WINDOWS):
        x.doc.modified = False
        x.doc.drawings_dirty = False
    app.quit()
at(finish, 1500)
QTimer.singleShot(0, run_next)
app.exec()
