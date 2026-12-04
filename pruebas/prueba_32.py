"""3.2 beta: guardar con dibujos (.firuedit / .mkv), notas en .txt / .srt, subtítulos en su cuadro y dibujados por Firu,
clic que activa (WM_MOUSEACTIVATE). Criterios: docs/specs/2026-11-guardar-y-notas/SPEC.md (CA-1..CA-10).
Correr desde pruebas/videos (después de generar_videos.sh):
    xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_32.py      → "B32 OK n/n"
"""
import json, os, subprocess, sys, locale, tempfile, time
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
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PySide6.QtCore import QTimer, QPoint, Qt
from PySide6.QtGui import QKeySequence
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

# respuestas a las preguntas: por texto (lo que no está, la primera opción)
ANSWERS = {}
ASKED = []
def ask_hook(text, options):
    ASKED.append(text)
    for key, ans in ANSWERS.items():
        if key in text:
            return None if ans is None else (ans, [], False, False)
    return (options[0][0], [], False, False)
g.ASK_HOOK = ask_hook

# ventana del nombre: se anota lo propuesto y se devuelve lo que diga SAVE_TO
SAVE_TO = []
PROPOSED = []
def fake_save(parent, title, default, filt="", **_k):
    PROPOSED.append(default)
    return (SAVE_TO.pop(0) if SAVE_TO else "", "")
QFileDialog.getSaveFileName = staticmethod(fake_save)

TMP = tempfile.mkdtemp(prefix="firu32_")
if not os.path.exists("v32.mp4"):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30000/1001",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000", "-frames:v", "160", "-shortest", "-c:v", "libx264",
                    "-bf", "2", "-pix_fmt", "yuv420p", "-c:a", "aac", "v32.mp4"], check=True)

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def probe_json(path, *args):
    r = subprocess.run(["ffprobe", "-v", "error", *args, "-of", "json", path], capture_output=True, text=True)
    return json.loads(r.stdout or "{}")

def frame_times(path):
    j = probe_json(path, "-select_streams", "v:0", "-show_entries", "packet=pts_time")
    return sorted(float(p["pts_time"]) for p in j.get("packets", []))

def sub_events(path):
    """[(inicio, duración, texto)] de la pista de subtítulos (sin los paquetes vacíos de relleno)."""
    j = probe_json(path, "-select_streams", "s:0", "-show_entries", "packet=pts_time,duration_time,size")
    out = []
    for p in j.get("packets", []):
        if int(p.get("size", 0)) > 2:
            out.append((float(p["pts_time"]), float(p.get("duration_time", 0))))
    return out

def streams(path):
    return probe_json(path, "-show_entries", "stream=codec_type,codec_name:stream_tags=filename").get("streams", [])

def drawing(note, x=0.3):
    return D.Dibujo((("lapiz", "#ff0000", 0.01, ((x, 0.2), (0.8, 0.6))),), note, 1.0)

def frames_of(w):
    return {k: d.nota for k, _key, d in w.doc.visible_drawings()}

def wait(cond, ms=30000):
    t0 = time.monotonic()
    while not cond() and time.monotonic() - t0 < ms / 1000:
        yield 200

def seek_frame(w, k):
    w.player.pause = True
    w.player.seek(w.doc.time_of_global_frame(k), "absolute+exact")

def script():
    NOTES = {9: "nota10", 29: "nota30 — ñandú", 99: "nota100"}
    w = g.new_window(); w.show(); w.resize(960, 600)
    w.load_path("v32.mp4")
    yield 1200
    for k, t in NOTES.items():
        w._set_drawing(w.doc.key_at_frame(k), drawing(t))
    yield 200

    # --- CA-9: sin «sobrescribir», Ctrl+Shift+S = Guardar como…, Preferencias con el formato -----------------------
    texts = [a.text() for m in w.mbar.actions() if m.menu() for a in m.menu().actions()]
    ga = w.shortcut_actions.get("guardar_como")
    p = g.PrefsDialog(w)
    check("CA-9 sin «sobrescribir» en el menú; Ctrl+Shift+S es «Guardar como…»; Preferencias tiene el formato",
          not any("obrescrib" in t for t in texts) and ga is not None
          and ga.shortcut().toString() == "Ctrl+Shift+S" and p.c_savekind.count() == 3,
          str([t for t in texts if "uardar" in t]))
    p.reject()

    # --- CA-2 (mp4) y CA-3: exportar con notas como subtítulo y en .txt / .srt ---------------------------------------
    fr = [f for f in frame_times("v32.mp4")]
    done = []
    mp4 = os.path.join(TMP, "sub.mp4")
    w._run_export("h264", mp4, on_success=lambda: done.append(1), success_message=False,
                  overlay_choice=(True, "subtitulos"))
    yield from wait(lambda: done)
    ft, ev = frame_times(mp4), sub_events(mp4)
    ok = len(ev) == 3 and all(abs(ev[i][0] - ft[k]) < 1e-6 and abs(ev[i][0] + ev[i][1] - ft[k + 1]) < 1e-6
                              for i, k in enumerate(sorted(NOTES)))
    check("CA-2 mp4: cada subtítulo empieza justo en el tiempo de su cuadro y dura un cuadro", ok,
          f"subs={ev} cuadros={[ft[k] for k in sorted(NOTES)]}")

    done.clear()
    mp4b = os.path.join(TMP, "notas.mp4")
    w._run_export("h264", mp4b, on_success=lambda: done.append(1), success_message=False,
                  overlay_choice=(True, "txt_srt"))
    yield from wait(lambda: done)
    txt = os.path.join(TMP, "notas_notas.txt")
    srt = os.path.join(TMP, "notas.srt")
    raw = open(txt, "rb").read() if os.path.exists(txt) else b""
    body = raw.decode("utf-8-sig")
    lines = body.splitlines()
    check("CA-3 .txt con BOM, una línea por nota, «Cuadro N — tiempo — nota», sin el número repetido",
          raw.startswith(b"\xef\xbb\xbf") and len(lines) == 3 and lines[0].startswith("Cuadro 10  —  ")
          and lines[0].endswith("—  nota10") and "(10)" not in body and "ñandú" in body, repr(lines))
    ft2 = frame_times(mp4b)
    srt_txt = open(srt, encoding="utf-8-sig").read() if os.path.exists(srt) else ""
    def srt_starts(t):
        out = []
        for line in t.splitlines():
            if "-->" in line:
                a = line.split("-->")[0].strip().replace(",", ":").split(":")
                out.append(int(a[0]) * 3600 + int(a[1]) * 60 + int(a[2]) + int(a[3]) / 1000)
        return out
    st = srt_starts(srt_txt)
    check("CA-3 .srt al lado, con los tiempos exactos de los cuadros del video exportado",
          len(st) == 3 and all(abs(st[i] - ft2[k]) < 1e-6 for i, k in enumerate(sorted(NOTES))), f"{st}")
    ov = w._build_overlay("txt", "mp4")
    o1 = os.path.join(TMP, "solo1.mp4"); w._write_notes_file(o1, ov)
    ov = w._build_overlay("srt", "mp4")
    o2 = os.path.join(TMP, "solo2.mp4"); w._write_notes_file(o2, ov)
    g.STORE.data["export_notes"] = "archivo"
    check("CA-3 «sólo .txt» y «sólo .srt» escriben sólo ese; «archivo» (de antes) es «.txt y .srt»",
          os.path.exists(os.path.join(TMP, "solo1_notas.txt")) and not os.path.exists(os.path.join(TMP, "solo1.srt"))
          and os.path.exists(os.path.join(TMP, "solo2.srt")) and not os.path.exists(os.path.join(TMP, "solo2_notas.txt"))
          and g.notes_pref() == "txt_srt")
    g.STORE.data["export_notes"] = "preguntar"

    # --- CA-1: el subtítulo lo dibuja Firu (mpv no) ------------------------------------------------------------------
    w2 = g.new_window(); w2.show(); w2.resize(800, 500)
    w2.load_path(mp4)
    yield 1200
    seek_frame(w2, 29)
    yield 900
    on = w2.sub_lbl.isVisible() and w2.sub_lbl.text() == NOTES[29]
    seek_frame(w2, 60)
    yield 900
    off = not w2.sub_lbl.isVisible()
    check("CA-1 mpv no dibuja subtítulos y el rótulo de Firu muestra la nota sólo en su cuadro",
          w2.player.sub_visibility is False and on and off, f"texto={w2.sub_lbl.text()!r}")

    # --- CA-4: el clic que activa la ventana no reproduce ------------------------------------------------------------
    w2.activateWindow(); w2.raise_()
    yield 500
    w.player.pause = True
    w._mouse_activate()                         # lo que hace nativeEvent con WM_MOUSEACTIVATE en Windows
    c = w.video.rect().center()
    QTest.mouseClick(w.video, Qt.LeftButton, Qt.NoModifier, c)
    yield 700
    first_paused = bool(w.player.pause)
    QTest.mouseClick(w.video, Qt.LeftButton, Qt.NoModifier, c)
    yield 700
    second_plays = not w.player.pause
    w.player.pause = True
    check("CA-4 el clic que activa la ventana (WM_MOUSEACTIVATE) no reproduce; el siguiente sí",
          first_paused and second_plays, f"{first_paused} {second_plays}")
    yield 300

    # --- CA-5 / CA-7: guardar un video entero con dibujos → .mkv copiado, sin preguntar formato ----------------------
    mkv = os.path.join(TMP, "v32 (dibujos).mkv")
    SAVE_TO.append(mkv); PROPOSED.clear(); ASKED.clear()
    seek_frame(w, 50); yield 500
    r = w.save_default()
    yield from wait(lambda: w.doc.firu_mkv and w.doc.file and os.path.samefile(w.doc.file, mkv) if os.path.exists(mkv) else False)
    yield 800
    check("CA-7 la primera vez abre la ventana del nombre con otro nombre que el original («(dibujos)»)",
          len(PROPOSED) == 1 and PROPOSED[0].endswith("v32 (dibujos).mkv"), str(PROPOSED))
    check("CA-5 sin cortes no pregunta el formato y el guardado corre en segundo plano",
          r == "async" and not any("¿Cómo lo guardo?" in a for a in ASKED), f"{r} {ASKED}")
    st = streams(mkv)
    kinds = [s["codec_type"] for s in st]
    ft = frame_times(mkv)
    ev = sub_events(mkv)
    check("CA-5 el .mkv tiene el video copiado (h264, 160 cuadros, cuadro 0 en 0), audio, subtítulos y el adjunto",
          kinds.count("video") == 1 and "audio" in kinds and "subtitle" in kinds and len(ft) == 160 and ft[0] == 0.0
          and any((s.get("tags") or {}).get("filename") == "firuplayer.firudibujos" for s in st), f"{kinds} {len(ft)}")
    check("CA-2 mkv: los subtítulos empiezan en el tiempo de su cuadro",
          len(ev) == 3 and all(abs(ev[i][0] - ft[k]) < 1e-6 for i, k in enumerate(sorted(NOTES))), f"{ev}")
    check("CA-5 después de guardar, la ventana trabaja sobre el .mkv con los mismos dibujos y sin cambios pendientes",
          frames_of(w) == NOTES and not w._unsaved(), str(frames_of(w)))
    w3 = g.new_window(); w3.show()
    w3.load_path(mkv)
    yield 1200
    seek_frame(w3, 9); yield 800
    check("CA-5 al abrir el .mkv aparecen dibujos y notas en sus cuadros, editables, y sin rótulo duplicado",
          frames_of(w3) == NOTES and w3.doc.firu_mkv and not w3._unsaved() and not w3.sub_lbl.isVisible(),
          str(frames_of(w3)))
    # Ctrl+S otra vez: mismo archivo, sin preguntar
    PROPOSED.clear()
    w._set_drawing(w.doc.key_at_frame(29), drawing("cambiada"))
    r = w.save_default()
    yield from wait(lambda: not w._unsaved() and w.doc.firu_mkv and os.path.exists(mkv) and not w.doc.drawings_dirty
                    and frames_of(w).get(29) == "cambiada")
    yield 1500
    w4 = g.new_window(); w4.show(); w4.load_path(mkv)
    yield 1000
    check("CA-7 Ctrl+S después guarda en el mismo .mkv sin abrir la ventana del nombre",
          r == "async" and not PROPOSED and frames_of(w4).get(29) == "cambiada", f"{PROPOSED} {frames_of(w4)}")
    w4.close(); w3.close()
    yield 300

    # --- revisión: en el .mkv (cuadros en ms) el número de cuadro visible es el correcto ------------------------------
    bad = []
    for k in list(range(0, 14)) + [29, 99, 130]:
        seek_frame(w, k)
        yield 350
        if w.doc.global_frame(w.player.time_pos or 0.0) != k:
            bad.append((k, w.player.time_pos))
    check("revisión: en el .mkv a 29,97 cada cuadro se reconoce con su número (tiempos en milisegundos)", not bad, str(bad))
    seek_frame(w, 9); yield 400
    check("revisión: parado en el cuadro 10 del .mkv se ve su dibujo", w._draw_key() in w.doc.drawings
          and w.doc.drawings[w._draw_key()].nota == "nota10")

    # --- revisión: «Exportar sólo los dibujos» no cuenta como guardar; borrar todos sí es un cambio -------------------
    w._set_drawing(w.doc.key_at_frame(99), drawing("otra"))
    SAVE_TO.append(os.path.join(TMP, "solo.firudibujos"))
    w.export_drawings_file()
    still_unsaved = w._unsaved()
    for k in list(frames_of(w)):
        w._set_drawing(w.doc.key_at_frame(k), None)
    check("revisión: exportar sólo los dibujos no marca guardado; borrar todos en un .mkv guardado es un cambio",
          still_unsaved and not w.doc.drawings and w._unsaved())

    # --- revisión: «Cerrar video» → Guardar (.mkv en segundo plano) cierra el video, no la ventana --------------------
    w._set_drawing(w.doc.key_at_frame(9), drawing("de nuevo"))
    ANSWERS["Hiciste cambios"] = "guardar"
    w.close_video()
    yield from wait(lambda: w.doc.empty)
    yield 500
    check("revisión: «Cerrar video» con Guardar .mkv: al terminar cierra el video y la ventana sigue abierta",
          w.doc.empty and w in g.WINDOWS)
    del ANSWERS["Hiciste cambios"]
    w.load_path(mkv); yield 1000
    check("revisión: y lo guardado quedó en el .mkv (siguió siendo de Firu)", w.doc.firu_mkv and frames_of(w) == {9: "de nuevo"},
          str(frames_of(w)))

    # --- revisión: nativeEvent lee el aviso de Windows (simulado) ----------------------------------------------------
    import ctypes, ctypes.wintypes
    from PySide6.QtCore import QByteArray
    msg = ctypes.wintypes.MSG()
    msg.message = 0x0021
    msg.lParam = 0x0201 << 16
    w2.activateWindow(); yield 400
    w._act_click_at = 0.0
    real = g.sys.platform
    g.sys.platform = "win32"
    try:
        from shiboken6 import VoidPtr          # así lo pasa Qt en Windows
        w.nativeEvent(QByteArray(b"windows_generic_MSG"), VoidPtr(ctypes.addressof(msg)))
    finally:
        g.sys.platform = real
    check("revisión: nativeEvent reconoce WM_MOUSEACTIVATE con botón izquierdo en una ventana inactiva",
          w._act_click_at > 0)

    # --- CA-7: no deja guardar el .mkv encima del video original ------------------------------------------------------
    orig = os.path.join(TMP, "orig.mkv")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "v32.mp4", "-c", "copy", orig], check=True)
    w5 = g.new_window(); w5.show(); w5.load_path(orig)
    yield 1000
    w5._set_drawing(w5.doc.key_at_frame(5), drawing("x"))
    msgs.clear(); SAVE_TO.append(orig)
    r = w5.save_as()
    check("CA-7 elegir el original como destino del .mkv se rechaza", r is False and any("original" in m for m in msgs),
          str(msgs))

    # --- CA-8: al cerrar con cambios pregunta; «No guardar» cierra; «Cancelar» no -----------------------------------
    ASKED.clear(); ANSWERS["Hiciste cambios"] = None
    w5.close(); yield 300
    still = w5 in g.WINDOWS
    ANSWERS["Hiciste cambios"] = "descartar"
    w5.close(); yield 300
    check("CA-8 con dibujos sin guardar pregunta al cerrar; Cancelar deja la ventana, «No guardar» la cierra",
          still and w5 not in g.WINDOWS and sum("Hiciste cambios" in a for a in ASKED) == 2, str(ASKED))
    del ANSWERS["Hiciste cambios"]

    # --- CA-6: con un corte → .firuedit con dibujos, y .mkv con edición ---------------------------------------------
    w6 = g.new_window(); w6.show(); w6.load_path("v32.mp4")
    yield 1000
    fps = w6._fps()
    a, b = w6.doc.cut_before(20 / fps + 1e-4), w6.doc.cut_before(40 / fps + 1e-4)
    w6.doc.change(w6.doc.without(a, b)); w6.reload(0.0, play=False)
    yield 600
    total = w6.doc.total_frames()
    w6._set_drawing(w6.doc.key_at_frame(9), drawing("antes"))
    w6._set_drawing(w6.doc.key_at_frame(100), drawing("después"))
    want = {9: "antes", 100: "después"}
    fe = os.path.join(TMP, "corte.firuedit")
    ANSWERS["¿Cómo lo guardo?"] = "edicion"; ASKED.clear(); PROPOSED.clear(); SAVE_TO.append(fe)
    r = w6.save_default()
    data = json.load(open(fe, encoding="utf-8")) if os.path.exists(fe) else {}
    check("CA-6 con cortes pregunta el formato; «Edición» guarda el .firuedit con los dibujos (versión 4)",
          r is True and any("¿Cómo lo guardo?" in x for x in ASKED) and data.get("version") == 4
          and len(data.get("dibujos", [])) == 2 and not w6._unsaved() and PROPOSED[0].endswith("v32.firuedit"),
          f"{r} {ASKED} {PROPOSED}")
    w7 = g.new_window(); w7.show(); w7.load_path(fe)
    yield 1000
    check("CA-6 al abrir el .firuedit vuelven el corte y los dibujos en sus cuadros",
          w7.doc.total_frames() == total == 140 and frames_of(w7) == want and not w7._unsaved(), str(frames_of(w7)))
    w7.close()
    PROPOSED.clear(); SAVE_TO.append("")
    w6.save_default()
    check("CA-7 un .firuedit ya guardado: Ctrl+S guarda ahí sin preguntar", not PROPOSED, str(PROPOSED))
    mk2 = os.path.join(TMP, "corte.mkv")
    ANSWERS["¿Cómo lo guardo?"] = "mkv"; SAVE_TO.clear(); SAVE_TO.append(mk2)
    w6._set_drawing(w6.doc.key_at_frame(50), drawing("medio"))
    want[50] = "medio"
    r = w6.save_as()
    yield from wait(lambda: w6.doc.firu_mkv)
    yield 1000
    ft = frame_times(mk2)
    ev = sub_events(mk2)
    check("CA-6 «Video con dibujos» con edición: .mkv con los cuadros de la película y los dibujos en sus cuadros",
          r == "async" and len(ft) == 140 and frames_of(w6) == want
          and len(ev) == 3 and all(abs(ev[i][0] - ft[k]) < 1e-6 for i, k in enumerate(sorted(want))),
          f"{len(ft)} {frames_of(w6)} {ev}")
    del ANSWERS["¿Cómo lo guardo?"]

    # --- CA-10: «Descartarlos» guarda la recuperación en «descartados» ----------------------------------------------
    rec = g.STORE.path.parent / "recuperar"
    rec.mkdir(parents=True, exist_ok=True)
    f = rec / "999-1.json"
    f.write_text("{}", "utf-8")
    ANSWERS["se cerró sin que guardaras"] = "descartar"
    g.check_recovery()
    check("CA-10 «Descartarlos» no borra: lo deja en recuperar/descartados",
          not f.exists() and (rec / "descartados" / "999-1.json").exists())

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
print(f"B32 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
