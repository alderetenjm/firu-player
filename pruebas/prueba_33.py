"""3.3 beta: ventana de archivos propia, cps y cuadros de los videos exportados, ventana quieta al guardar, mpv sin
scripts Lua, duración de la nota. Criterios: docs/specs/2026-12-archivos-y-cps/SPEC.md (CA-1..CA-7).
Correr desde pruebas/videos:  xvfb-run -a -s "-screen 0 1600x1000x24" python3 ../prueba_33.py   → "B33 OK n/n"
"""
import json, os, subprocess, sys, locale, tempfile, time
from fractions import Fraction
cfg = tempfile.mkdtemp(prefix="firucfg_")
os.environ["XDG_CONFIG_HOME"] = cfg
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import firuplayer as g
import edicion as E
import formatos as F
import dibujos as D
_o = g.mpv.MPV.__init__
def _i(self, *a, **k):
    k["ao"] = "null"; _o(self, *a, **k)
g.mpv.MPV.__init__ = _i
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog, QLabel
from PySide6.QtCore import QTimer, Qt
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

TMP = tempfile.mkdtemp(prefix="firu33_")
SRC = "v33.mp4"
if not os.path.exists(SRC):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30000/1001",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000", "-frames:v", "160", "-shortest", "-c:v", "libx264",
                    "-bf", "2", "-pix_fmt", "yuv420p", "-c:a", "aac", SRC], check=True)

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

def sub_events(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "s:0", "-show_entries",
                        "packet=pts_time,duration_time,size", "-of", "json", path], capture_output=True, text=True)
    return [(float(p["pts_time"]), float(p.get("duration_time", 0)))
            for p in json.loads(r.stdout or "{}").get("packets", []) if int(p.get("size", 0)) > 2]

def frame_times(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                        "-of", "json", path], capture_output=True, text=True)
    return sorted(float(p["pts_time"]) for p in json.loads(r.stdout).get("packets", []))

def read(path):
    E._probe_cache.clear() if hasattr(E, "_probe_cache") else None
    info = E.probe(path)
    seg = E.segment_for_file(path)
    return info.fps_str, seg.frame_count()

def export(doc, out, mode, notes):
    ov = {"pngs": {k: None for k in notes}, "burn": False, "notes": notes, "notes_mode": mode}
    a = ["ffmpeg", "-nostdin"] + E.export_args_opts(doc, dict(F.PRESET_OPTS["h264"]), out, "fit", ov)
    r = subprocess.run(a, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]

def wait(cond, ms=30000):
    t0 = time.monotonic()
    while not cond() and time.monotonic() - t0 < ms / 1000:
        yield 200

def script():
    # --- CA-3 / CA-4: cps y cuadros de lo exportado ----------------------------------------------------------------
    doc = E.Doc(); doc.segments = [E.segment_for_file(SRC)]; doc.file = SRC
    res = {}
    for mode in ("subtitulos", "txt_srt", "no"):
        out = os.path.join(TMP, f"exp_{mode}.mp4")
        export(doc, out, mode, {9: "a", 99: "b"})
        res[mode] = read(out)
    mk = os.path.join(TMP, "copia.mkv")
    subprocess.run(["ffmpeg", "-nostdin"] + E.mkv_copy_args(doc, mk, {9: "a"}, None), capture_output=True)
    res["mkv"] = read(mk)
    check("CA-3 exportados con notas (subtítulo, .srt), sin notas y .mkv guardado: 30000/1001 y 160 cuadros",
          all(v == ("30000/1001", 160) for v in res.values()), str(res))
    vfr = os.path.join(TMP, "vfr.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vf", "select='mod(n\\,4)'", "-fps_mode", "vfr",
                    "-an", "-c:v", "libx264", vfr], check=True)
    E._probe_cache.clear()
    info = E.probe(vfr)
    check("CA-4 un video de cps variable de verdad sigue usando el promedio", abs(info.fps - 22.5) < 0.6, info.fps_str)

    # --- revisión: audio más largo, otros cps, clips cortos --------------------------------------------------------
    long_a = os.path.join(TMP, "audio_largo.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-t", "3", "-i", "testsrc2=size=320x180:rate=30000/1001",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000:d=5", "-c:v", "libx264", "-c:a", "aac", long_a], check=True)
    E._probe_cache.clear()
    check("revisión: si el audio dura bastante más que la imagen, se respeta la duración del archivo (no se corta)",
          E.probe(long_a).duration > 4.9, str(E.probe(long_a).duration))
    bad = []
    for rate, n in (("24000/1001", 160), ("24", 299), ("60000/1001", 160), ("25", 137), ("30000/1001", 11)):
        base = os.path.join(TMP, f"r{rate.replace('/', '_')}_{n}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate={rate}",
                        "-f", "lavfi", "-i", "sine=f=440:r=48000", "-frames:v", str(n), "-shortest", "-c:v", "libx264",
                        "-c:a", "aac", base + ".mp4"], check=True)
        d1 = E.Doc(); d1.segments = [E.segment_for_file(base + ".mp4")]; d1.file = base + ".mp4"
        export(d1, base + "_exp.mp4", "subtitulos", {1: "a"})
        subprocess.run(["ffmpeg", "-nostdin"] + E.mkv_copy_args(d1, base + ".mkv", {1: "a"}, None), capture_output=True)
        for f in (base + "_exp.mp4", base + ".mkv"):
            fs, cnt = read(f)
            if cnt != n or (n > 20 and Fraction(fs) != Fraction(rate)):
                bad.append((os.path.basename(f), fs, cnt))
            if n <= 20 and abs(float(Fraction(fs)) - float(Fraction(rate))) > 0.2:
                bad.append(("corto", os.path.basename(f), fs))
    check("revisión: 23,976 / 24 / 59,94 / 25 cps y un clip de 11 cuadros: cps y cuadros exactos al reabrir", not bad, str(bad))

    # --- CA-7: duración de la nota ---------------------------------------------------------------------------------
    fps = Fraction(30000, 1001)
    g.STORE.data["note_frames"] = 5; g.apply_note_frames()
    t = E.srt_text({10: "a", 12: "b", 30: "c", 158: "d"}, fps, total=160)
    ends = [line.split("-->")[1].strip() for line in t.splitlines() if "-->" in line]
    want = [E.srt_ms(E.frame_ms(k, fps)) for k in (12, 17, 35, 160)]
    check("CA-7 con 5 cuadros: dura 5, se corta en la nota siguiente y en el final del video", ends == want,
          f"{ends} {want}")
    out5 = os.path.join(TMP, "n5.mp4")
    export(doc, out5, "subtitulos", {9: "a", 99: "b"})
    ft, ev = frame_times(out5), sub_events(out5)
    check("CA-7 el subtítulo exportado con 5 cuadros empieza en su cuadro y dura 5",
          len(ev) == 2 and all(abs(ev[i][0] - ft[k]) < 1e-6 and abs(ev[i][0] + ev[i][1] - ft[k + 5]) < 1e-6
                               for i, k in enumerate((9, 99))), str(ev))
    g.STORE.data["note_frames"] = 1; g.apply_note_frames()
    out1 = os.path.join(TMP, "n1.mp4")
    export(doc, out1, "subtitulos", {9: "a"})
    ft, ev = frame_times(out1), sub_events(out1)
    check("CA-7 de fábrica (1 cuadro) igual que la 3.2", len(ev) == 1 and abs(ev[0][1] - (ft[10] - ft[9])) < 1e-6, str(ev))
    p = g.PrefsDialog(None)
    hints = [l.text() for l in p.findChildren(QLabel)]
    check("CA-7 Preferencias → Edición tiene la duración (1 de fábrica) y la aclaración de VLC",
          p.c_notefr.value() == 1 and any("VLC" in h and "cuadro a cuadro" in h for h in hints))
    p.c_notefr.setValue(3); p._save(); p.reject()
    check("CA-7 al aceptar Preferencias queda guardada y aplicada", g.pref("note_frames") == 3 and E.NOTE_FRAMES[0] == 3)
    g.STORE.data["note_frames"] = 1; g.apply_note_frames()

    # --- CA-6: mpv sin scripts Lua incorporados, con plan B ------------------------------------------------------------
    w = g.new_window(); w.show(); w.resize(900, 560)
    yield 800
    known = []
    for name, _v in g.MPV_NO_LUA:
        try:
            known.append((name, w.player[name.replace("_", "-")]))
        except Exception:
            pass
    g.MPV_NO_LUA.insert(3, ("load_opcion_inventada", False))
    g._MPV_KNOWN.clear()
    try:
        m = g.new_mpv(vo="null", ao="null", idle="yes")
        ok_b = m is not None and "load_opcion_inventada" not in g._mpv_no_lua()
        m.terminate()
    except Exception as e:
        ok_b = False
    g.MPV_NO_LUA.pop(3)
    g._MPV_KNOWN.clear()
    check("CA-6 los scripts incorporados que esta libmpv conoce quedan apagados", known and all(v is False for _n, v in known),
          str(known))
    check("CA-6 con una opción que libmpv no conoce, igual arranca", ok_b)

    # --- CA-1 / CA-2: ventana de archivos propia ------------------------------------------------------------------
    w.load_path(SRC)
    yield 1200
    calls = []
    real = (QFileDialog.getSaveFileName, QFileDialog.getOpenFileName, QFileDialog.getOpenFileNames)
    def rec(kind):
        def f(*a, **k):
            calls.append((kind, k.get("options")))
            return ([], "") if kind == "abrir varios" else ("", "")
        return staticmethod(f)
    QFileDialog.getSaveFileName = rec("guardar")
    QFileDialog.getOpenFileName = rec("abrir")
    QFileDialog.getOpenFileNames = rec("abrir varios")
    w._set_drawing(w.doc.key_at_frame(9), D.Dibujo((("lapiz", "#ff0000", 0.01, ((0.2, 0.2), (0.8, 0.6))),), "n", 1.0))
    w.save_as(); w.export("h264"); w.export_drawings_file(); w.import_drawings_file(); w.open_dialog()
    own = QFileDialog.Option.DontUseNativeDialog
    check("CA-1 de fábrica guardar, exportar, exportar/importar dibujos y abrir usan la ventana propia",
          len(calls) == 5 and all(o is not None and (o & own) == own for _k, o in calls), str(calls))
    calls.clear()
    g.STORE.data["native_dialogs"] = True
    w.save_as()
    check("CA-1 con «ventana de Windows» tildada usa la nativa",
          len(calls) == 1 and not (calls[0][1] & own) == own, str(calls))
    g.STORE.data["native_dialogs"] = False
    QFileDialog.getSaveFileName, QFileDialog.getOpenFileName, QFileDialog.getOpenFileNames = real
    seen = {}
    def closer():
        dlg = app.activeModalWidget()
        if isinstance(dlg, QFileDialog):
            seen["own"] = dlg.testOption(QFileDialog.Option.DontUseNativeDialog)
            seen["files"] = dlg.selectedFiles()
            dlg.reject()
        else:
            seen["other"] = repr(dlg)
            if dlg:
                dlg.close()
    QTimer.singleShot(800, closer)
    r = g.ask_save_file(w, "Prueba", os.path.join(TMP, "propuesto (dibujos).mkv"), "Video (*.mkv)")
    check("CA-2 la ventana propia se abre con el nombre propuesto y se puede cancelar",
          r == "" and seen.get("own") and any(f.endswith("propuesto (dibujos).mkv") for f in seen.get("files", [])),
          str(seen))

    ex = os.path.join(TMP, "existe.mkv"); open(ex, "w").close()
    QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (os.path.join(TMP, "nuevo"), ""))
    r1 = g.ask_save_file(w, "x", "", "Video con dibujos (*.mkv)")
    QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (os.path.join(TMP, "existe"), ""))
    asked = []
    QMessageBox.question = staticmethod(lambda *a, **k: (asked.append(a[2]), QMessageBox.StandardButton.No)[1])
    r2 = g.ask_save_file(w, "x", "", "Video con dibujos (*.mkv)")
    QFileDialog.getSaveFileName = real[0]
    check("revisión: un nombre escrito sin extensión recibe la del filtro; si ya existe, pregunta antes de reemplazar",
          r1.endswith("nuevo.mkv") and r2 == "" and asked, f"{r1} {r2} {asked}")
    w.loop_on = True; w._apply_loop()
    yield 300
    check("revisión: el loop de un archivo suelto termina en el final del video (no del archivo)",
          abs(float(w.player["ab-loop-b"]) - (w.doc.duration - 1e-4)) < 1e-3, str(w.player["ab-loop-b"]))
    w.loop_on = False; w._apply_loop()

    # --- CA-5: Ctrl+S no mueve la ventana -----------------------------------------------------------------------------
    w.move(120, 90); w.resize(880, 540)
    yield 600
    before = w.geometry()
    out = os.path.join(TMP, "quieta (dibujos).mkv")
    QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (out, ""))
    r = w.save_default()
    yield from wait(lambda: w.doc.firu_mkv)
    yield 2500                               # que llegue el aviso de mpv del tamaño del video
    after = w.geometry()
    check("CA-5 después de Ctrl+S la ventana sigue en el mismo lugar y tamaño",
          r == "async" and w.doc.firu_mkv and after == before, f"{before} → {after}")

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
QTimer.singleShot(500, step)
app.exec()
n = sum(1 for _n, ok in checks if ok)
print(f"B33 {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
