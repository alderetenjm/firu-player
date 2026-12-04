"""Dibujos: el modelo (sin ventana). CA-05, CA-15 (modelo), CA-20, CA-21 y los archivos.

Correr desde pruebas/videos:  python3 ../prueba_dibujos_modelo.py       → "MODELO OK n/n"
"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import edicion as E
import dibujos as D

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

doc = E.Doc()
doc.segments = [E.segment_for_file("plano2.mp4")]            # 72 cuadros a 24
fps = doc.segments[0].fps
def t(k):          # un tiempo dentro del cuadro global k (como la posición de mpv parado en ese cuadro)
    i, g = 0, 0.0
    for sg in doc.segments:
        c = sg.frame_count()
        if k < c:
            return g + (sg.first_frame() + k + 0.01) / sg.fps - sg.start
        k -= c
        g += sg.dur
    return g
lapiz = ("lapiz", "#ff0000", 0.01, ((0.1, 0.1), (0.2, 0.2)))

# --- CA-05: pegado a la imagen
k10 = doc.key_at_frame(10)
doc.change_drawings({**doc.drawings, k10: D.Dibujo((lapiz,), "corregir brazo")})
check("dibujo en el cuadro 10", doc.frame_of_key(k10) == 10)
a, b = doc.cut_before(t(7)), doc.cut_after(t(8))             # parado en el 7, borrar 2 cuadros (7 y 8)
doc.change(doc.without(a, b))
check("borrar 2 cuadros antes: el dibujo pasa al 8", doc.frame_of_key(k10) == 8, str(doc.frame_of_key(k10)))
a, b = doc.cut_before(t(8)), doc.cut_after(t(8))
doc.change(doc.without(a, b))
check("borrar el cuadro dibujado: deja de verse", doc.frame_of_key(k10) is None and k10 in doc.drawings)
doc.undo()
check("Ctrl+Z: vuelve a verse en el 8", doc.frame_of_key(k10) == 8)
doc.undo()
doc.undo()
check("deshacer el dibujo: desaparece (un solo historial)", k10 not in doc.drawings)
doc.redo()
check("rehacer: vuelve", k10 in doc.drawings and doc.drawings[k10].nota == "corregir brazo")

# --- CA-15 (modelo): lo pegado en modo video sale sin dibujo
clip = [E.Segment(**{**s.__dict__, "uid": E.new_uid()}) for s in doc.slice(t(9) - 0.01, doc.cut_after(t(11)))]
doc.change(doc.with_inserted(0.0, clip))
k_new = doc.frame_of_key(k10)
check("pegar el tramo con dibujo: la copia no lo tiene",
      sum(1 for k, _key, _d in doc.visible_drawings()) == 1 and k_new is not None and k_new > 3)

# --- CA-20: cantidad de deshacer
d2 = E.Doc()
d2.segments = [E.segment_for_file("plano2.mp4")]
d2.max_undo = 5
for i in range(7):
    d2.change(d2.without(d2.cut_before(0.01 / 24), d2.cut_after(0.01 / 24)))
check("5 pasos: guarda sólo 5", len(d2.undo_stack) == 5)
n = 0
while d2.undo():
    n += 1
check("…y deshace 5 (quedan borrados los 2 primeros cortes)", n == 5 and d2.total_frames() == 72 - 2,
      str(d2.total_frames()))
check("de fábrica 200", E.Doc().max_undo == 200)

# --- CA-21: tope de memoria
E._BUDGET[:] = [20000]                                     # tope chico, para la prueba
d3 = E.Doc()
d3.segments = [E.segment_for_file("plano2.mp4")]
big = D.Dibujo(tuple(("lapiz", "#ffffff", 0.01, tuple((i / 500, 0.1) for i in range(100))) for _ in range(5)))
for k in range(30):
    d3.change_drawings({**d3.drawings, d3.key_at_frame(k): big})
check("tope de memoria: descarta los pasos viejos", len(d3.undo_stack) < 30
      and E.Doc.trimmed_for_memory, f"{d3.history_bytes()} B, {len(d3.undo_stack)} pasos")
check("…y la película actual queda entera", len(d3.drawings) == 30)
E._BUDGET[:] = []
check("tope real: 10 % de la RAM, hasta 256 MB", 0 < E.memory_budget() <= 256 << 20, str(E.memory_budget()))

# --- archivos
tmp = tempfile.mkdtemp()
f = os.path.join(tmp, "x.firudibujos")
txt = ("texto", "#000000", D.TEXT_SIZES[2], True, 0.5, 0.3, "más lento acá")
D.exportar(f, [(4, D.Dibujo((lapiz, txt), "nota", 0.5))], {"nombre": "a.mp4", "ancho": 1280, "alto": 720})
meta, items = D.importar(f)
check("exportar / importar sólo los dibujos", items == [(4, D.Dibujo((lapiz, txt), "nota", 0.5))] and
      meta["ancho"] == 1280)
open(f, "w").write('{"formato": "firudibujos", "version": 99}')
try:
    D.importar(f); ok = False
except D.FormatoError:
    ok = True
check("archivo de una versión más nueva: error claro", ok)
open(f, "w").write("{roto")
try:
    D.importar(f); ok = False
except D.FormatoError:
    ok = True
check("archivo roto: error claro", ok)
moved = D.Dibujo((lapiz, txt)).corrido(0.1)
check("otra proporción: se corre para quedar centrado", moved.ops[0][3][0] == (0.1, 0.2) and moved.ops[1][5] == 0.4)
r = os.path.join(tmp, "rec.json")
D.guardar_recuperacion(r, doc.segments, doc.drawings, {"fit": "encajar"})
rec = D.leer_recuperacion(r)
check("recuperación: tramos con uid y dibujos", rec["dibujos"] == doc.drawings and
      [s["uid"] for s in rec["tramos"]] == [s.uid for s in doc.segments])

# --- revisión: cps distintos al exportar (redondeo como el filtro fps de FFmpeg)
import subprocess
from fractions import Fraction
src = os.path.join(tmp, "grises24.mkv")        # cuadro n con gris n*4: se sabe qué cuadro original se ve
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=32x32:r=24:d=2",
                "-vf", "geq=lum='N*4':cb=128:cr=128", "-c:v", "ffv1", src], check=True)
d30 = os.path.join(tmp, "base30.mkv")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=32x32:r=30:d=1",
                "-c:v", "ffv1", d30], check=True)
dm = E.Doc()
dm.segments = [E.segment_for_file(d30), E.segment_for_file(src)]
kmap = E.output_frame_map(dm, E.movie_fps(dm))
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=30", "-f", "rawvideo", "-pix_fmt", "gray",
                      "-"], capture_output=True).stdout
frames = [raw[i * 1024 + 16 * 32 + 16] for i in range(len(raw) // 1024)]
raw0 = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                      capture_output=True).stdout
orig = [raw0[i * 1024 + 16 * 32 + 16] for i in range(len(raw0) // 1024)]
base = 30
# (al pasar de 24 a 30 cps no se pierde ningún cuadro: cada original tiene que verse en su cuadro de salida)
wrong = [n for n in range(48) if frames[kmap[base + n] - base] != orig[n]]
check("24 cps en una película de 30: cada dibujo cae en el cuadro exportado que muestra su imagen", not wrong,
      str(wrong[:5]))
check("sólo goma, sin nota: no cuenta como dibujo", D.Dibujo((("goma", 0.01, ((0.1, 0.1),)),)).vacio)
d4 = E.Doc()
d4.segments = [E.segment_for_file("plano2.mp4")]
kk = d4.key_at_frame(3)
for txt in ("s", "su", "sub", "subir"):
    d4.change_drawings({kk: D.Dibujo(nota=txt)}, note_of=kk)
check("escribir una nota de corrido es un solo paso de deshacer", len(d4.undo_stack) == 1)

bad = [n for n, ok in checks if not ok]
print(f"MODELO OK {len(checks) - len(bad)}/{len(checks)}" if not bad else "FALLARON:\n  " + "\n  ".join(bad))
sys.exit(1 if bad else 0)
