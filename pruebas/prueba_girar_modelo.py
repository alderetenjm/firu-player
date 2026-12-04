"""3.0 beta: girar y espejar, modelo sin Qt (CA-B1..B5, B7, B8 y la matemática de los filtros).
Correr desde pruebas/videos (después de generar_videos.sh):  python3 ../prueba_girar_modelo.py  → "GIRAR MODELO OK n/n"."""
import json, math, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np
from PIL import Image
import edicion as E
import dibujos as D

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

tmp = tempfile.mkdtemp(prefix="girar_")

# ---------------------------------------------------------------- matemática: el filtro y la matriz dicen lo mismo
rng = np.random.default_rng(7)
W0, H0 = 6, 4
img = rng.integers(0, 255, (H0, W0, 3), dtype=np.uint8)
img[:, :, 0] = np.arange(W0 * H0, dtype=np.uint8).reshape(H0, W0) * 9 + 3        # cada píxel distinto
src = os.path.join(tmp, "src.png")
Image.fromarray(img).save(src)

def ff(vf, out):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf", vf, "-frames:v", "1", out], check=True)
    return np.asarray(Image.open(out).convert("RGB"))

def apply_screen(a, op):
    """La operación de PANTALLA sobre una imagen (numpy), como la entendería una persona."""
    kind, arg = op
    if kind == "girar90":
        return np.rot90(a, -1)                       # horario
    if kind == "espejo_h":
        return a[:, ::-1]
    if kind == "espejo_v":
        return a[::-1, :]
    raise ValueError(kind)

bad = []
states = [(0.0, False)]
seqs = [[("girar90", 0)], [("girar90", 0)] * 2, [("girar90", 0)] * 3, [("espejo_h", 0)], [("espejo_v", 0)],
        [("girar90", 0), ("espejo_h", 0)], [("espejo_h", 0), ("girar90", 0)], [("girar90", 0), ("espejo_v", 0)],
        [("girar90", 0), ("espejo_h", 0), ("girar90", 0)], [("espejo_h", 0), ("espejo_v", 0)],
        [("espejo_h", 0), ("espejo_h", 0)]]
for n, seq in enumerate(seqs):
    rot, flip = 0.0, False
    ref = img
    for op in seq:
        ref = apply_screen(ref, op)
        if op[0] == "girar90":
            rot, flip = E.compose_transform(rot, flip, "girar", 90)
        else:
            rot, flip = E.compose_transform(rot, flip, op[0])
    vf = E.transform_filter(rot, flip) or "null"
    got = ff(vf, os.path.join(tmp, f"o{n}.png"))
    if got.shape != ref.shape or not np.array_equal(got, ref):
        bad.append((seq, rot, flip, got.shape, ref.shape))
check("componer giros y espejos de pantalla = aplicarlos uno por uno a la imagen (11 secuencias, píxel a píxel)", not bad, str(bad[:2]))

bad = []
for rot in (0.0, 90.0, 180.0, -90.0):
    for flip in (False, True):
        out = ff(E.transform_filter(rot, flip) or "null", os.path.join(tmp, "m.png"))
        th, tw = out.shape[:2]
        if (tw, th) != E.transformed_size(W0, H0, rot):
            bad.append(("tamaño", rot, flip, (tw, th)))
            continue
        m = E.seg_matrix(W0, H0, rot, flip, tw, th)
        for y in range(H0):
            for x in range(W0):
                px = m[0] * (x + .5) + m[2] * (y + .5) + m[4]
                py = m[1] * (x + .5) + m[3] * (y + .5) + m[5]
                if not np.array_equal(out[int(math.floor(py)), int(math.floor(px))], img[y, x]):
                    bad.append((rot, flip, x, y))
check("la matriz de dibujos lleva cada píxel del original a donde lo deja el filtro (90° y espejos)", not bad, str(bad[:3]))

check("90° cambia el tamaño; ángulo libre agranda la caja; «llenar» la mantiene",
      E.transformed_size(320, 240, 90) == (240, 320) and E.transformed_size(320, 240, 30)[0] > 320
      and E.transformed_size(320, 240, 30, "llenar") == (320, 240))
check("ángulo 0°, 360° y -360° son lo mismo", E.norm_angle(360) == 0 and E.norm_angle(-360) == 0 and E.norm_angle(540) == 180
      and E.norm_angle(-180) == 180)

# ---------------------------------------------------------------- Doc
def fresh(path="frames.mov"):
    d = E.Doc()
    d.segments = [E.segment_for_file(path)]
    d.file = path
    return d

d = fresh()
D_ = d.duration
check("base: 320×240", d.frame_size() == (320, 240))
ok = d.change_transform(0, D_, "girar", 90)
check("CA-B1: girar a la derecha toda la película: queda 240×320", ok and d.frame_size() == (240, 320) and len(d.segments) == 1
      and d.segments[0].rot == 90.0 and not d.segments[0].whole is None)
check("…y una sola película con giro: pantalla = transpose=1 (sin grafo)", d.screen_filter().startswith("transpose=1") and "overlay" not in d.screen_filter(),
      d.screen_filter()[:60])
check("…se deshace en un paso", d.undo() and d.frame_size() == (320, 240) and d.segments[0].rot == 0.0)
d.redo()
check("…y se rehace", d.segments[0].rot == 90.0 and d.frame_size() == (240, 320))
d.undo()

# selección I-O
a, b = D_ * 0.25, D_ * 0.75
a, b = d.cut_after(a), d.cut_after(b)
ok = d.change_transform(a, b, "espejo_h")
rots = [(round(s.rot), s.flip) for s in d.segments]
check("CA-B2: espejo de una selección deja 3 tramos y sólo el del medio espejado", ok and rots == [(0, False), (0, True), (0, False)], str(rots))
check("…el tamaño de la película no cambia (primer tramo igual)", d.frame_size() == (320, 240))
check("…pantalla con giros distintos: grafo con split y overlay…", "split=2" in d.screen_filter() and "overlay" in d.screen_filter()
      and d.screen_filter().count("gte(t,") == 1, d.screen_filter()[:200])
check("…que no cambia el tiempo total", abs(d.duration - D_) < 1e-6)
check("…deshacer los une otra vez", d.undo() and len(d.segments) == 1)
d.redo()
ok = d.change_transform(a, b, "espejo_h")
check("CA-B5: dos espejos seguidos = sin espejo y los tramos vuelven a unirse", ok and len(d.segments) == 1 and not d.segments[0].flip)
d.undo(); d.undo(); d.undo()
check("(todo deshecho)", len(d.segments) == 1 and d.segments[0].rot == 0 and not d.segments[0].flip)

# desde el cabezal hasta el final
d = fresh()
t = d.cut_after(D_ / 2)
d.change_transform(t, d.duration, "girar", -90)
check("CA-B3: desde el cabezal hasta el final: dos tramos, sólo el último girado", len(d.segments) == 2
      and d.segments[0].rot == 0 and d.segments[1].rot == -90.0, str([(s.rot) for s in d.segments]))

# ángulo libre relativo
d = fresh()
d.change_transform(0, D_, "girar", 30)
d.change_transform(0, D_, "girar", 10)
check("CA-B4: 30° y después 10° = 40°", d.segments[0].rot == 40.0)
n = len(d.undo_stack)
check("CA-B4: girar 0° o 360° no hace nada ni deja un paso", not d.change_transform(0, D_, "girar", 0)
      and not d.change_transform(0, D_, "girar", 360) and len(d.undo_stack) == n)
check("ángulo libre: la película crece (bordes negros) y la matriz existe", d.frame_size()[0] > 320 and "rotate=" in d.screen_filter())
d.corners = "llenar"
check("esquinas «llenar»: la película mantiene su tamaño", d.frame_size() == (320, 240) and "scale=w=" in d.screen_filter())
d.corners = None
d.change_transform(0, D_, "restablecer")
check("restablecer vuelve al original", d.segments[0].rot == 0 and not d.segments[0].flip and d.frame_size() == (320, 240))

# tamaño de la película al girar: mantener
d = fresh()
check("girar 90° cambia el tamaño → hay que preguntar", d.transform_changes_size(0, D_, "girar", 90))
check("girar 180° no lo cambia", not d.transform_changes_size(0, D_, "girar", 180))
d.change_transform(0, D_, "girar", 90, keep_canvas=True)
check("«mantener el tamaño»: la película sigue 320×240 y el video girado entra con bordes", d.frame_size() == (320, 240)
      and d.canvas == (320, 240) and d.mixed_sizes())
d.undo()
check("…deshacer también devuelve el tamaño", d.canvas is None and d.frame_size() == (320, 240))

# dos videos de distinto tamaño, el primero girado: tamaño = primero girado
d = E.Doc(); d.segments = [E.segment_for_file("frames.mov"), E.segment_for_file("plano2.mp4")]
d.change_transform(0, d.segments[0].dur, "girar", 90)
check("el tamaño es el del primer tramo YA girado", d.frame_size() == (240, 320) and d.mixed_sizes())

# ---------------------------------------------------------------- dibujos que acompañan
d = fresh()
key = d.key_at_frame(10)
line = ("lapiz", "#ff0000", 0.01, ((0.5, 0.375), (0.25, 0.25)))      # centro de la imagen y un punto arriba a la izquierda
txt = ("texto", "#ffffff", 0.05, True, 0.1, 0.1, "hola")
d.change_drawings({key: D.Dibujo(ops=(line, txt), nota="n")})
d.change_transform(0, D_, "girar", 90, fit="encajar")
nd = d.drawings[key]
(l,) = [o for o in nd.ops if o[0] == "lapiz"]
(t_,) = [o for o in nd.ops if o[0] == "texto"]
# película nueva 240×320 (unidades = ancho 240). El centro (160,120)px → (120,160)px = (0.5, 0.6667); (80,80)px → (160,80)px = (0.6667, 0.3333)
p0, p1 = l[3]
check("CA-B7: el trazo gira con la imagen (90° horario)", abs(p0[0] - 0.5) < 1e-6 and abs(p0[1] - 160 / 240) < 1e-6
      and abs(p1[0] - 160 / 240) < 1e-6 and abs(p1[1] - 80 / 240) < 1e-6, str(l))
check("…el texto cambia de lugar, sigue siendo el mismo texto y no se gira (mismo tamaño relativo)",
      t_[6] == "hola" and t_[3] is True and abs(t_[2] - 0.05 * 320 / 240) < 1e-6, str(t_))
check("…la nota se conserva", nd.nota == "n")
d.undo()
check("…Ctrl+Z restaura giro y dibujo juntos, idénticos", d.drawings[key].ops[0] == line and d.segments[0].rot == 0)
d.redo(); d.change_transform(0, D_, "girar", -90)
back = d.drawings[key].ops[0][3]
check("girar +90° y -90° devuelve el trazo a su lugar", all(abs(a - b) < 1e-6 for p, q in zip(back, line[3]) for a, b in zip(p, q)), str(back))

# ---------------------------------------------------------------- guardar / abrir
d = fresh()
d.change_transform(d.cut_after(D_ * .3), d.cut_after(D_ * .6), "girar", 90, keep_canvas=True)
d.change_transform(0, d.cut_after(D_ * .3), "girar", 12.5, keep_canvas=True)
d.corners = "llenar"
p = os.path.join(tmp, "a.firuedit")
d.save_edit(p)
j = json.load(open(p, encoding="utf-8"))
check("CA-B8: el .firuedit con giros es versión 3 y guarda rot/flip/lienzo/esquinas",
      j["version"] == 3 and j["lienzo"] == [320, 240] and j["esquinas"] == "llenar"
      and any(s.get("rot") == 90.0 for s in j["segments"]) and any(s.get("rot") == 12.5 for s in j["segments"]), str(j)[:300])
d2, miss = E.Doc.load_edit(p)
check("…al abrir, los tramos tienen los mismos giros", [(s.rot, s.flip) for s in d2.segments] == [(s.rot, s.flip) for s in d.segments]
      and d2.canvas == (320, 240) and d2.corners == "llenar", str([(s.rot, s.flip) for s in d2.segments]))
d3 = fresh(); p3 = os.path.join(tmp, "b.firuedit"); d3.save_edit(p3)
j3 = json.load(open(p3, encoding="utf-8"))
check("una edición sin giros se sigue guardando como versión 2 (la abren las versiones anteriores)",
      j3["version"] == 2 and all("rot" not in s and "flip" not in s for s in j3["segments"]))
d4, _m = E.Doc.load_edit(p3)
check("una edición vieja abre sin giros", all(s.rot == 0 and not s.flip for s in d4.segments) and d4.canvas is None)
j3["version"] = 9
json.dump(j3, open(p3, "w", encoding="utf-8"))
try:
    E.Doc.load_edit(p3); newer = False
except E.ProbeError:
    newer = True
check("una edición de una versión más nueva avisa en vez de abrirse mal", newer)

# copiar y pegar llevan el giro
d = fresh(); d.change_transform(0, D_, "espejo_h")
piece = d.slice(0, D_ / 2)
check("copiar un tramo lleva su espejo", piece[0].flip is True)
d.segments = d.with_inserted(D_, piece)
check("pegar lo suma con su espejo y se une al vecino (mismo giro, mismo uid)", len(d.segments) >= 1 and all(s.flip for s in d.segments))

n = sum(1 for _n, ok in checks if ok)
print(f"GIRAR MODELO {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
