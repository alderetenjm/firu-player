import os, sys
os.makedirs('salida', exist_ok=True)
import sys, subprocess, os, glob, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from edicion import *
import formatos as F
d = Doc(); d.segments = [segment_for_file("frames.mov")]
d.change(d.slice(0, 1.0) + [segment_for_file("plano2.mp4")])
d.change(d.slice(0, 2.0))   # 24 cuadros + 24 cuadros = 2 s
ok = fail = 0
def run(opts, tag):
    global ok, fail
    out = f"salida/{tag}{F.extension(opts) or '.x'}"
    for f in glob.glob("salida/*"): os.remove(f)
    try:
        args = export_args_opts(d, opts, out)
    except Exception as e:
        print("ERR args", tag, e); fail += 1; return
    r = subprocess.run(["ffmpeg", "-nostdin"] + args, capture_output=True, text=True)
    files = glob.glob("salida/*")
    if r.returncode != 0 or not files:
        fail += 1; print("FALLA", tag, r.stderr.strip().splitlines()[-3:]); return
    if opts["container"] == "seq":
        ok += 1; print(f"ok   {tag:38s} {len(files)} imágenes"); return
    pr = json.loads(subprocess.run(["ffprobe","-v","error","-count_frames","-show_entries","stream=codec_name,width,height,nb_read_frames,codec_type","-of","json",files[0]],capture_output=True,text=True).stdout)
    st = "; ".join(f"{s.get('codec_name')} {s.get('width','')}x{s.get('height','')} {s.get('nb_read_frames','')}".replace("x ","") for s in pr["streams"])
    ok += 1; print(f"ok   {tag:38s} {st}")
for c, cd in F.CONTAINERS.items():
    vs = cd["v"] or [None]
    for v in vs:
        if v and not F.vcodec_ok(c, v): print("—   no disponible", c, v); continue
        acs = cd["a"] if (c == "audio") else ([cd["a"][0]] if cd["a"] else [None])
        for a in acs:
            if a and not F.acodec_ok(a): print("—   no disponible", c, a); continue
            opts = dict(container=c, vcodec=v, quality="high", size=720 if c not in ("audio",) else "orig", fps="orig", acodec=a or "none")
            run(opts, f"{c}-{v}-{a}")
# variantes: audio extra, tamaños, fps, calidades
for c,v,a in [("mkv","h264","opus"),("mkv","h264","pcm24"),("mov","prores","aac"),("mp4","h264","mp3"),("avi","mjpeg","mp3"),("ts","hevc","mp2")]:
    run(dict(container=c, vcodec=v, quality="max", size="orig", fps="orig", acodec=a), f"A-{c}-{v}-{a}")
for size in ["half", "quarter", 480, 2160]:
    run(dict(container="mp4", vcodec="h264", quality="low", size=size, fps="12", acodec="aac"), f"S-{size}-12fps")
for k in ["whatsapp","instagram","h264","prores"]:
    run(F.PRESET_OPTS[k], f"P-{k}")
print("OK", ok, "FALLAS", fail)
