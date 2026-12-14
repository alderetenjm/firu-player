"""3.6 beta, sin ventanas: ecualizador, volumen y desfase al exportar; recortar bordes (cuentas, filtro, dibujos,
.firuedit, deshacer); íconos. Criterios: docs/specs/2026-12-3.6/SPEC.md (CA-C1..C3, CA-D1, CA-F1).
Correr desde pruebas/videos:  python3 ../prueba_36_modelo.py   → "M36 OK n/n"
"""
import json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import edicion as E
import sonido as S
import dibujos as D
from formatos import PRESET_OPTS

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

TMP = tempfile.mkdtemp(prefix="firu36m_")

def make(path, tone=440, secs=2):
    if not os.path.exists(path):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x240:r=24",
                        "-f", "lavfi", "-i", f"sine=f={tone}:r=48000", "-t", str(secs), "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", path], check=True)

def export(doc, out, sound=None, opts=None, overlay=None):
    args = E.export_args_opts(doc, opts or PRESET_OPTS["h264"], out, "encajar", overlay, sound)
    r = subprocess.run(["ffmpeg", "-nostdin"] + args, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-1500:])
    return r.returncode == 0

def mean_db(path, extra=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", (extra + "," if extra else "") + "volumedetect",
                        "-vn", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"mean_volume: (-?[\d.]+|-inf) dB", r.stderr)
    return float(m.group(1)) if m and m.group(1) != "-inf" else -200.0

def duration(path, stream="a"):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", f"{stream}:0", "-show_entries",
                        "stream=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return -1.0

def doc_for(path):
    d = E.Doc()
    d.segments = [E.segment_for_file(os.path.abspath(path))]
    d.file = os.path.abspath(path)
    return d

# ------------------------------------------------------------------ C2: ecualizador (cuentas)
eq = S.eq_default()
check("CA-C2 de fábrica: plano y apagado, sin filtro", not eq["on"] and S.eq_filter(eq) == "")
eq2 = dict(eq, on=True, bands=[-20.0] + [0.0] * 9)
check("CA-C2 el filtro tiene sólo las bandas que no están en 0", S.eq_filter(eq2) == "equalizer=f=60:t=o:w=1:g=-20",
      S.eq_filter(eq2))
check("CA-C2 apagado no lleva filtro aunque tenga ajuste", S.eq_filter(dict(eq2, on=False)) == "")
check("CA-C2 con preamplificación", S.eq_filter(dict(eq2, preamp=3.0)).endswith(",volume=3dB"))
check("CA-C2 mpv lo recibe como lavfi", S.mpv_af(eq2) == "lavfi=[equalizer=f=60:t=o:w=1:g=-20]")
e3 = S.set_simple(S.eq_default(), 2, 6)
check("CA-C2 modo simple: «agudos» mueve sus 4 bandas y prende el ecualizador",
      e3["bands"] == [0, 0, 0, 0, 0, 0, 6, 6, 6, 6] and e3["on"] and S.simple_value(e3, 2) == 6)
check("CA-C2 lo guardado se arregla si está mal", S.eq_clean({"bands": ["x"]}) == S.eq_default()
      and S.eq_clean({"bands": [99] * 10, "on": 1})["bands"][0] == 20)
check("CA-C3 el desfase queda entre −5000 y +5000 ms", S.clamp_delay(9000) == 5000 and S.clamp_delay("-7000") == -5000)

# ------------------------------------------------------------------ C1/C2/C3: exportar con sonido
A = os.path.join(TMP, "a440.mp4")
L = os.path.join(TMP, "a60.mp4")
make(A, 440)
make(L, 60)
doc = doc_for(A)
o0, o1 = os.path.join(TMP, "normal.mp4"), os.path.join(TMP, "fuerte.mp4")
export(doc, o0)
export(doc, o1, {"volume": 200, "eq": "", "delay": 0})
d0, d1 = mean_db(o0), mean_db(o1)
check("CA-C1 exportar con «Subir el volumen» (200 %) sube el nivel ~6 dB", 4.5 < d1 - d0 < 7.5, f"{d0} → {d1}")
docl = doc_for(L)
q0, q1 = os.path.join(TMP, "graves.mp4"), os.path.join(TMP, "graves_eq.mp4")
export(docl, q0)
export(docl, q1, {"volume": 100, "eq": S.eq_filter(eq2), "delay": 0})
g0, g1 = mean_db(q0), mean_db(q1)
check("CA-C2 exportar «Con ecualizador» (60 Hz a −20 dB) baja un tono de 60 Hz", g0 - g1 > 8, f"{g0} → {g1}")
p1 = os.path.join(TMP, "desfase.mp4")
export(doc, p1, {"volume": 100, "eq": "", "delay": 500})
head = mean_db(p1, "atrim=0:0.4")
rest = mean_db(p1, "atrim=0.6:1.8")
check("CA-C3 exportar con +500 ms: silencio al principio", head < -60 and rest > -40, f"{head} / {rest}")
check("CA-C3 el largo del audio no cambia", abs(duration(p1) - duration(o0)) < 0.05, f"{duration(p1)} vs {duration(o0)}")
n1 = os.path.join(TMP, "desfase_neg.mp4")
export(doc, n1, {"volume": 100, "eq": "", "delay": -500})
check("CA-C3 con −500 ms el audio se adelanta y el largo tampoco cambia",
      abs(duration(n1) - duration(o0)) < 0.05 and mean_db(n1, "atrim=1.6:1.9") < -60, f"{duration(n1)}")
doc.audio_delay = 120
ed = os.path.join(TMP, "con desfase.firuedit")
doc.save_edit(ed)
d2, _missing = E.Doc.load_edit(ed)
check("CA-C3 el desfase de este archivo se guarda en el .firuedit y se lee", d2.audio_delay == 120
      and json.load(open(ed, encoding="utf-8")).get("desfase_audio") == 120)
check("CA-C3 con desfase, guardar .mkv no copia sin recomprimir", not E.plain_movie(d2))
doc.audio_delay = 0

# ------------------------------------------------------------------ D1: recortar bordes (cuentas, filtro, archivo)
cv = E.crop_values
check("CA-D1 crop_values: pares y en rango", cv(320, 240, 11, 0, 7, 3) == (10, 0, 6, 2))
check("CA-D1 crop_values: quedan al menos 16 × 16", cv(320, 240, 200, 200, 0, 0) is not None
      and 320 - sum(cv(320, 240, 200, 200, 0, 0)[:2]) >= 16)
check("CA-D1 crop_values: sin recorte es None", cv(320, 240, 0, 1, 0, 0) is None)
for (W, H, rw, rh) in ((1080, 1920, 4, 5), (1920, 1080, 1, 1), (1920, 1080, 9, 16), (1080, 1920, 16, 9),
                       (320, 240, 16, 9)):
    l, r, t, b = E.crop_for_ratio(W, H, rw, rh)
    w2, h2 = W - l - r, H - t - b
    check(f"CA-D1 crop_for_ratio {W}×{H} → {rw}:{rh} da {w2}×{h2}, par y centrado",
          all(v % 2 == 0 for v in (l, r, t, b)) and abs(w2 / h2 - rw / rh) < 0.01 and abs(l - r) <= 2
          and abs(t - b) <= 2)
docc = doc_for(A)
docc.drawings = {(docc.segments[0].uid, 5): D.Dibujo(ops=(("lapiz", "#ff0000", 0.01, ((0.5, 0.25), (0.75, 0.5))),))}
n_undo = len(docc.undo_stack)
docc.change_crop((40, 40, 20, 20))
check("CA-D1 recortar: la película mide lo recortado y el filtro es crop", docc.frame_size() == (240, 200)
      and docc.crop_filter() == "crop=240:200:40:20" and docc.screen_filter().endswith("crop=240:200:40:20"))
pts = list(docc.drawings.values())[0].ops[0][3]
# (0.5, 0.25) de 320 de ancho = píxel (160, 80) → en lo recortado (120, 60) → /240 = (0.5, 0.25)
check("CA-D1 el dibujo queda pegado a la imagen (mismo píxel del original)",
      abs(pts[0][0] - 0.5) < 1e-9 and abs(pts[0][1] - 0.25) < 1e-9 and abs(pts[1][0] - (240 - 40) / 240) < 1e-9
      and abs(list(docc.drawings.values())[0].ops[0][2] - 0.01 * 320 / 240) < 1e-9, str(pts))
check("CA-D1 es un paso de deshacer", len(docc.undo_stack) == n_undo + 1 and docc.modified)
oc = os.path.join(TMP, "recortado.mp4")
export(docc, oc)
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                    "-of", "csv=p=0", oc], capture_output=True, text=True)
check("CA-D1 el video exportado mide lo recortado", r.stdout.strip() == "240,200", r.stdout.strip())
check("CA-D1 con recorte, guardar .mkv vuelve a comprimir", not E.plain_movie(docc))
ec = os.path.join(TMP, "recortado.firuedit")
docc.save_edit(ec)
j = json.load(open(ec, encoding="utf-8"))
d3, _m = E.Doc.load_edit(ec)
check("CA-D1 el recorte se guarda en el .firuedit (versión 6) y se lee", j.get("recorte") == [40, 40, 20, 20]
      and j.get("version") == 6 and d3.crop == (40, 40, 20, 20))
docc.undo()
check("CA-D1 Ctrl+Z lo saca y el dibujo vuelve", docc.crop is None and docc.frame_size() == (320, 240)
      and list(docc.drawings.values())[0].ops[0][3][0] == (0.5, 0.25))
docc.change_crop((40, 40, 20, 20))
docc.change_transform(0, docc.duration, "girar", 90)
check("CA-D1 girar 90° (cambia el tamaño): el recorte se quita", docc.crop is None and docc.frame_size() == (240, 320))
docc.undo()
docc.change_transform(0, docc.duration, "espejo_h")
check("CA-D1 espejar (mismo tamaño): el recorte sigue", docc.crop == (40, 40, 20, 20))

print(f"M36 {'OK' if all(ok for _n, ok in checks) else 'FALLA'} {sum(ok for _n, ok in checks)}/{len(checks)}")
sys.exit(0 if all(ok for _n, ok in checks) else 1)
