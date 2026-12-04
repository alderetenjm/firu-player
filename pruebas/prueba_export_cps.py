"""Beta 2: los dibujos y las notas caen en su cuadro al exportar con cualquier cps (24, 25, 29,97, 30, 60, 23,976).
Sin Qt. Uso:  python3 -I prueba_export_cps.py   (hace falta ffmpeg y ffprobe)"""
import os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from fractions import Fraction
from edicion import Doc, export_args, segment_for_file

tmp = tempfile.mkdtemp(prefix="fp_cps_")
def run(*a):
    return subprocess.run(a, capture_output=True, text=True)
run("ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=320x240", "-frames:v", "1", "-pix_fmt", "rgba", f"{tmp}/rojo.png")
run("ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=black@0:s=320x240,format=rgba", "-frames:v", "1", f"{tmp}/vacio.png")

ok = fail = 0
def check(c, msg):
    global ok, fail
    print(("OK    " if c else "FALLA ") + msg)
    ok += c; fail += (not c)

FRAMES1 = [1, 10, 30, 50, 100, 130, 160]       # los cuadros del feedback del usuario (contando desde 1)
for rate in ("24", "25", "30", "30000/1001", "24000/1001", "60"):
    src = f"{tmp}/v_{rate.replace('/', '_')}.mp4"
    run("ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size=320x240:rate={rate}", "-frames:v", "160",
        "-c:v", "libx264", "-bf", "2", "-pix_fmt", "yuv420p", src)
    doc = Doc(); doc.segments = [segment_for_file(src)]
    ks = [f - 1 for f in FRAMES1]
    ov = {"pngs": {k: f"{tmp}/rojo.png" for k in ks}, "blank": f"{tmp}/vacio.png",
          "notes": {k: f"nota {k + 1}" for k in ks}, "notes_mode": "subtitulos"}
    out = f"{tmp}/o_{rate.replace('/', '_')}.mp4"
    r = run("ffmpeg", *export_args(doc, "h264", out, "encajar", ov))
    check(r.returncode == 0, f"{rate} cps: exporta")
    s = run("ffmpeg", "-i", out, "-vf", "signalstats,metadata=print:key=lavfi.signalstats.VAVG", "-f", "null", "-").stderr
    v = [float(x) for x in re.findall(r"VAVG=([\d.]+)", s)]
    got = [i + 1 for i, x in enumerate(v) if x > 150]
    check(len(v) == 160, f"{rate} cps: 160 cuadros (salen {len(v)})")
    check(got == FRAMES1, f"{rate} cps: dibujos en {FRAMES1} (salen {got})")
    # tiempos exactos del video
    p = run("ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time", "-of", "csv=p=0", out).stdout.split()
    fr = Fraction(rate)
    pts = sorted(float(x) for x in p)
    check(all(abs(t - i / float(fr)) < 1e-3 for i, t in enumerate(pts)), f"{rate} cps: tiempos de los cuadros exactos")
    # 3.2: cada nota empieza justo en el tiempo de su cuadro (el video va en milisegundos) y termina en el siguiente
    sp = run("ffprobe", "-v", "error", "-select_streams", "s", "-show_entries", "packet=pts_time,duration_time,size", "-of", "csv=p=0", out).stdout.split()
    cues = [tuple(float(y) for y in x.split(",")[:2]) for x in sp if int(x.split(",")[2]) > 2]   # sin los vacíos de mov_text
    check(len(cues) == 7, f"{rate} cps: 7 notas como subtítulo")
    nxt = pts + [len(pts) / float(fr)]          # el «cuadro siguiente» del último: el final del video
    check(all(abs(c[0] - pts[k]) < 1e-6 and abs(c[0] + c[1] - nxt[k + 1]) < 1e-3 for c, k in zip(cues, ks)),
          f"{rate} cps: cada nota empieza en el tiempo de su cuadro y dura un cuadro")
print(f"EXPORT CPS {'OK' if not fail else 'FALLA'} {ok}/{ok + fail}")
sys.exit(1 if fail else 0)
