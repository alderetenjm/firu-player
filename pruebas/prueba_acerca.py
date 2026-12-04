"""3.0 beta: Ayuda → Acerca de (autoría, hora con zona, cuatro botones, licencias, inglés).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_acerca.py  → "ACERCA OK n/n"."""
import os, sys, locale, tempfile
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import idioma
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QDesktopServices
opened = []
QDesktopServices.openUrl = staticmethod(lambda u: opened.append(u))
app = QApplication(sys.argv)
app.setApplicationName(g.APP_ID)
app.setStyle(g.AppStyle("Fusion"))
locale.setlocale(locale.LC_NUMERIC, "C")
g.STORE = g.Store()
g.apply_theme()
g.THUMBS = g.ThumbnailWorker()

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def script():
    w = g.new_window(); w.show()
    yield 300
    check("la versión es 3.3 beta", g.APP_VERSION == "3.3 beta")
    d = g.AboutDialog(w)
    t = d.text.text()
    check("Acerca de: nombre y versión", "Firu Player 3.3 beta" in t, t[:60])
    check("Acerca de: autoría con los dos nombres",
          "Creado por Juan Manuel Alderete Núñez con colaboración de Gabriel Elías Sabsay." in t)
    check("Acerca de: ya no dice «hecho para el usuario» ni «GabyPlayer»", "hecho para" not in t and "GabyPlayer" not in t)
    check("Acerca de: la hora de compilación dice la zona", "Compilado el" in t and t.endswith("(hora de Argentina)"), t[-70:])
    names = [b.text() for b in (d.b_copy, d.b_tut, d.b_lic, d.b_dir)]
    check("Acerca de: los cuatro botones", names == ["Copiar información", "Tutorial", "Licencias y créditos…",
                                                      "Carpeta de preferencias"], str(names))

    # zona: con un armado viejo sin BUILD_TZ vale Argentina; con 'local' no se afirma ninguna zona
    import version_build as vb
    old = getattr(vb, "BUILD_TZ", None)
    vb.BUILD_TZ = "local"
    check("hora local: no afirma la zona", "hora de Argentina" not in g.build_when(), g.build_when())
    if old is None:
        del vb.BUILD_TZ
        check("armado viejo sin BUILD_TZ: se toma como Argentina", "hora de Argentina" in g.build_when())
    else:
        vb.BUILD_TZ = old

    # copiar información
    d.copy_info()
    clip = QApplication.clipboard().text()
    check("Copiar información: versión, compilación, sistema, Python, Qt, mpv, FFmpeg y carpeta",
          all(x in clip for x in ("Firu Player 3.3 beta", "Compilado", "Python ", "PySide6", "FFmpeg:", str(g.STORE.path.parent))),
          clip.replace("\n", " | ")[:200])
    check("Copiar información: avisa «¡Copiado!»", d.b_copy.text() == "¡Copiado!")

    # licencias
    html = g.licenses_html()
    check("Licencias: mpv, FFmpeg, Qt, Python y el aviso de que el instalador no los incluye",
          all(x in html for x in ("mpv", "FFmpeg", "Qt y PySide6", "Python", "no los incluye")))
    shown = []
    g.QDialog.exec = lambda self: shown.append(self.windowTitle())
    d.show_licenses()
    check("Licencias y créditos abre su ventana", shown == ["Licencias y créditos"], str(shown))

    # carpeta de preferencias
    d.open_folder()
    check("Carpeta de preferencias: abre la carpeta de estado.json",
          opened and opened[-1].toLocalFile() == str(g.STORE.path.parent), str(opened[-1:] and opened[-1].toLocalFile()))

    # tutorial
    called = []
    w.show_tutorial = lambda: called.append(1)
    d.b_tut.click()
    check("Tutorial: cierra Acerca de y abre el tutorial", called == [1])

    # inglés
    idioma.set_language("en")
    d2 = g.AboutDialog(w)
    te = d2.text.text()
    check("inglés: autoría, hora y botones traducidos",
          "Created by Juan Manuel Alderete Núñez with the collaboration of Gabriel Elías Sabsay." in te
          and "Built on" in te and te.endswith("(Argentina time)")
          and [b.text() for b in (d2.b_copy, d2.b_tut, d2.b_lic, d2.b_dir)] ==
          ["Copy information", "Tutorial", "Licenses and credits…", "Preferences folder"], te[-60:])
    check("inglés: licencias sin textos en español", "Licencia" not in g.licenses_html() and "License" in g.licenses_html())
    idioma.set_language("es")
    for x in list(g.WINDOWS):
        x.doc.modified = False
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
QTimer.singleShot(800, step)
app.exec()
n = sum(1 for _n, ok in checks if ok)
print(f"ACERCA {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
