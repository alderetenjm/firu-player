"""3.0 beta: girar y espejar (menú, atajos, alcance, preguntas, deshacer, pantalla).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_girar.py   → "GIRAR OK n/n"."""
import os, subprocess, sys, locale, tempfile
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
asked = []
answer = ["seguir"]
def hook(text, options):
    asked.append((text, [k for k, _ in options]))
    ks = [k for k, _ in options]
    return (answer[0] if answer[0] in ks else ks[0], [], False, False)
g.ASK_HOOK = hook

if not os.path.exists("g640.mp4"):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30",
                    "-frames:v", "150", "-c:v", "libx264", "-pix_fmt", "yuv420p", "g640.mp4"], check=True)

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def script():
    w = g.new_window(); w.show(); w.resize(960, 600)
    w.load_path("g640.mp4")
    yield 1200
    check("preferencias con los valores de fábrica", g.pref("rot_size") == "preguntar" and g.pref("rot_corners") == "negro")
    # --- menú, atajos, botón ----------------------------------------------------------------------------------------
    names = {a.text().replace("&", "") for a in w.rotate_menu.actions()}
    check("menú Edición → Girar y espejar tiene las 6 acciones", {"Girar a la derecha", "Girar a la izquierda",
          "Espejo horizontal", "Espejo vertical", "Ángulo…", "Restablecer el giro"} <= names, str(names))
    sc = {a.text().replace("&", ""): a.shortcut().toString() for a in w.rotate_menu.actions() if a.shortcut()}
    check("atajos de fábrica Ctrl+R / Ctrl+Shift+R / Ctrl+H / Ctrl+Shift+H",
          sc.get("Girar a la derecha") == "Ctrl+R" and sc.get("Girar a la izquierda") == "Ctrl+Shift+R"
          and sc.get("Espejo horizontal") == "Ctrl+H" and sc.get("Espejo vertical") == "Ctrl+Shift+H", str(sc))
    check("hay un botón «girar» en la barra de íconos", "girar" in w.acts and w.toolbar.widgetForAction(w.acts["girar"]))
    check("sin giros, mpv no tiene filtros de más", not str(w.player["vf"] or "").strip("[]"))

    # --- toda la película ---------------------------------------------------------------------------------------------
    w.transform("girar", 90)
    yield 800
    check("girar 90° toda la película: tramo con rot 90 y tamaño 360×640", w.doc.segments[0].rot == 90 and
          w.doc.frame_size() == (360, 640), str(w.doc.frame_size()))
    check("girar marca la edición como modificada (pregunta al cerrar)", w.doc.modified is True)
    check("pregunta del tamaño: se hizo (preferencia «preguntar»)", any("pasa de" in t for t, _o in asked), str(asked))
    check("mpv recibió un filtro", "lavfi" in str(w.player["vf"]) or "transpose" in str(w.player["vf"]), str(w.player["vf"]))
    w.undo()
    yield 600
    check("deshacer: vuelve al original y mpv sin filtro", w.doc.segments[0].rot == 0 and w.doc.frame_size() == (640, 360)
          and not str(w.player["vf"] or "").strip("[]"), str(w.player["vf"]))
    w.redo()
    yield 600
    check("rehacer: vuelve a 90°", w.doc.segments[0].rot == 90)

    # --- espejo, restablecer ------------------------------------------------------------------------------------------
    w.transform("restablecer")
    check("restablecer: orientación original", w.doc.segments[0].rot == 0 and not w.doc.segments[0].flip)
    n_hist = len(w.doc.undo_stack)
    check("restablecer de nuevo no hace nada ni deja un paso", w.transform("restablecer") is False and
          len(w.doc.undo_stack) == n_hist)
    w.transform("espejo_h")
    check("espejo horizontal: flip y el tamaño no cambia", w.doc.segments[0].flip and w.doc.frame_size() == (640, 360))
    w.transform("restablecer")
    yield 300

    # --- selección I–O ---------------------------------------------------------------------------------------------------
    w.sel = (1.0, 2.0)
    asked.clear()
    answer[0] = "mantener"
    w.transform("girar", 90)
    yield 600
    rots = [(round(s.start, 2), round(s.end, 2), s.rot) for s in w.doc.segments]
    check("con selección: sólo ese tramo gira (3 tramos)", len(w.doc.segments) == 3 and
          [s.rot for s in w.doc.segments] == [0, 90, 0], str(rots))
    check("pregunta de tamaño: «mantener» conserva el tamaño de la película", w.doc.frame_size() == (640, 360) or
          not any("pasa de" in t for t, _o in asked), str(w.doc.frame_size()))
    w.undo()
    w.sel = None
    yield 400

    # --- desde el cabezal ---------------------------------------------------------------------------------------------
    w.go_to_frame(75)
    yield 300
    w.transform("girar", 90, True)
    yield 500
    check("desde el cabezal hasta el final: 2 tramos, el segundo girado", len(w.doc.segments) == 2 and
          w.doc.segments[0].rot == 0 and w.doc.segments[1].rot == 90, str([(s.start, s.end, s.rot) for s in w.doc.segments]))
    w.undo()
    yield 400

    # --- ángulo libre: pregunta de esquinas, relativo -----------------------------------------------------------------------
    asked.clear()
    answer[0] = "negro"
    g.STORE.data["rot_corners"] = "preguntar"
    g.STORE.data["rot_size"] = "seguir"
    w.transform("girar", 30)
    yield 500
    check("ángulo libre: pregunta por las esquinas y las guarda", any("esquinas" in t for t, _o in asked) and
          w.doc.corners == "negro", str(asked))
    w.transform("girar", 10)
    check("ángulo libre es relativo: 30°+10° = 40°", abs(w.doc.segments[0].rot - 40) < 1e-6, str(w.doc.segments[0].rot))
    check("vista previa del ángulo no cambia la edición", (w.preview_angle(5.0) or True) and
          abs(w.doc.segments[0].rot - 40) < 1e-6)
    w._apply_video_filters()
    w.transform("restablecer")
    yield 300

    # --- dibujos acompañan la imagen -----------------------------------------------------------------------------------------
    key = w.doc.key_at_frame(10)
    w.doc.change_drawings({key: D.Dibujo(ops=(("lapiz", "#ff0000", 0.01, ((0.1, 0.1), (0.6, 0.5))),))})
    w._after_drawing_change()
    before = w.doc.drawings[key]
    answer[0] = "seguir"
    w.transform("girar", 90)
    yield 500
    after = list(w.doc.drawings.values())[0]
    check("los dibujos se mueven con la imagen al girar", after != before)
    w.undo()
    yield 400
    check("deshacer también devuelve los dibujos", list(w.doc.drawings.values())[0] == before)

    # --- preferencias ----------------------------------------------------------------------------------------------------
    g.STORE.data["rot_size"] = "seguir"
    asked.clear()
    w.transform("girar", 90)
    check("con «seguir» en Preferencias no pregunta el tamaño", not any("pasa de" in t for t, _o in asked))

    # --- guardado y recuperación ---------------------------------------------------------------------------------------------
    p = os.path.join(cfg, "t.firuedit")
    w.doc.save_edit(p)
    d2 = g.Doc.load_edit(p)[0]
    check("la edición guardada conserva el giro", d2 is not None and d2.segments[0].rot == 90)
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
print(f"GIRAR {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
