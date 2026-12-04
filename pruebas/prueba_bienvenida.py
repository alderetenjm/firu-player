"""3.0 beta: asistente de primera ejecución, recorrido, lecciones y aviso.
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_bienvenida.py  → "BIENVENIDA OK n/n"."""
import os, sys, json, locale, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import bienvenida as B
import idioma
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, Qt
from PySide6.QtTest import QTest
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
app = QApplication(sys.argv)
app.setApplicationName(g.APP_ID)
app.setStyle(g.AppStyle("Fusion"))
locale.setlocale(locale.LC_NUMERIC, "C")
checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

# --- primera vez / usuario existente (sin ventanas) -------------------------------------------------------------------
st_dir = os.path.join(cfg, g.APP_ID)
s1 = g.Store()
check("sin estado.json: es la primera vez", s1.fresh is True)
s1.save()
s2 = g.Store()
check("con estado.json: no es la primera vez", s2.fresh is False)
open(s2.path, "w").write("{{{ roto")
check("estado.json ilegible: se trata como primera vez", g.Store().fresh is True)
os.remove(s2.path)

g.STORE = g.Store()
g.apply_theme()
g.THUMBS = g.ThumbnailWorker()
g.STORE.save()
base = dict(g.STORE.data)
idioma.set_language("es")

def script():
    hidden = g.PlayerWindow(); g.WINDOWS.append(hidden)         # como en main(): crea los atajos sin mostrarse
    # --- CA-A2: saltar no cambia ninguna preferencia --------------------------------------------------------------------
    wz = B.Wizard(g)
    wz.show()
    before = json.dumps({k: v for k, v in g.STORE.data.items() if k != "onboarding"}, sort_keys=True)
    wz.skip()
    after = json.dumps({k: v for k, v in g.STORE.data.items() if k != "onboarding"}, sort_keys=True)
    check("Saltar: ninguna preferencia cambia", before == after)
    check("Saltar: queda marcado como hecho", g.STORE.data.get("onboarding", {}).get("hecho") is True)
    g.STORE.data.pop("onboarding", None)

    # --- Esc equivale a saltar ----------------------------------------------------------------------------------------------
    wz = B.Wizard(g); wz.show()
    wz.reject()
    check("Esc / cerrar equivale a Saltar", wz.finished_how == "saltado" and g.STORE.data["onboarding"]["hecho"])
    g.STORE.data.pop("onboarding", None)

    # --- CA-A3: tarjetas de uso -----------------------------------------------------------------------------------------------
    g.STORE.data["shortcuts"] = {"deshacer": ["Ctrl+Shift+U"]}
    exp = {"ver": {"play_on_open": True}, "editar": {"show_icons": True},
           "animacion": {"time_mode": "cuadros", "arrow_audio": True, "show_icons": True}, "fabrica": {}}
    ok = True
    for pid, over in exp.items():
        wz = B.Wizard(g); wz.show()
        wz.pick_profile(pid)
        want = {**B.FACTORY, **over}
        marked = {k: next(v for (kk, v), b in wz.cfg_btns.items() if kk == k and b.isChecked()) for k in B.FACTORY}
        if marked != want:
            ok = False; print("   ", pid, marked, want)
        wz.finish("saltado") if False else None
        wz.finished_how = "x"; wz.close()
    check("cada tarjeta deja marcados los valores de la tabla", ok)
    wz = B.Wizard(g); wz.show()
    wz.pick_profile("animacion")
    check("elegir la tarjeta todavía no guarda nada", g.STORE.data.get("time_mode", "tc") == "tc")
    wz.go(2)
    wz.apply()
    check("«Siguiente» en la pantalla 3 guarda en las claves", g.STORE.data["time_mode"] == "cuadros" and
          g.STORE.data["arrow_audio"] is True and g.STORE.data["show_icons"] is True)
    check("no toca los atajos", g.STORE.data["shortcuts"] == {"deshacer": ["Ctrl+Shift+U"]})
    wz.set_value("play_on_open", True)
    check("un ajuste se puede cambiar a mano", wz.vals["play_on_open"] is True)

    # --- CA-A6: atajos esenciales muestran los actuales ---------------------------------------------------------------------------
    wz.go(3)
    labels = {l.property("sid"): l.text() for l in wz.findChildren(B.QLabel) if l.property("sid")}
    check("la pantalla final muestra el atajo cambiado", "U" in labels.get("deshacer", "") and "Ctrl" in labels["deshacer"],
          str(labels.get("deshacer")))
    check("y el de fábrica de los demás", labels.get("play___pausa") and labels.get("entrada") == "I", str(labels))
    check("resumen de lo elegido, una línea por ajuste", wz.summary_text().count("\n") == 5)
    wz.finished_how = "x"; wz.close()
    g.STORE.data.pop("shortcuts", None)
    for k, v in B.FACTORY.items():
        g.STORE.data[k] = v

    # --- CA-A4: idioma ------------------------------------------------------------------------------------------------------------
    wz = B.Wizard(g); wz.show()
    t_es = wz.title.text()
    wz.set_lang("en")
    check("cambiar el idioma retraduce el asistente", wz.title.text() != t_es and idioma.LANG == "en", wz.title.text())
    check("y guarda la preferencia", g.STORE.data["language"] == "en")
    wz.pick_profile("ver"); wz.set_lang("es")
    check("no se pierde lo elegido al cambiar de idioma", wz.vals["play_on_open"] is True and wz.profile == "ver")
    wz.finished_how = "x"; wz.close()
    g.STORE.data["language"] = "sistema"

    # --- tour: clip de práctica y pasos ------------------------------------------------------------------------------------------
    clip = B.make_practice(g)
    check("el clip de práctica se genera", clip and os.path.getsize(clip) > 1000, str(clip))
    n_recent = list(g.STORE.data["recent"])
    tour = B.Tour(g, B.STEP_NAMES, clip)
    tour.start()
    yield 1500
    w = tour.win
    check("el recorrido abre una ventana con el clip", w is not None and not w.doc.empty)
    check("el clip no queda en «Recientes»", g.STORE.data["recent"] == n_recent)
    w.player.pause = True
    yield 300

    def wait_step(i, why):
        for _n in range(20):
            tour.poll()
            yield 250
            if tour.i > i or tour.done:
                break
        check(f"paso {i + 1} ({tour.steps[i]}): " + why, tour.i > i or tour.done, f"i={tour.i}")

    w.player.pause = not w.player.pause
    yield from wait_step(0, "avanza al pausar/reproducir")
    w.timeline.scrub_ended.emit()
    yield from wait_step(1, "avanza al terminar un arrastre")
    w.player.pause = True
    for f in (3, 4, 5, 6):
        w.go_to_frame(f); yield 250; tour.poll()
    yield from wait_step(2, "avanza yendo cuadro a cuadro")
    w._pinned = not w._pinned
    yield from wait_step(3, "avanza al fijar las barras")
    w.go_to_frame(48); yield 500; w.mark_in(); w.go_to_frame(96); yield 500; w.mark_out()
    yield 300
    w.delete(); yield 400; tour.poll()
    w.undo(); yield 600
    yield from wait_step(4, "avanza al cortar y deshacer")
    w.video.set_zoom(1.0) if hasattr(w.video, "set_zoom") else setattr(w.video, "zoom", 1.0)
    yield from wait_step(5, "avanza al hacer zoom")
    w.b_export.menu().aboutToShow.emit()
    yield from wait_step(6, "avanza al abrir Exportar")
    yield 800
    check("el recorrido terminó y cerró su ventana", tour.done and tour.win is None)
    check("el clip sigue sin estar en «Recientes» ni con loop", g.STORE.data["recent"] == n_recent and
          not any("practica" in k for k in g.STORE.data["loop"]))

    # «Siguiente» siempre avanza
    t2 = B.Tour(g, ["sumar", "ventanas"], clip); t2.start(); yield 800
    t2.advance(); check("«Siguiente» avanza aunque no se haga la acción", t2.i == 1)
    t2.stop(); yield 300
    check("«Saltar recorrido» cierra", t2.done and t2.win is None)

    # --- instancia única: archivos que llegan durante el asistente ------------------------------------------------------------------
    g.WIZARD_ACTIVE = True
    n_w = len(g.WINDOWS)
    g.open_from_outside([clip])
    check("un archivo recibido durante el asistente espera", g.PENDING_FILES == [clip] and len(g.WINDOWS) == n_w)
    g.WIZARD_ACTIVE = False
    g.PENDING_FILES.clear()

    # --- el asistente completo, de punta a punta (run_wizard con su recorrido en el medio) -----------------------------------------------
    g.STORE.data.pop("onboarding", None)
    log = []
    def drive(n=[0]):
        dlgs = [x for x in app.topLevelWidgets() if isinstance(x, B.Wizard) and x.finished_how is None]
        d = dlgs[-1] if dlgs else None
        if d is None:
            QTimer.singleShot(200, drive); return
        if d.index == 0 and n[0] == 0:
            n[0] = 1; d.next(); QTimer.singleShot(200, drive); return      # idioma → uso
        if d.index == 1 and n[0] == 1:
            n[0] = 2; d.pick_profile("editar"); d.next(); QTimer.singleShot(200, drive); return   # → configuración
        if d.index == 2 and n[0] == 2:
            n[0] = 3; d.next(); QTimer.singleShot(2500, drive); return        # aplica y abre el recorrido
        if n[0] == 3:
            t = getattr(d, "_tour", None)
            log.append(("tour", t is not None and not t.done, d.isVisible()))
            if t is not None:
                t.stop()
            n[0] = 4; QTimer.singleShot(600, drive); return
        if n[0] == 4:
            log.append(("final", d.index, d.isVisible()))
            d.next()
    QTimer.singleShot(300, drive)
    res = B.run_wizard(g)
    check("asistente completo: recorrido en el medio y luego pantalla final", log[:2] == [("tour", True, False), ("final", 3, True)], str(log))
    check("asistente completo: termina «hecho» y guarda lo elegido", res.finished_how == "hecho" and
          g.STORE.data["onboarding"]["hecho"] and g.STORE.data["show_icons"] is True and not g.WIZARD_ACTIVE)
    for k, v in B.FACTORY.items():
        g.STORE.data[k] = v
    yield 500

    # --- CA-A7: ninguna cadena nueva sin traducir -------------------------------------------------------------------------------------
    import traducciones as T
    from textos_en import EN
    falta = list(T.missing(os.path.join(HERE, "..", "bienvenida.py")))
    falta += [t for k, t, o in B.SETTINGS if t not in EN] + [x for k, t, o in B.SETTINGS for v, x in o if x not in EN]
    falta += [t for p, t, d, o in B.PROFILES if t not in EN or d not in EN] + [t for s, t in B.ESSENTIAL if t not in EN]
    falta += [t for s, t, _s in B.LESSONS if t not in EN]
    check("el asistente no tiene textos sin traducir (es/en)", not falta, str(falta))
    falta2 = [t for t in T.missing(os.path.join(HERE, "..", "firuplayer.py"))]
    check("firuplayer.py no tiene textos sin traducir", not falta2, str(falta2[:10]))

    # --- aviso para quien ya usaba el programa ----------------------------------------------------------------------------------------
    g.STORE.data.pop("onboarding", None)
    wa = g.new_window(); yield 300
    check("quien ya usaba el programa ve el aviso en la pantalla de inicio", wa.welcome.notice.isVisible() or
          not wa.welcome.notice.isHidden())
    wb = g.new_window(); yield 300
    check("el aviso aparece una sola vez", wb.welcome.notice.isHidden())
    check("y no cambia preferencias (sólo anota que se mostró)", g.STORE.data["onboarding"] == {"hecho": False, "aviso": True})
    check("la pantalla de inicio tiene el botón Tutorial", wa.welcome.tut_btn.text() == "Tutorial")
    names = [a.text() for a in wa.tutorial_menu.actions()]
    check("Ayuda → Tutorial y configuración inicial tiene el asistente y las lecciones", len(names) >= 9, str(names))
    for x in list(g.WINDOWS):
        x.doc.modified = False; x.doc.drawings_dirty = False
    app.exit(0)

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
print(f"BIENVENIDA {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
