"""Pruebas de lo nuevo en Firu Player 1.1 beta.

Correr desde pruebas/videos:  xvfb-run -a python3 ../prueba_beta11.py
Termina con "BETA11 OK n/n" o con la lista de lo que falló.
"""
import json, os, shutil, sys, locale, tempfile
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
# preferencias viejas de GabyPlayer 1.0 para probar que se traen solas
old_dir = os.path.join(cfg, "GabyPlayer")
os.makedirs(old_dir)
json.dump({"loop": {"/x/plano.mov": True}, "recent": ["/x/plano.mov"], "whatsapp_open": "auto",
           "hover_audio": True}, open(os.path.join(old_dir, "estado.json"), "w"))

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import firuplayer as g
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, Qt, QPoint, QEvent
from PySide6.QtGui import QKeyEvent, QKeySequence
from PySide6.QtTest import QTest
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
QMessageBox.information = staticmethod(lambda *a, **k: print("INFO:", a[2] if len(a) > 2 else a))
QMessageBox.warning = staticmethod(lambda *a, **k: print("WARN:", a[2] if len(a) > 2 else a))
app = QApplication(sys.argv)
app.setApplicationName(g.APP_ID)
app.setStyle(g.AppStyle("Fusion"))
locale.setlocale(locale.LC_NUMERIC, "C")

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

# --- timecode corto y número de cuadro (sin ventana) ---
check("tc clip de segundos 4:05", g.fmt_frames(101, 24, 200) == "4:05", g.fmt_frames(101, 24, 200))
check("tc con minutos 1:04:05", g.fmt_frames(24 * 64 + 5, 24, 24 * 100) == "1:04:05", g.fmt_frames(24 * 64 + 5, 24, 2400))
check("tc con minutos, al principio 0:00:03", g.fmt_frames(3, 24, 24 * 100) == "0:00:03")
check("tc con horas 2:01:04:05", g.fmt_frames(24 * (7264) + 5, 24, 24 * 8000) == "2:01:04:05",
      g.fmt_frames(24 * 7264 + 5, 24, 24 * 8000))
check("número de cuadro desde 1", g.fmt_time(104, 24, 200, "cuadros") == "105")

# --- preferencias: migración y valores de fábrica ---
g.STORE = g.Store()
check("trae las preferencias de GabyPlayer", g.STORE.migrated_from is not None and
      g.STORE.data["recent"] == ["/x/plano.mov"])
check("al traerlas aplica lo nuevo: WhatsApp no abre nada y sin audio al pasar el mouse",
      g.pref("whatsapp_open") == "no" and g.pref("hover_audio") is False)
shutil.rmtree(os.path.join(cfg, g.APP_ID))
shutil.rmtree(old_dir)
g.STORE = g.Store()
check("de fábrica: WhatsApp no abre nada", g.pref("whatsapp_open") == "no")
check("de fábrica: sin audio al pasar el mouse", g.pref("hover_audio") is False)
check("de fábrica: 3 cuadros de audio", g.pref("scrub_chunk") == 3.0 and g.pref("scrub_chunk_unit") == "cuadros")
check("de fábrica: flechas sin audio", g.pref("arrow_audio") is False)
g.apply_theme()

w = g.new_window()
w.show()
T = [0]
def at(f, dt=500): T[0] += dt; QTimer.singleShot(T[0], f)

def key(k, mods=Qt.NoModifier, release_only=False):
    w.activateWindow(); w.raise_()
    QTest.qWaitForWindowActive(w, 1000)
    tgt = QApplication.focusWidget() or w
    QTest.keyClick(tgt, k, mods)

def alt_alone():
    w.activateWindow(); QTest.qWaitForWindowActive(w, 1000)
    tgt = QApplication.focusWidget() or w
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyPress, Qt.Key_Alt, Qt.AltModifier))
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier))

def alt_combo(k):
    w.activateWindow(); QTest.qWaitForWindowActive(w, 1000)
    tgt = QApplication.focusWidget() or w
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyPress, Qt.Key_Alt, Qt.AltModifier))
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyPress, k, Qt.AltModifier))
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyRelease, k, Qt.AltModifier))
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier))

at(lambda: check("ventana sin marco de Windows", bool(w.windowFlags() & Qt.FramelessWindowHint)), 800)
at(lambda: w.load_path("work.mov"), 200)
def loaded():
    w.player.pause = True
    w.go_to_frame(10)
at(loaded, 1500)
def floating():
    check("barras flotando: el video ocupa toda la ventana", w.video.geometry() == w.stage.rect(),
          f"{w.video.geometry()} {w.stage.rect()}")
    check("barra de abajo en un solo renglón", w.bar.height() < 48, f"alto {w.bar.height()}")
    check("sin reloj de duración", not hasattr(w, "lbl_dur"))
    check("íconos de arriba escondidos de fábrica", not w.toolbar.isVisible())
at(floating, 600)
def t_alt():
    before = w._pinned
    alt_alone()
    check("Alt sola fija las barras", w._pinned != before)
    check("con las barras fijas el video queda entre las barras",
          w.video.geometry().top() >= w.top.height() - 1 and w.video.geometry().bottom() < w.bar.geometry().top())
    alt_alone()
    check("Alt otra vez las suelta", w._pinned == before)
    alt_combo(Qt.Key_X)
    check("Alt+X no toca las barras", w._pinned == before)
    alt_combo(Qt.Key_Tab)
    check("Alt+Tab no toca las barras", w._pinned == before)
    # Alt + letra que es un atajo (menú Sonido): pasa por el sistema de atajos, no llega el KeyPress
    tgt = QApplication.focusWidget() or w
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyPress, Qt.Key_Alt, Qt.AltModifier))
    QTest.keyClick(tgt, Qt.Key_S, Qt.AltModifier)
    QApplication.sendEvent(tgt, QKeyEvent(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier))
    popup = QApplication.activePopupWidget()
    if popup: popup.close()
    check("Alt+S (menú) no toca las barras", w._pinned == before)
    alt_alone(); alt_alone()
    from PySide6.QtWidgets import QMenuBar
    check("Alt sola no deja el foco en el menú", not isinstance(QApplication.focusWidget(), QMenuBar),
          type(QApplication.focusWidget()).__name__)
at(t_alt, 500)
def t_icons():
    key(Qt.Key_A)
    check("A muestra los íconos", w.toolbar.isVisible())
    key(Qt.Key_A)
    check("A los vuelve a esconder", not w.toolbar.isVisible())
    key(Qt.Key_T, Qt.ControlModifier)          # sin tramo marcado: avisa, no recorta
at(t_icons, 500)
def t_time():
    w.go_to_frame(20)
at(t_time, 300)
def t_time2():
    w._refresh_ui()
    check("reloj corto 0:20 en el cuadro 20 (clip de 1 segundo)", w.b_time.text() == "0:20", w.b_time.text())
    QTest.mouseClick(w.b_time, Qt.LeftButton)
    w._refresh_ui()
    check("clic en el reloj: número de cuadro 21", w.b_time.text() == "21", w.b_time.text())
    QTest.mouseClick(w.b_time, Qt.LeftButton)
at(t_time2, 700)
# soltar un video: después del cuadro actual
def t_insert():
    w.go_to_frame(10)
at(t_insert, 300)
def t_insert2():
    n0 = w.doc.total_frames()
    w.insert_paths(["plano2.mp4"])
    segs = [(os.path.basename(s.path), s.first_frame(), s.first_frame() + s.frame_count()) for s in w.doc.segments]
    check("soltar: entra después del cuadro 10 (quedan 11 cuadros antes)",
          segs[0] == ("work.mov", 0, 11) and segs[1][0] == "plano2.mp4", str(segs))
    check("soltar: suma los cuadros", w.doc.total_frames() == n0 + 72, f"{n0} → {w.doc.total_frames()}")
    w.undo()
at(t_insert2, 700)
def t_insert0():
    w.go_to_frame(0)
at(t_insert0, 900)
def t_insert02():
    w.insert_paths(["plano2.mp4"])
    check("soltar parado en el primer cuadro: va al principio",
          os.path.basename(w.doc.segments[0].path) == "plano2.mp4")
    w.undo()
at(t_insert02, 700)
# miniatura: se esconde al hacer clic y arrastrar
def t_thumb():
    w._show_overlay()
    tl = w.timeline
    QTest.mouseMove(tl, QPoint(tl.width() // 2, tl.height() // 2))
at(t_thumb, 900)
def t_thumb2():
    tl = w.timeline
    QTest.mousePress(tl, Qt.LeftButton, Qt.NoModifier, QPoint(tl.width() // 2, tl.height() // 2))
    QTest.mouseMove(tl, QPoint(tl.width() // 2 + 20, tl.height() // 2))
    check("miniatura escondida mientras se arrastra", not w.thumb.isVisible())
    QTest.mouseRelease(tl, Qt.LeftButton, Qt.NoModifier, QPoint(tl.width() // 2 + 20, tl.height() // 2))
at(t_thumb2, 1500)
# audio por cuadro: pedacito de 3 cuadros
def t_chunk0():
    w.load_path("largo.mp4")          # work.mov no tiene sonido
at(t_chunk0, 600)
def t_chunk():
    w.player.pause = True
    check("pedacito de audio = 3 cuadros (0,125 s a 24 cps)", abs(w._chunk_len() - 3 / 24) < 1e-6)
    w._audio_stop()
    w._audio_preview(0.5)
at(t_chunk, 1800)
def t_chunk1():
    L = 3 / 24
    st = 0.5 + 0.5 / 24 - L / 2
    check("el pedacito está centrado en el cuadro (del cuadro anterior al siguiente)",
          abs(w.audio_end - (st + L)) < 1e-6, f"fin {w.audio_end:.4f}")
at(t_chunk1, 80)
def t_chunk2():
    check("después del pedacito, el audio se calla", w.scrub_player.pause)
at(t_chunk2, 900)
# volumen
def t_vol():
    w.vol.setValue(40)
    check("volumen", abs(w.player.volume - 40) < 0.5 and g.pref("volume") == 40)
    key(Qt.Key_M)
    check("M silencia", w.player.mute and g.pref("mute") is True)
    key(Qt.Key_M)
at(t_vol, 300)
# atajos editables: Rehacer pasa a Ctrl+Alt+R
def t_keys():
    page = g.ShortcutsPage()
    page.work["rehacer"] = ["Ctrl+Alt+R"]
    g.STORE.data["shortcuts"] = page.result()
    w.apply_shortcuts()
    check("atajo cambiado se aplica", w.a_redo.shortcut() == QKeySequence("Ctrl+Alt+R"))
    check("sólo se guarda lo que cambió", g.STORE.data["shortcuts"] == {"rehacer": ["Ctrl+Alt+R"]})
    w.go_to_frame(5)
at(t_keys, 400)
def t_keys2():
    w.clear_selection(); w.delete()
    n = w.doc.total_frames()
    key(Qt.Key_Z, Qt.ControlModifier)
    deshecho = w.doc.total_frames()
    key(Qt.Key_R, Qt.ControlModifier | Qt.AltModifier)
    check("Ctrl+Z deshace y el atajo nuevo (Ctrl+Alt+R) rehace", deshecho == n + 1 and w.doc.total_frames() == n,
          f"{n} → {deshecho} → {w.doc.total_frames()}")
    page = g.ShortcutsPage(); page.reset_all()
    g.STORE.data["shortcuts"] = page.result(); w.apply_shortcuts()
    check("todos de fábrica", g.STORE.data["shortcuts"] == {} and
          QKeySequence("Ctrl+Shift+Z") in w.a_redo.shortcuts())
at(t_keys2, 700)
# Alt+F4 cierra
def t_altf4():
    w2 = g.new_window(); w2.show()
    QTimer.singleShot(600, lambda: (w2.activateWindow(), QTest.qWaitForWindowActive(w2, 1000),
                                    QTest.keyClick(QApplication.focusWidget() or w2, Qt.Key_F4, Qt.AltModifier),
                                    check("Alt+F4 cierra la ventana", not w2.isVisible())))
at(t_altf4, 400)
def fin():
    w.grab().save("beta11.png")
    bad = [n for n, ok in checks if not ok]
    print(f"BETA11 {'OK' if not bad else 'FALLA'} {len(checks) - len(bad)}/{len(checks)}", bad or "")
    app.exit(1 if bad else 0)
at(fin, 1600)
app.exec()
