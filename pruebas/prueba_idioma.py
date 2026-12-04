"""Idioma (REQ-B3-10): en inglés se ve todo en inglés y los atajos que cambió el usuario siguen andando.

Correr desde pruebas/videos:  xvfb-run -a python3 ../prueba_idioma.py      → "IDIOMA OK n/n"
"""
import os, sys, locale, tempfile, json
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
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
app = QApplication(sys.argv)
app.setApplicationName(g.APP_ID)
locale.setlocale(locale.LC_NUMERIC, "C")
checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

check("de fábrica: el idioma del sistema", idioma.resolve("sistema") in ("es", "en"))
g.STORE = g.Store()
check("preferencia de fábrica «sistema»", g.pref("language") == "sistema")
# atajos cambiados en español (ids de la 1.1: 'loop' por nombre, 'ir_al_principio' sacado del texto)
g.STORE.data["shortcuts"] = {"loop": ["Ctrl+R"], "ir_al_principio": ["Ctrl+H"], "exportar_pred": ["Ctrl+Shift+X"]}
g.STORE.data["language"] = "en"
idioma.set_language(idioma.resolve(g.STORE.data["language"]))
g.apply_theme()
w = g.new_window()
titles = [a.text() for a in w.mbar.actions()]
check("menús en inglés", titles[:3] == ["&File", "&Edit", "&Playback"], str(titles))
a = w.shortcut_actions["ir_al_principio"]
check("acciones en inglés", a.text() == "Go to start", a.text())
check("los atajos cambiados se mantienen en inglés", a.shortcut().toString() == "Ctrl+H"
      and w.shortcut_actions["loop"].shortcut().toString() == "Ctrl+R"
      and w.shortcut_actions["exportar_pred"].shortcut().toString() == "Ctrl+Shift+X")
check("botón Exportar en inglés", w.b_export.text() == "Export ▾", w.b_export.text())
ok = True
try:
    p = g.PrefsDialog(w)
    tabs = [p.tabs.tabText(i) for i in range(p.tabs.count())]
    check("Preferencias en inglés", tabs == ["General", "Edit", "Sound", "Window", "Keyboard shortcuts"], str(tabs))
    rows = [p.keys.table.item(r, 1).text() for r in range(p.keys.table.rowCount())]
    check("tabla de atajos en inglés", "Go to start" in rows and "Loop" in rows and "Ir al principio" not in rows)
    e = g.ExportDialog(w, dict(g.F.DEFAULT_CUSTOM))
    check("Más formatos en inglés", e.windowTitle() == "Export — more formats" and "Result:" in e.summary.text(),
          e.summary.text())
    d = g.AskDialog(w, g._("¿Cuánto dura «{name}»?").format(name="x.png"), [("ok", g._("Aceptar"))],
                    pref_tab=g._("Edición"), doc_option=True, numbers=[w._dur_spin()])
    check("ventana de pregunta en inglés", d.cb_pref.text() == "Don't ask again"
          and d.cb_doc.text() == "Don't ask again in this edit")
    check("ayuda en inglés", "Super play" in g.help_html() and "Reproducir" not in g.help_html())
except Exception as ex:
    import traceback; traceback.print_exc(); ok = False
check("todo abre sin errores en inglés", ok)
idioma.set_language("es")
check("volver a español", g._("Aceptar") == "Aceptar")
bad = [n for n, ok in checks if not ok]
print(f"IDIOMA OK {len(checks) - len(bad)}/{len(checks)}" if not bad else "FALLARON:\n  " + "\n  ".join(bad))
QTimer.singleShot(200, app.quit)
app.exec()
