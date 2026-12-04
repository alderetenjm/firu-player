"""3.0 beta: exportar con giros (CA-B1, B6, B11). Se exporta una película con varios tramos girados y se mira, cuadro por
cuadro del archivo, a cuál de las 8 orientaciones se parece cada tramo.
Correr desde pruebas/videos:  python3 ../prueba_girar_export.py  → "GIRAR EXPORT OK n/n". Hace falta ffmpeg."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np
from PIL import Image
import edicion as E

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

tmp = tempfile.mkdtemp(prefix="girar_exp_")
run = lambda a: subprocess.run(a, check=True, capture_output=True)

# una imagen asimétrica (cuatro esquinas distintas) y un video asimétrico
g = np.zeros((300, 400, 3), np.uint8)
g[:, :, 0] = np.linspace(0, 255, 400)[None, :]
g[:, :, 1] = np.linspace(0, 255, 300)[:, None]
g[:60, :80] = (255, 255, 0); g[-60:, -80:] = (0, 255, 255)
Image.fromarray(g).save(os.path.join(tmp, "asim.png"))
run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "24", "-i", os.path.join(tmp, "asim.png"), "-t", "3",
     "-vf", "scale=320:240,format=yuv420p", "-c:v", "libx264", os.path.join(tmp, "asim.mp4")])

def frame_of(path, t, out):
    run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.4f}", "-i", path, "-frames:v", "1", out])
    return np.asarray(Image.open(out).convert("RGB"), dtype=float)

def best_orientation(got, srcpath, t, W, H):
    """De las 8 orientaciones posibles del original, ¿a cuál se parece más el cuadro exportado?"""
    best = None
    fit = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2"
    for flip in (False, True):
        for rot in (0.0, 90.0, 180.0, -90.0):
            ref = frame_of(srcpath, t, os.path.join(tmp, "x.png")) if False else None
            vf = ",".join(x for x in (E.transform_filter(rot, flip), fit) if x)
            out = os.path.join(tmp, "ref.png")
            run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.4f}", "-i", srcpath, "-vf", vf, "-frames:v", "1", out])
            r = np.asarray(Image.open(out).convert("RGB"), dtype=float)
            if r.shape != got.shape:
                continue
            d = float(np.abs(r - got).mean())
            if best is None or d < best[0]:
                best = (d, rot, flip)
    return best

vid = os.path.join(tmp, "asim.mp4")
img = os.path.join(tmp, "asim.png")
A = E.segment_for_file(vid); A.end = 1.0; A.whole = False
B = E.segment_for_file("plano2.mp4"); B.end = 1.0; B.whole = False
C = E.segment_for_file(vid); C.start, C.end = 1.0, 2.0; C.whole = False
IMG = E.image_segment(img, 12, 24.0)
d = E.Doc(); d.segments = [A, B, C, IMG]
d.change_transform(0, A.dur, "girar", 90)                                  # A: 90° → la película pasa a 240×320
d.change_transform(A.dur + B.dur, A.dur + B.dur + C.dur, "espejo_h")       # C: espejo
d.change_transform(d.duration - IMG.dur, d.duration, "girar", -90)         # imagen: -90°
W, H = d.frame_size()
check("la película es de 240×320 (el primer tramo, girado)", (W, H) == (240, 320), f"{W}x{H}")

out = os.path.join(tmp, "salida.mp4")
args = E.export_args(d, "h264", out)
r = subprocess.run(["ffmpeg"] + args, capture_output=True, text=True)
check("exporta sin errores", r.returncode == 0 and os.path.exists(out), r.stderr[-300:])
pr = E.probe(out)
check("CA-B1: el archivo exportado es de 240×320", (pr.width, pr.height) == (240, 320), f"{pr.width}x{pr.height}")
check("…y dura lo mismo que la película", abs(pr.duration - d.duration) < 0.15, f"{pr.duration} vs {d.duration}")

def got_at(t):
    return frame_of(out, t, os.path.join(tmp, "got.png"))

exp = [("tramo A (video, 90°)", 0.5, vid, 0.5, 90.0, False),
       ("tramo B (otro video, sin giro, otro tamaño)", 1.5, "plano2.mp4", 0.5, 0.0, False),
       ("tramo C (video, espejo)", 2.5, vid, 1.5, 0.0, True)]
for name, t_out, src, t_src, rot, flip in exp:
    got = got_at(t_out)
    b = best_orientation(got, src, t_src, W, H)
    check(f"CA-B6: {name} sale con su orientación", b and abs(b[1] - rot) < 1e-6 and b[2] == flip, str(b))

# imagen con -90°: la imagen dura 12 cuadros al final
t_img = 3.0 + 0.25
got = got_at(t_img)
fit = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2"
best = None
for flip in (False, True):
    for rot in (0.0, 90.0, 180.0, -90.0):
        vf = ",".join(x for x in (E.transform_filter(rot, flip), fit) if x)
        o = os.path.join(tmp, "refi.png")
        run(["ffmpeg", "-loglevel", "error", "-y", "-i", img, "-vf", vf, "-frames:v", "1", o])
        ref = np.asarray(Image.open(o).convert("RGB"), dtype=float)
        dd = float(np.abs(ref - got).mean())
        if best is None or dd < best[0]:
            best = (dd, rot, flip)
check("CA-B11: la imagen fija también sale girada (-90°)", abs(best[1] - (-90.0)) < 1e-6 and not best[2], str(best))

# ángulo libre: la caja crece y el archivo sale
d2 = E.Doc(); d2.segments = [E.segment_for_file(vid)]
d2.change_transform(0, d2.duration, "girar", 20)
out2 = os.path.join(tmp, "libre.mp4")
r2 = subprocess.run(["ffmpeg"] + E.export_args(d2, "h264", out2), capture_output=True, text=True)
p2 = E.probe(out2)
check("ángulo libre (20°) con bordes negros: sale con la caja agrandada y esquinas negras",
      r2.returncode == 0 and (p2.width, p2.height) == d2.frame_size() and p2.width > 320, f"{p2.width}x{p2.height} {r2.stderr[-200:]}")
g2 = frame_of(out2, 0.5, os.path.join(tmp, "g2.png"))
check("…la esquina superior izquierda es negra", g2[:6, :6].mean() < 20, str(g2[:6, :6].mean()))
d2.corners = "llenar"
out3 = os.path.join(tmp, "llenar.mp4")
r3 = subprocess.run(["ffmpeg"] + E.export_args(d2, "h264", out3), capture_output=True, text=True)
p3 = E.probe(out3)
g3 = frame_of(out3, 0.5, os.path.join(tmp, "g3.png"))
check("ángulo libre con «llenar»: mismo tamaño que el original y sin esquinas negras",
      r3.returncode == 0 and (p3.width, p3.height) == (320, 240) and g3[:6, :6].mean() > 20 and g3[-6:, -6:].mean() > 20,
      f"{p3.width}x{p3.height} {g3[:6, :6].mean():.0f} {g3[-6:, -6:].mean():.0f} {r3.stderr[-200:]}")

# sin giros, nada cambia: el mismo comando que antes
d0 = E.Doc(); d0.segments = [E.segment_for_file(vid)]
a0 = " ".join(E.export_args(d0, "h264", os.path.join(tmp, "z.mp4")))
check("sin giros el filtro no lleva nada de más", "transpose" not in a0 and "hflip" not in a0 and "rotate" not in a0)

n = sum(1 for _n, ok in checks if ok)
print(f"GIRAR EXPORT {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
