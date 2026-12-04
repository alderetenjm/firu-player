"""Todos los formatos de exportación: contenedores, códecs de video y de audio, tamaños y cuadros por segundo.

Cada exportación es un diccionario de opciones:
    {"container": "mp4", "vcodec": "h264", "quality": "high", "size": "orig", "fps": "orig", "acodec": "aac"}
Los atajos (WhatsApp, Instagram, …) son sólo opciones ya elegidas.
"""
from __future__ import annotations

from idioma import _

import subprocess

from edicion import NO_WINDOW, find_tool

QUALITIES = [("max", "Máxima"), ("high", "Alta"), ("med", "Media"), ("low", "Baja")]

SIZES = [("orig", "Original"), (2160, "4K (2160p)"), (1440, "1440p"), (1080, "1080p (Full HD)"), (720, "720p (HD)"),
         (480, "480p"), (360, "360p"), ("half", "La mitad"), ("quarter", "Un cuarto")]

FPS = [("orig", "Original"), ("12", "12"), ("15", "15"), ("24000/1001", "23,976"), ("24", "24"), ("25", "25"),
       ("30000/1001", "29,97"), ("30", "30"), ("50", "50"), ("60000/1001", "59,94"), ("60", "60")]

# --- códecs de video ---------------------------------------------------------
# enc: encoder de FFmpeg (o lista de alternativas); lossless: sin opción de calidad; even: necesita medidas pares
VCODECS = {
    "h264":       dict(label="H.264", enc="libx264", even=True),
    "hevc":       dict(label="H.265 / HEVC", enc="libx265", even=True),
    "av1":        dict(label="AV1", enc=["libsvtav1", "libaom-av1"], even=True),
    "vp9":        dict(label="VP9", enc="libvpx-vp9", even=True),
    "vp8":        dict(label="VP8", enc="libvpx", even=True),
    "prores":     dict(label="Apple ProRes 422", enc="prores_ks", qlabels=("422 HQ", "422", "422 LT", "Proxy")),
    "prores4444": dict(label="Apple ProRes 4444", enc="prores_ks", lossless=True),
    "dnxhr":      dict(label="Avid DNxHR", enc="dnxhd", qlabels=("HQX (10 bits)", "HQ", "SQ", "LB")),
    "cfhd":       dict(label="GoPro CineForm", enc="cfhd", even=True),
    "hap":        dict(label="HAP (para VJ)", enc="hap", lossless=True, mult4=True),
    "ffv1":       dict(label="FFV1 (sin pérdida)", enc="ffv1", lossless=True),
    "utvideo":    dict(label="Ut Video (sin pérdida)", enc="utvideo", lossless=True),
    "png":        dict(label="PNG (sin pérdida)", enc="png", lossless=True),
    "qtrle":      dict(label="QuickTime Animation", enc="qtrle", lossless=True),
    "mjpeg":      dict(label="Motion JPEG", enc="mjpeg"),
    "mpeg4":      dict(label="MPEG-4 Part 2 / Xvid", enc="mpeg4", even=True),
    "mpeg2":      dict(label="MPEG-2", enc="mpeg2video", even=True),
    "raw":        dict(label="Sin compresión", enc="rawvideo", lossless=True),
}

# --- códecs de audio ---------------------------------------------------------
ACODECS = {
    "aac":   dict(label="AAC", enc="aac"),
    "mp3":   dict(label="MP3", enc="libmp3lame"),
    "opus":  dict(label="Opus", enc="libopus"),
    "vorbis": dict(label="Vorbis", enc="libvorbis"),
    "flac":  dict(label="FLAC (sin pérdida)", enc="flac"),
    "pcm16": dict(label="PCM 16 bits (sin compresión)", enc="pcm_s16le"),
    "pcm24": dict(label="PCM 24 bits (sin compresión)", enc="pcm_s24le"),
    "mp2":   dict(label="MPEG Audio Layer II", enc="mp2"),
    "none":  dict(label="Sin audio", enc=None),
}

# --- contenedores ------------------------------------------------------------
CONTAINERS = {
    "mp4":  dict(label="MP4 (.mp4)", ext=".mp4", v=["h264", "hevc", "av1", "mpeg4", "mpeg2"],
                 a=["aac", "mp3", "opus", "flac", "none"]),
    "mov":  dict(label="QuickTime (.mov)", ext=".mov",
                 v=["prores", "prores4444", "h264", "hevc", "dnxhr", "cfhd", "hap", "png", "qtrle", "mjpeg", "raw",
                    "mpeg4"],
                 a=["pcm16", "pcm24", "aac", "mp3", "none"]),
    "mkv":  dict(label="Matroska (.mkv)", ext=".mkv",
                 v=["h264", "hevc", "av1", "vp9", "vp8", "ffv1", "utvideo", "prores", "dnxhr", "mjpeg", "mpeg4",
                    "mpeg2"],
                 a=["flac", "aac", "opus", "vorbis", "mp3", "pcm16", "pcm24", "none"]),
    "webm": dict(label="WebM (.webm)", ext=".webm", v=["vp9", "av1", "vp8"], a=["opus", "vorbis", "none"]),
    "avi":  dict(label="AVI (.avi)", ext=".avi", v=["mjpeg", "mpeg4", "utvideo", "ffv1", "raw", "h264"],
                 a=["pcm16", "mp3", "none"]),
    "mxf":  dict(label="MXF (.mxf)", ext=".mxf", v=["dnxhr", "mpeg2"], a=["pcm24", "pcm16"]),
    "mpg":  dict(label="MPEG-2 Program Stream (.mpg)", ext=".mpg", v=["mpeg2"], a=["mp2", "none"]),
    "ts":   dict(label="MPEG Transport Stream (.ts)", ext=".ts", v=["h264", "hevc", "mpeg2"], a=["aac", "mp2", "none"]),
    "gif":  dict(label="GIF animado (.gif)", ext=".gif", v=["gif"], a=[]),
    "seq":  dict(label="Secuencia de imágenes (una por cuadro)", ext="", v=["png", "jpg", "tiff", "exr", "dpx"], a=[]),
    "audio": dict(label="Solo audio", ext="", v=[], a=["wav16", "wav24", "mp3", "m4a", "flac", "opus", "ogg"]),
}

IMAGE_SEQ = {
    "png":  dict(label="PNG", enc="png", ext=".png"),
    "jpg":  dict(label="JPEG", enc="mjpeg", ext=".jpg"),
    "tiff": dict(label="TIFF", enc="tiff", ext=".tif"),
    "exr":  dict(label="OpenEXR", enc="exr", ext=".exr"),
    "dpx":  dict(label="DPX", enc="dpx", ext=".dpx"),
}

AUDIO_ONLY = {
    "wav16": dict(label="WAV 16 bits", ext=".wav", a="pcm16"),
    "wav24": dict(label="WAV 24 bits", ext=".wav", a="pcm24"),
    "mp3":   dict(label="MP3", ext=".mp3", a="mp3"),
    "m4a":   dict(label="AAC (.m4a)", ext=".m4a", a="aac"),
    "flac":  dict(label="FLAC", ext=".flac", a="flac"),
    "opus":  dict(label="Opus (.opus)", ext=".opus", a="opus"),
    "ogg":   dict(label="Ogg Vorbis (.ogg)", ext=".ogg", a="vorbis"),
}

# --- los atajos de siempre -----------------------------------------------------
PRESET_OPTS = {
    "whatsapp":  dict(container="mp4", vcodec="h264", quality="high", size="orig", fps="orig", acodec="aac",
                      abitrate="192k"),
    "instagram": dict(container="mp4", vcodec="h264", quality="high", crf=19, size="ig", fps="orig", acodec="aac",
                      abitrate="192k", maxrate="12M"),
    "h264":      dict(container="mp4", vcodec="h264", quality="max", crf=16, size="orig", fps="orig", acodec="aac",
                      abitrate="256k"),
    "prores":    dict(container="mov", vcodec="prores", quality="max", size="orig", fps="orig", acodec="pcm16"),
}

DEFAULT_CUSTOM = dict(container="mov", vcodec="prores", quality="max", size="orig", fps="orig", acodec="pcm16")


# ---------------------------------------------------------------------------
# Qué encoders tiene este FFmpeg
# ---------------------------------------------------------------------------
_encoders: set[str] | None = None


def available_encoders() -> set[str]:
    global _encoders
    if _encoders is None:
        _encoders = set()
        ff = find_tool("ffmpeg")
        if ff:
            try:
                r = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True,
                                   timeout=20, creationflags=NO_WINDOW)
                for line in r.stdout.splitlines():
                    parts = line.split()
                    if len(parts) >= 2 and len(parts[0]) == 6 and parts[0][0] in "VAS":
                        _encoders.add(parts[1])
            except (OSError, subprocess.TimeoutExpired):
                pass
    return _encoders


def video_encoder(vcodec: str) -> str | None:
    enc = VCODECS[vcodec]["enc"] if vcodec in VCODECS else None
    for e in (enc if isinstance(enc, list) else [enc]):
        if e in available_encoders():
            return e
    return None


def vcodec_ok(container: str, vcodec: str) -> bool:
    if container == "gif":
        return "gif" in available_encoders()
    if container == "seq":
        return IMAGE_SEQ[vcodec]["enc"] in available_encoders()
    return video_encoder(vcodec) is not None


def acodec_ok(acodec: str) -> bool:
    if acodec in AUDIO_ONLY:
        acodec = AUDIO_ONLY[acodec]["a"]
    enc = ACODECS[acodec]["enc"]
    return enc is None or enc in available_encoders()


def vcodec_label(container: str, vcodec: str) -> str:
    if container == "gif":
        return "GIF"
    if container == "seq":
        return _(IMAGE_SEQ[vcodec]["label"])
    return _(VCODECS[vcodec]["label"])


def acodec_label(container: str, acodec: str) -> str:
    if container == "audio":
        return _(AUDIO_ONLY[acodec]["label"])
    return _(ACODECS[acodec]["label"])


def has_quality(opts: dict) -> bool:
    c, v = opts["container"], opts.get("vcodec")
    if c == "seq":
        return v == "jpg"
    if c in ("gif", "audio"):
        return c == "audio" and AUDIO_ONLY[opts["acodec"]]["a"] in ("mp3", "aac", "opus", "vorbis")
    return not VCODECS[v].get("lossless")


def quality_labels(opts: dict) -> list[str]:
    v = opts.get("vcodec")
    ql = VCODECS.get(v, {}).get("qlabels") if opts["container"] not in ("seq", "gif", "audio") else None
    return [f"{_(lab)} — {ql[i]}" if ql else _(lab) for i, (_k, lab) in enumerate(QUALITIES)]


def extension(opts: dict) -> str:
    c = opts["container"]
    if c == "seq":
        return IMAGE_SEQ[opts["vcodec"]]["ext"]
    if c == "audio":
        return AUDIO_ONLY[opts["acodec"]]["ext"]
    return CONTAINERS[c]["ext"]


def describe(opts: dict) -> str:
    c = opts["container"]
    parts = [_(CONTAINERS[c]["label"]).split(" (")[0]]
    if c != "audio":
        parts.append(vcodec_label(c, opts["vcodec"]))
    if has_quality(opts):
        parts.append(_(dict(QUALITIES)[opts["quality"]]).lower())
    if c != "audio":
        if opts.get("size", "orig") != "orig":
            parts.append(_(dict(SIZES).get(opts["size"], "")).split(" (")[0])
        if opts.get("fps", "orig") != "orig":
            parts.append(_(dict(FPS).get(opts["fps"], "")) + " " + _("cps"))
    a = opts.get("acodec")
    if c == "audio":
        parts.append(_(AUDIO_ONLY[a]["label"]))
    elif a and c not in ("gif", "seq"):
        parts.append(_("audio") + " " + _(ACODECS[a]["label"]).split(" (")[0])
    return " · ".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# Argumentos de FFmpeg para video y audio
# ---------------------------------------------------------------------------
_Q = {"max": 0, "high": 1, "med": 2, "low": 3}


def video_args(opts: dict) -> tuple[list[str], str | None]:
    """(argumentos del encoder, pix_fmt) para el códec elegido."""
    c, v, q = opts["container"], opts["vcodec"], _Q.get(opts.get("quality", "high"), 1)
    if c == "gif":
        return [], None
    if c == "seq":
        if v == "png":
            return ["-c:v", "png"], "rgb24"
        if v == "jpg":
            return ["-c:v", "mjpeg", "-q:v", str([1, 2, 4, 8][q])], "yuvj444p"
        if v == "tiff":
            return ["-c:v", "tiff", "-compression_algo", "lzw"], "rgb24"
        if v == "exr":
            return ["-c:v", "exr", "-compression", "zip1"], "gbrpf32le"
        if v == "dpx":
            return ["-c:v", "dpx"], "rgb48le"
    enc = video_encoder(v)
    if v == "h264":
        crf = opts.get("crf", [14, 18, 23, 28][q])
        a = ["-c:v", enc, "-preset", "medium", "-crf", str(crf), "-profile:v", "high"]
        if opts.get("maxrate"):
            a += ["-maxrate", opts["maxrate"], "-bufsize", str(int(opts["maxrate"][:-1]) * 2) + "M"]
        if c in ("mp4", "mov"):
            a += ["-tag:v", "avc1"]
        return a, "yuv420p"
    if v == "hevc":
        a = ["-c:v", enc, "-preset", "medium", "-crf", str([16, 21, 26, 31][q]), "-x265-params", "log-level=error"]
        if c in ("mp4", "mov"):
            a += ["-tag:v", "hvc1"]
        return a, "yuv420p"
    if v == "av1":
        if enc == "libsvtav1":
            return ["-c:v", enc, "-preset", "8", "-crf", str([22, 30, 37, 45][q])], "yuv420p"
        return ["-c:v", enc, "-cpu-used", "6", "-row-mt", "1", "-crf", str([22, 30, 37, 45][q]), "-b:v", "0"], \
            "yuv420p"
    if v == "vp9":
        return ["-c:v", enc, "-b:v", "0", "-crf", str([18, 28, 34, 42][q]), "-row-mt", "1", "-deadline", "good",
                "-cpu-used", "4"], "yuv420p"
    if v == "vp8":
        return ["-c:v", enc, "-b:v", "20M", "-crf", str([6, 10, 20, 35][q]), "-deadline", "good", "-cpu-used", "4"], \
            "yuv420p"
    if v == "prores":
        return ["-c:v", "prores_ks", "-profile:v", str([3, 2, 1, 0][q]), "-vendor", "apl0"], "yuv422p10le"
    if v == "prores4444":
        return ["-c:v", "prores_ks", "-profile:v", "4", "-vendor", "apl0"], "yuv444p10le"
    if v == "dnxhr":
        prof, pix = [("dnxhr_hqx", "yuv422p10le"), ("dnxhr_hq", "yuv422p"), ("dnxhr_sq", "yuv422p"),
                     ("dnxhr_lb", "yuv422p")][q]
        return ["-c:v", "dnxhd", "-profile:v", prof], pix
    if v == "cfhd":
        return ["-c:v", "cfhd", "-quality", ["film3+", "film1", "high", "medium"][q]], "yuv422p10le"
    if v == "hap":
        return ["-c:v", "hap", "-format", "hap"], "rgb0"
    if v == "ffv1":
        return ["-c:v", "ffv1", "-level", "3", "-g", "1", "-slicecrc", "1"], None
    if v == "utvideo":
        return ["-c:v", "utvideo"], "yuv422p"
    if v == "png":
        return ["-c:v", "png"], "rgb24"
    if v == "qtrle":
        return ["-c:v", "qtrle"], "rgb24"
    if v == "mjpeg":
        return ["-c:v", "mjpeg", "-q:v", str([1, 3, 6, 10][q])], "yuvj422p"
    if v == "mpeg4":
        a = ["-c:v", "mpeg4", "-q:v", str([1, 3, 6, 10][q])]
        if c == "avi":
            a += ["-vtag", "xvid"]
        return a, "yuv420p"
    if v == "mpeg2":
        return ["-c:v", "mpeg2video", "-q:v", str([1, 3, 6, 10][q]), "-maxrate", "80M", "-bufsize", "40M"], "yuv420p"
    if v == "raw":
        return (["-c:v", "rawvideo"], "uyvy422") if c == "mov" else (["-c:v", "rawvideo"], "bgr24")
    raise ValueError(v)


def audio_args(opts: dict) -> list[str]:
    c = opts["container"]
    a = AUDIO_ONLY[opts["acodec"]]["a"] if c == "audio" else opts.get("acodec", "none")
    q = _Q.get(opts.get("quality", "high"), 1)
    if a == "none":
        return ["-an"]
    if a == "aac":
        br = opts.get("abitrate") or ["320k", "256k", "192k", "128k"][q]
        return ["-c:a", "aac", "-b:a", br, "-ac", "2", "-ar", "48000"]
    if a == "mp3":
        return ["-c:a", "libmp3lame", "-q:a", str([0, 2, 4, 6][q]), "-ac", "2", "-ar", "48000"]
    if a == "opus":
        return ["-c:a", "libopus", "-b:a", ["256k", "192k", "128k", "96k"][q], "-ac", "2", "-ar", "48000"]
    if a == "vorbis":
        return ["-c:a", "libvorbis", "-q:a", str([9, 7, 5, 3][q]), "-ac", "2", "-ar", "48000"]
    if a == "flac":
        return ["-c:a", "flac", "-ac", "2", "-ar", "48000"]
    if a == "pcm16":
        return ["-c:a", "pcm_s16le", "-ac", "2", "-ar", "48000"]
    if a == "pcm24":
        return ["-c:a", "pcm_s24le", "-ac", "2", "-ar", "48000"]
    if a == "mp2":
        return ["-c:a", "mp2", "-b:a", "256k", "-ac", "2", "-ar", "48000"]
    raise ValueError(a)


def size_filter(opts: dict, even: bool, mult4: bool = False) -> str:
    s = opts.get("size", "orig")
    m = 4 if mult4 else 2
    if s == "orig":
        f = ""
    elif s == "ig":
        f = "scale='min(1080,iw)':-2:flags=lanczos"
    elif s == "half":
        f = "scale=iw/2:ih/2:flags=lanczos"
    elif s == "quarter":
        f = "scale=iw/4:ih/4:flags=lanczos"
    else:   # lado corto = s (sirve para videos horizontales y verticales)
        f = f"scale='if(gte(iw,ih),-2,{s})':'if(gte(iw,ih),{s},-2)':flags=lanczos"
    if even or mult4 or s != "orig":
        r = f"scale=trunc(iw/{m})*{m}:trunc(ih/{m})*{m}"
        f = f"{f},{r}" if f else r
    return f
