"""Pruebas de lo que pidió el usuario para la 1.2 (entra en la 2.0 beta).

Correr desde pruebas/videos:  xvfb-run -a python3 ../prueba_beta20.py
Termina con "BETA20 OK n/n" o con la lista de lo que falló.
"""
import time, json, os, subprocess, sys, locale, tempfile
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import edicion
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox, QDialog, QMenu
from PySide6.QtCore import QTimer, Qt, QPoint, QPointF, QEvent
from PySide6.QtGui import QWheelEvent, QMouseEvent
from PySide6.QtTest import QTest
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
QMessageBox.information = staticmethod(lambda *a, **k: print("INFO:", a[2] if len(a) > 2 else a))
QMessageBox.warning = staticmethod(lambda *a, **k: print("WARN:", a[2] if len(a) > 2 else a))
app = QApplication(sys.argv)
app.setApplicationName(g.APP_ID)
app.setStyle(g.AppStyle("Fusion"))
locale.setlocale(locale.LC_NUMERIC, "C")
g.STORE = g.Store()
g.tema.system_is_dark = lambda app: False          # tema claro: así se nota que las barras fijas son grises
g.apply_theme()
g.THUMBS = g.ThumbnailWorker()

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

# las preguntas se contestan solas: (texto, opciones) -> respuesta
asked = []
answers = []
def hook(text, options):
    asked.append(text)
    r = answers.pop(0) if answers else ("ok", [1], False, False)
    print("  PREGUNTA:", text.replace("\n", " "), "->", r)
    return r
g.ASK_HOOK = hook

T = [0]
def at(f, dt=500):
    T[0] += dt
    QTimer.singleShot(T[0], f)

def pixel(win, x=None, y=None):
    im = win.player.screenshot_raw("video")
    x = im.width // 2 if x is None else x
    y = im.height // 2 if y is None else y
    return im.size, im.getpixel((x, y))[:3]

def near(c, ref, tol=60):
    return all(abs(a - b) <= tol for a, b in zip(c, ref))

w = g.new_window()
w.show()
w.load_path("plano2.mp4")             # 72 cuadros, 1280x720

# ---------------------------------------------------------------- barras
def bars():
    top_btns = w.top.findChildren(type(w.b_export))
    check("Exportar va en el renglón del nombre", w.b_export in top_btns and w.b_export not in w.bar.findChildren(type(w.b_export)))
    check("la chinche va en el renglón del nombre", w.b_pin in top_btns)
    hl = w.b_export.parentWidget().layout()
    order = [hl.itemAt(i).widget() for i in range(hl.count())]
    idx = [order.index(x) for x in (w.lbl_title, w.b_export, w.b_icons, w.b_pin, w.b_min, w.b_max, w.b_close)]
    check("orden: nombre · Exportar · íconos · chinche · — □ ✕", idx == sorted(idx), str(idx))
    check("Exportar despliega la lista (sin formato predeterminado)",
          w.b_export.popupMode() == g.QToolButton.InstantPopup and w.b_export.menu() is not None
          and any(a.text().startswith("Para WhatsApp") for a in w.b_export.menu().actions()))
    shown = []
    w.b_export.showMenu = lambda: shown.append("menu")
    w._show_overlay()
    w.shortcut_actions["exportar_pred"].trigger()
    check("Ctrl+E abre la misma lista", shown == ["menu"]
          and any(k == "Ctrl+E" for k in w.shortcut_actions["exportar_pred"].shortcut().toString().split(", ")),
          str(shown))
    tb_names = [n for n, a in w.acts.items() if w.toolbar.widgetForAction(a) is not None]
    check("barra de íconos sin Exportar ni + / − del zoom, con «Sin zoom»",
          "exportar" not in w.acts and "zoom_mas" not in tb_names and "zoom_menos" not in tb_names
          and "sin_zoom" in tb_names, str(tb_names))
    check("las teclas + / − siguen andando", "+" in w.acts["zoom_mas"].shortcut().toString())
    check("velocidades: un botón con la lista (de fábrica)", w.b_speed.isVisible() and not w.speed_box.isVisible())
    w.set_speed(0.5)
    check("el botón muestra la velocidad actual", w.b_speed.text() == "50%", w.b_speed.text())
    w.set_speed(1.0)
    check("volumen: sólo el parlante en la barra", w.vol.parentWidget() is w.vol_pop and not w.vol_pop.isVisible())
    w.b_mute.entered.emit()
    check("al pasar el mouse aparece la barrita para arriba",
          w.vol_pop.isVisible() and w.vol.orientation() == Qt.Vertical
          and w.vol_pop.geometry().bottom() <= w.b_mute.mapTo(w.stage, QPoint(0, 0)).y())
    v0 = w.vol.value()
    w.b_mute.wheel.emit(-2.0)
    check("la rueda sobre el parlante baja el volumen", w.vol.value() == v0 - 10, f"{v0} -> {w.vol.value()}")
    w.b_mute.wheel.emit(2.0)
    w.vol_pop.hide()
    check("línea de tiempo ≈ 3/4 del ancho", w.timeline.width() >= 0.62 * w.bar.width(),
          f"{w.timeline.width()} de {w.bar.width()}")
at(bars, 2500)

def pinned():
    w._set_pinned(True)
    check("barras fijas: gris oscuro aunque Windows esté en claro",
          w.top.property("dark") is True and w.bar.property("dark") is True and w.top.property("floating") is False)
    img = w.bar.grab().toImage()
    c = img.pixelColor(img.width() - 3, img.height() // 2)
    check("…y se ven oscuras", c.lightness() < 60, f"lightness {c.lightness()}")
    g.STORE.data["pinned_style"] = "windows"
    w.apply_prefs()
    img = w.bar.grab().toImage()
    c = img.pixelColor(img.width() - 3, img.height() // 2)
    check("preferencia «colores de Windows»: barras claras", c.lightness() > 180, f"lightness {c.lightness()}")
    g.STORE.data["pinned_style"] = "gris"
    w.apply_prefs()
    w._set_pinned(False)
at(pinned)

def atajos():
    seen = []
    orig = g.PrefsDialog.exec
    g.PrefsDialog.exec = lambda self: (seen.append(self.tabs.currentWidget() is self.keys), QDialog.Rejected)[1]
    w.show_help()
    g.PrefsDialog.exec = orig
    check("botón Atajos / F1 → Preferencias → Atajos", seen == [True])
    dlg = g.PrefsDialog(w)
    page = dlg.keys
    r = next(i for i in range(page.table.rowCount()) if page.table.item(i, 1).text() == "Loop")
    page.table.setCurrentCell(r, 0)
    check("el detalle del atajo aparece al elegir el renglón", "Repite" in page.detail.text(), page.detail.text())
    tabs = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
    check("Preferencias tiene la pestaña «Edición»", "Edición" in tabs, str(tabs))
    dlg.deleteLater()
at(atajos)

def zoom_fs():
    w.player.pause = True
    w.video.set_zoom(1.0)
    pos = QPointF(w.video.width() / 2, w.video.height() / 2)
    ev = QMouseEvent(QEvent.MouseButtonDblClick, pos, w.video.mapToGlobal(pos), Qt.LeftButton, Qt.LeftButton,
                     Qt.NoModifier)
    QApplication.sendEvent(w.video, ev)
    QTimer.singleShot(600, lambda: (check("doble clic con zoom → pantalla completa con el mismo zoom",
                                          w.isFullScreen() and abs(w.video.zoom - 1.0) < 1e-6,
                                          f"fs={w.isFullScreen()} zoom={w.video.zoom}"),
                                    w.toggle_fullscreen(), w.video.reset_zoom()))
at(zoom_fs)

# ---------------------------------------------------------------- imágenes
def one_image():
    asked.clear()
    w.go_to_frame(10)
    def go():
        answers.append(("ok", [5], False, False))
        n0 = w.doc.total_frames()
        w.insert_paths([os.path.abspath("rojo_chico.png")])
        check("una imagen: pregunta la duración en cuadros, arrancando en 1",
              len(asked) == 1 and "cuadros" in asked[0], str(asked))
        check("…y entran 5 cuadros después del cuadro 10",
              w.doc.total_frames() == n0 + 5 and w.doc.segments[1].image and w.doc.segments[1].frame_count() == 5,
              str([(os.path.basename(s.path), s.frame_count()) for s in w.doc.segments]))
    QTimer.singleShot(500, go)
at(one_image, 1200)

def one_image_px():
    w.go_to_frame(12)
    QTimer.singleShot(900, lambda: (lambda r: check(
        "en pantalla: la imagen chica va a su tamaño, centrada, con bordes negros",
        r[0] == (1280, 720) and near(r[1], (255, 0, 0)) and near(pixel(w, 20, 20)[1], (0, 0, 0)), str(r)))(pixel(w)))
at(one_image_px, 1500)

def many_images():
    asked.clear()
    w.go_to_frame(0)
    def go():
        n0 = w.doc.total_frames()
        files = [os.path.abspath(f) for f in ("serie10.png", "serie2.png", "serie1.png")]
        w.insert_paths(files)
        segs = w.doc.segments[:3]
        check("varias imágenes: 1 cuadro cada una, sin preguntar", not asked and w.doc.total_frames() == n0 + 3
              and all(s.image and s.frame_count() == 1 for s in segs))
        check("…en el primer cuadro van adelante de todo, en orden natural (1, 2, 10)",
              [os.path.basename(s.path) for s in segs] == ["serie1.png", "serie2.png", "serie10.png"],
              str([os.path.basename(s.path) for s in segs]))
    QTimer.singleShot(600, go)
at(many_images, 1500)

def many_px():
    res = []
    def grab(k, then):
        w.go_to_frame(k)
        QTimer.singleShot(700, lambda: (res.append(pixel(w)[1]), then()))
    def done():
        check("en pantalla: azul, amarillo, magenta y después el video",
              near(res[0], (0, 0, 255)) and near(res[1], (255, 255, 0)) and near(res[2], (255, 0, 255))
              and not near(res[3], (255, 0, 255)), str(res))
    grab(0, lambda: grab(1, lambda: grab(2, lambda: grab(3, done))))
at(many_px, 1500)

def end_drop():
    asked.clear()
    w.go_to_frame(w.doc.total_frames() - 1)
    def go():
        answers.append(("ok", [2], False, False))
        n0 = w.doc.total_frames()
        w.insert_paths([os.path.abspath("verde_grande.png")])
        print("  DEBUG fin:", w.doc.global_frame(w.position()), n0, [(os.path.basename(x.path), x.frame_count()) for x in w.doc.segments])
        check("parado en el último cuadro, la imagen va al final", w.doc.segments[-1].image and
              os.path.basename(w.doc.segments[-1].path) == "verde_grande.png" and w.doc.total_frames() == n0 + 2)
    QTimer.singleShot(700, go)
at(end_drop, 3500)

def big_px():
    w.go_to_frame(w.doc.total_frames() - 1)
    QTimer.singleShot(900, lambda: (lambda r: check(
        "la imagen grande se achica hasta entrar (sin recortar)", r[0] == (1280, 720) and near(r[1], (0, 255, 0))
        and near(pixel(w, 5, 5)[1], (0, 255, 0)), str(r)))(pixel(w)))
at(big_px, 1500)

def export_px():
    out = os.path.abspath("beta20_export.mp4")
    args = ["-nostdin"] + g.export_args(w.doc, "h264", out, w.fit_mode())
    r = subprocess.run([g.find_tool("ffmpeg")] + args, capture_output=True, text=True)
    def frame_px(n, x, y):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", out, "-vf", f"select=eq(n\\,{n})", "-frames:v", "1",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        i = (y * 1280 + x) * 3
        return tuple(raw[i:i + 3])
    nb = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                         "stream=nb_read_frames,width,height", "-of", "csv=p=0", out], capture_output=True,
                        text=True).stdout.strip()
    k_red = 3 + 11          # 3 de la serie + 11 cuadros del video antes del rojo
    check("exportado: mismos cuadros que la línea de tiempo", r.returncode == 0 and
          nb == f"1280,720,{w.doc.total_frames()}", nb + r.stderr[-300:])
    check("exportado: la imagen chica con bordes negros, sin agrandar",
          near(frame_px(k_red, 640, 360), (255, 0, 0)) and near(frame_px(k_red, 20, 20), (0, 0, 0)),
          f"{frame_px(k_red, 640, 360)} {frame_px(k_red, 20, 20)}")
    check("exportado: la serie en orden", near(frame_px(0, 640, 360), (0, 0, 255))
          and near(frame_px(2, 640, 360), (255, 0, 255)))
at(export_px, 1200)

# ---------------------------------------------------------------- ventana vacía y "no volver a preguntar"
w2 = None
def empty_window():
    global w2
    asked.clear()
    w2 = g.new_window(near=w)
    answers.append(("ok", [12, 3], False, True))     # 12 cps, 3 cuadros, «en esta edición»
    w2.insert_paths([os.path.abspath("rojo_chico.png")])
    check("imagen en ventana vacía: pregunta los cps y la duración en la misma ventana",
          len(asked) == 1 and "por segundo" in asked[0] and "dura" in asked[0], str(asked))
    check("…y queda a 12 cps, 3 cuadros", w2.doc.total_frames() == 3 and abs(w2._fps() - 12) < 1e-6,
          f"{w2.doc.total_frames()} {w2._fps()}")
    asked.clear()
    w2.go_to_frame(1)
    w2.insert_paths([os.path.abspath("serie1.png")])
    check("«no volver a preguntar en esta edición»: no vuelve a preguntar", not asked)
    path = os.path.abspath("beta20.firuedit")
    w2._save_edit_to(path)
    data = json.load(open(path, encoding="utf-8"))
    check("…se guarda dentro del .firuedit", data.get("no_preguntar", {}).get("img_one") == 3, str(data.get("no_preguntar")))
    d3, _m = g.Doc.load_edit(path)
    check("…y vale al reabrirlo", d3.no_ask.get("img_one") == 3 and any(s.image for s in d3.segments))
    asked.clear()
    answers.append(("ok", [4], True, False))         # «no volver a preguntar» → Preferencias
    w.go_to_frame(5)
    QTimer.singleShot(700, lambda: (w.insert_paths([os.path.abspath("serie2.png")]),
                                    check("«no volver a preguntar»: se guarda en Preferencias",
                                          g.pref("img_one") == 4, str(g.pref("img_one"))),
                                    asked.clear(), w.insert_paths([os.path.abspath("serie2.png")]),
                                    check("…y ya no pregunta", not asked)))
at(empty_window, 1500)

def fit_ask():
    asked.clear()
    g.STORE.data["fit"] = "preguntar"
    w3 = g.new_window(near=w)
    w3.load_path("plano2.mp4")
    def go():
        answers.append(("estirar", [], False, False))
        w3.go_to_frame(5)
        QTimer.singleShot(500, lambda: (w3.insert_paths([os.path.abspath("frames.mov")]),
                                        check("tamaño distinto con «preguntar»: pregunta qué hacer",
                                              len(asked) == 1 and "otro tamaño" in asked[0], str(asked)),
                                        check("…y usa la respuesta", w3.fit_mode() == "estirar" and
                                              "scale=1280:720" in str(w3.player["vf"])),
                                        g.STORE.data.update(fit="encajar")))
    QTimer.singleShot(1500, go)
at(fit_ask, 4000)

# ---------------------------------------------------------------- super play
def super_play():
    wa = g.new_window(near=w)
    wa.load_path("plano2.mp4")
    def go():
        for x in g.WINDOWS:
            if not x.doc.empty:
                x.player.pause = True
        wa.go_to_frame(wa.doc.total_frames() - 1)
        w.go_to_frame(5)
        w.activateWindow(); w.raise_()
        def play():
            t0 = time.monotonic()
            g.play_all_windows()
            def poll():
                ws = [w, wa]
                if all(not x.player.pause for x in ws) or time.monotonic() - t0 > 4:
                    print(f"  (todas arrancaron a los {time.monotonic() - t0:.2f} s)")
                    QTimer.singleShot(900, lambda: after(wa))
                else:
                    QTimer.singleShot(30, poll)
            poll()
        QTimer.singleShot(800, play)
    def after(wa):
        ws = [w, wa]
        check("super play: todas las ventanas reproducen", all(not x.player.pause for x in ws),
              str([x.player.pause for x in ws]))
        fa, fw = wa.doc.global_frame(wa.position()), w.doc.global_frame(w.position())
        check("…todas se paran en el cuadro de la ventana activa (beta 2)", fw >= 5 and abs(fa - fw) <= 3,
              f"{fa} {fw}")
        g.play_all_windows()
        QTimer.singleShot(400, again)
    def again():
        ws = [w, wa]
        check("no hay super stop: si todas reproducen, siguen reproduciendo (alineadas)",
              all(not x.player.pause for x in ws))
        for x in ws:
            x.player.pause = True
        # la activa está en el último cuadro: todas arrancan desde el principio
        wa.go_to_frame(wa.doc.total_frames() - 1)
        w.go_to_frame(30)
        wa.activateWindow(); wa.raise_()
        QTimer.singleShot(600, lambda: (g.play_all_windows(), QTimer.singleShot(500, last)))
    def last():
        check("…si la activa está en el último cuadro, todas arrancan desde el principio",
              w.position() < 1.5 and wa.position() < 1.5, f"{w.position():.2f} {wa.position():.2f}")
        for x in g.WINDOWS:
            if not x.doc.empty:
                x.player.pause = True
    QTimer.singleShot(1500, go)
at(super_play, 1500)

def single_instance():
    srv = g.InstanceServer(app)
    check("instancia única: escucha", srv.ok)
    n0 = len(g.WINDOWS)
    code = ("import sys; sys.path.insert(0, %r); from PySide6.QtCore import QCoreApplication; "
            "a = QCoreApplication([]); import firuplayer as g; "
            "print('PASADO' if g.send_to_running_instance([%r]) else 'NO')") % (
        os.path.join(HERE, ".."), os.path.abspath("frames.mov"))
    p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    def wait():
        if p.poll() is None:
            QTimer.singleShot(200, wait)
            return
        out = p.stdout.read().strip()
        QTimer.singleShot(800, lambda: check("otro proceso le pasa el archivo y se cierra; se abre en una ventana más",
                                             out == "PASADO" and len(g.WINDOWS) == n0 + 1 and
                                             g.WINDOWS[-1].doc.file and g.WINDOWS[-1].doc.file.endswith("frames.mov"),
                                             f"{out} {n0}->{len(g.WINDOWS)}"))
    wait()
at(single_instance, 4500)

def finish():
    bad = [n for n, ok in checks if not ok]
    print(f"BETA20 OK {len(checks) - len(bad)}/{len(checks)}" if not bad else "FALLARON:\n  " + "\n  ".join(bad))
    for x in list(g.WINDOWS):
        x.doc.modified = False
    app.quit()
at(finish, 6000)
app.exec()
