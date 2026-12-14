"""Modelo de edición de FiruPlayer.

Una "película" es una lista de tramos (Segment) que apuntan a los archivos originales.
Nunca se tocan los originales: reproducir = armar un EDL para mpv; exportar = FFmpeg.

Los cortes se ubican a mitad de camino entre dos cuadros ((n - 0.5) / fps). Así tanto mpv
como FFmpeg incluyen exactamente los cuadros que corresponden (probado cuadro por cuadro).
"""
from __future__ import annotations

import copy
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field, asdict
from fractions import Fraction
from pathlib import Path

from idioma import _

EPS = 1e-6
EDIT_EXT = ".firuedit"
EDIT_EXTS = (".firuedit", ".gabyedit")      # las ediciones de GabyPlayer 1.0 se siguen abriendo
# imágenes sueltas (lo que lee FFmpeg). GIF no: es un video
# (sólo los que mpv sabe mostrar en una lista mf://; .psd y .webp no)
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".exr", ".bmp", ".tga", ".dpx")
# qué hacer con un video o imagen de otro tamaño que el de la película
FIT_MODES = ("encajar", "encajar_agrandando", "estirar", "llenar")


def is_image(path: str) -> bool:
    return path.lower().endswith(IMAGE_EXTS)


def natural_key(path: str):
    """Orden natural por nombre: «plano2» antes que «plano10»."""
    import re
    name = os.path.basename(path).lower()
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


_UNIQ = [0]


def uniq() -> str:
    """3.6: un número distinto cada vez, para los archivos temporales de cada exportación (con la fila, dos
    exportaciones pueden estar armadas a la vez: con id() de listas ya liberadas los nombres se podían repetir)."""
    _UNIQ[0] += 1
    return f"{os.getpid()}_{_UNIQ[0]}"


def temp_dir() -> str:
    """Carpeta temporal de FiruPlayer (listas de imágenes para mpv y FFmpeg). Se borra al cerrar."""
    d = os.path.join(tempfile.gettempdir(), f"FiruPlayer_{os.getpid()}")
    os.makedirs(d, exist_ok=True)
    return d


def cleanup_temp():
    shutil.rmtree(os.path.join(tempfile.gettempdir(), f"FiruPlayer_{os.getpid()}"), ignore_errors=True)


# ---------------------------------------------------------------------------
# Herramientas externas
# ---------------------------------------------------------------------------
def tool_dirs() -> list[Path]:
    app = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    exe = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else app
    return [exe, app, exe / "bin", app / "bin"]


def find_tool(name: str) -> str | None:
    for d in tool_dirs():
        for n in (f"{name}.exe", name):
            if (d / n).is_file():
                return str(d / n)
    return shutil.which(name)


NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0   # sin ventana negra en Windows


# ---------------------------------------------------------------------------
# Info de cada archivo (ffprobe), con caché por fecha de modificación
# ---------------------------------------------------------------------------
@dataclass
class MediaInfo:
    duration: float
    width: int = 0
    height: int = 0
    fps: float = 0.0
    fps_str: str = "24"
    has_video: bool = False
    has_audio: bool = False
    vcodec: str = ""
    is_image: bool = False
    pix_fmt: str = ""


_probe_cache: dict[tuple[str, float, int], MediaInfo] = {}


class ProbeError(Exception):
    pass


def _quick_image_info(path: str) -> MediaInfo | None:
    """Tamaño de una imagen leyendo sólo el encabezado (rápido: una secuencia de 500 PNG no llama 500 veces a
    ffprobe). Sólo para los formatos que Qt sabe leer; para EXR, DPX, etc. se usa ffprobe."""
    try:
        from PySide6.QtGui import QImageReader
    except ImportError:
        return None
    r = QImageReader(path)
    if not r.canRead():
        return None
    sz = r.size()
    if not sz.isValid() or sz.width() <= 0:
        return None
    return MediaInfo(duration=0.0, width=sz.width(), height=sz.height(), has_video=True,
                     vcodec=bytes(r.format()).decode(errors="ignore"), is_image=True,
                     pix_fmt=f"qt{int(r.imageFormat().value) if hasattr(r.imageFormat(), 'value') else int(r.imageFormat())}")


def probe(path: str) -> MediaInfo:
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_mtime, st.st_size)
    if key in _probe_cache:
        return _probe_cache[key]
    if is_image(path):
        quick = _quick_image_info(path)
        if quick is not None:
            _probe_cache[key] = quick
            return quick
    ffprobe = find_tool("ffprobe")
    if not ffprobe:
        raise ProbeError(_("No encontré ffprobe (tiene que estar al lado del programa)."))
    r = subprocess.run([ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
                       capture_output=True, text=True, creationflags=NO_WINDOW)
    if r.returncode != 0:
        raise ProbeError(r.stderr.strip() or _("ffprobe falló"))
    data = json.loads(r.stdout or "{}")
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"
              and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if is_image(path):
        if not v:
            raise ProbeError(_("No pude leer la imagen."))
        info = MediaInfo(duration=0.0, width=int(v.get("width", 0)), height=int(v.get("height", 0)),
                         has_video=True, vcodec=v.get("codec_name", ""), is_image=True,
                         pix_fmt=v.get("pix_fmt", ""))
        _probe_cache[key] = info
        return info
    # 3.3: la duración de un video es la de su pista de video (la del archivo puede ser más larga por el audio o los
    # capítulos, y Firu contaba cuadros de más: en un loop con Ctrl+Enter se desfasaba)
    # Sólo si la diferencia es chica (relleno del AAC, pista de capítulos): si el audio dura bastante más que la
    # imagen, se respeta la duración del archivo, como antes (no se corta la cola de audio).
    fmt = data.get("format", {})
    fdur = _f(fmt.get("duration"))
    if "matroska" in (fmt.get("format_name") or ""):      # en MKV la etiqueta es la fiable; `duration` a veces es la del archivo
        vdur = _tag_duration(v) or _f((v or {}).get("duration"))
    else:
        vdur = _f((v or {}).get("duration")) or _tag_duration(v)
    dur = fdur or vdur or _f((a or {}).get("duration"))
    if vdur and (not fdur or 0 <= fdur - vdur <= 0.15):
        dur = vdur
    if not dur:
        raise ProbeError(_("No pude leer la duración del archivo."))
    info = MediaInfo(duration=dur, has_video=v is not None, has_audio=a is not None)
    if v:
        info.width, info.height = int(v.get("width", 0)), int(v.get("height", 0))
        info.vcodec = v.get("codec_name", "")
        info.pix_fmt = v.get("pix_fmt", "")
        rates = {}
        for k in ("avg_frame_rate", "r_frame_rate"):
            try:
                f = Fraction(v.get(k, "0/0"))
            except (ValueError, ZeroDivisionError):
                continue
            if 0 < f < 1000:
                rates[k] = f
        f = rates.get("avg_frame_rate") or rates.get("r_frame_rate")
        # 3.3: con los tiempos en milisegundos el promedio da 160000/5339 en vez de 30000/1001: si el nominal está a
        # menos de 1 %, es el de verdad (un video de cps variable de verdad sigue usando el promedio)
        r = rates.get("r_frame_rate")
        if f and r and r in STANDARD_FPS and abs(float(r) - float(f)) / float(r) < 0.01:
            f = r
        if f and f not in STANDARD_FPS:   # MKV en ms: 59,94 aparece como 19001/317; a menos de 0,1 % es el nominal
            near = min(STANDARD_FPS, key=lambda x: abs(float(x) - float(f)))
            if abs(float(near) - float(f)) / float(near) < 0.001:
                f = near
        if f:
            info.fps, info.fps_str = float(f), f"{f.numerator}/{f.denominator}"
    _probe_cache[key] = info
    return info


# cps nominales conocidos: sólo esos le ganan al promedio (en un clip muy corto r_frame_rate puede ser cualquier cosa)
STANDARD_FPS = {Fraction(n, d) for n, d in ((24000, 1001), (24, 1), (25, 1), (30000, 1001), (30, 1), (48, 1),
                                            (50, 1), (60000, 1001), (60, 1), (12, 1), (15, 1), (120, 1),
                                            (120000, 1001), (100, 1), (16, 1), (18, 1), (20, 1))}


def _tag_duration(v) -> float:
    """MKV: la duración de la pista viene en la etiqueta DURATION («00:00:05.338000000»; mkvmerge: DURATION-eng)."""
    tags = ((v or {}).get("tags") or {})
    t = next((val for k, val in tags.items() if k.upper() == "DURATION" or k.upper().startswith("DURATION-")), "")
    try:
        h, m, sec = t.split(":")
        return int(h) * 3600 + int(m) * 60 + float(sec)
    except ValueError:
        return 0.0


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------------------
# Tramos
# ---------------------------------------------------------------------------
import itertools
_UIDS = itertools.count(1)


def new_uid() -> int:
    return next(_UIDS)


def reserve_uids(upto: int):
    """Que los uid nuevos no choquen con los de una ventana recuperada."""
    global _UIDS
    nxt = next(_UIDS)
    _UIDS = itertools.count(max(nxt, upto + 1))


@dataclass
class Segment:
    path: str
    start: float          # segundos en el archivo original
    end: float
    whole: bool = False   # cubre el archivo entero (si el archivo cambia de largo, se adapta)
    fps: float = 0.0
    image: bool = False   # una imagen fija: dura end/fps cuadros (start siempre 0)
    uid: int = field(default_factory=new_uid)   # identidad del tramo: los dibujos se pegan a (uid, cuadro)
    rot: float = 0.0      # 3.0: giro en grados, sentido horario, en (-180, 180]; se aplica DESPUÉS del espejo
    flip: bool = False    # 3.0: espejo horizontal del original (antes de girar)

    @property
    def dur(self) -> float:
        return self.end - self.start

    def first_frame(self) -> int:
        return math.ceil(self.start * self.fps - 1e-4) if self.fps else 0

    def frame_count(self) -> int:
        if not self.fps:
            return 0
        # 3.3: tiempos redondeados al milisegundo: 160 cuadros pueden terminar en 5,339 s
        # (1,2 ms: el pts y la duración del último cuadro redondeados al ms suman hasta ~0,8 ms; nunca llega a un cuadro)
        return max(0, math.ceil((self.end - 0.0012) * self.fps - 1e-4) - self.first_frame())


def segment_for_file(path: str) -> Segment:
    info = probe(path)
    if info.is_image:
        raise ProbeError(_("Es una imagen: hace falta saber cuántos cuadros dura."))
    return Segment(os.path.abspath(path), 0.0, info.duration, True, info.fps)


def image_segment(path: str, frames: int, fps: float) -> Segment:
    """Una imagen fija que dura `frames` cuadros a `fps` cuadros por segundo."""
    probe(path)                                  # que se pueda leer
    fps = float(fps or 24)
    return Segment(os.path.abspath(path), 0.0, max(1, int(frames)) / fps, False, fps, True)


def fit_filter(mode: str, W: int, H: int) -> str:
    """Filtro (FFmpeg / mpv) para llevar un cuadro de cualquier tamaño a W×H sin deformar (salvo «estirar»)."""
    if mode == "estirar":
        return f"scale={W}:{H},setsar=1"
    if mode == "llenar":
        return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    if mode == "encajar_agrandando":
        box = f"{W}:{H}"
    else:                                          # encajar sin agrandar (de fábrica)
        box = f"w='min({W},iw)':h='min({H},ih)'"
    return (f"scale={box}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1")


# ---------------------------------------------------------------------------
# Girar y espejar (3.0): cada tramo tiene su propio giro (`rot`, grados horarios) y espejo (`flip`)
# ---------------------------------------------------------------------------
def norm_angle(a: float) -> float:
    """Ángulo a (-180, 180], sin ruido de decimales."""
    a = math.fmod(float(a), 360.0)
    if a <= -180.0:
        a += 360.0
    elif a > 180.0:
        a -= 360.0
    a = round(a, 6)
    return 0.0 if a == 0 else a


def quarter_turns(rot: float) -> int | None:
    """Si el giro es un múltiplo exacto de 90°: cuántos cuartos de vuelta (0..3); si no, None."""
    r = norm_angle(rot)
    q = round(r / 90.0)
    return q % 4 if abs(r - q * 90.0) < 1e-6 else None


def compose_transform(rot: float, flip: bool, op: str, arg: float = 0.0) -> tuple[float, bool]:
    """(giro, espejo) de un tramo después de una operación de PANTALLA.
    op: "girar" (arg grados horarios) · "espejo_h" (izquierda↔derecha) · "espejo_v" (arriba↔abajo) · "restablecer"."""
    if op == "girar":
        return norm_angle(rot + arg), flip
    if op == "espejo_h":
        return norm_angle(-rot), not flip
    if op == "espejo_v":
        return norm_angle(180.0 - rot), not flip
    if op == "restablecer":
        return 0.0, False
    raise ValueError(op)


def fill_scale(w: float, h: float, rot: float) -> float:
    """Cuánto agrandar la imagen para que, girada, llene el marco del mismo tamaño (sin esquinas negras)."""
    a = math.radians(norm_angle(rot))
    return abs(math.cos(a)) + max(h / w, w / h) * abs(math.sin(a))


def transform_filter(rot: float, flip: bool, corners: str = "negro") -> str:
    """Filtro de FFmpeg / mpv del giro y espejo de un tramo ('' si no hay). Con otro ángulo y esquinas «negro» la caja
    se agranda y se rellena de negro (nada se recorta); con «llenar» el marco queda del mismo tamaño y la imagen se
    agranda lo justo para que no se vean esquinas."""
    parts = []
    q = quarter_turns(rot)
    if flip and q == 2:                      # espejo + 180° = espejo vertical
        return "vflip"
    if flip:
        parts.append("hflip")
    if q == 1:
        parts.append("transpose=1")
    elif q == 2:
        parts.append("hflip,vflip")
    elif q == 3:
        parts.append("transpose=2")
    elif q is None:
        a = f"{math.radians(norm_angle(rot)):.8f}"
        if corners == "llenar":
            S = f"(abs(cos({a}))+max(ih/iw,iw/ih)*abs(sin({a})))"
            parts.append(f"scale=w='iw*{S}':h='ih*{S}',rotate={a}:ow='iw/{S}':oh='ih/{S}':c=black")
        else:
            parts.append(f"rotate={a}:ow='rotw({a})':oh='roth({a})':c=black")
    return ",".join(parts)


def _even(n: float) -> int:
    n = int(math.ceil(n - 1e-6))
    return n + n % 2


def transformed_size(w: int, h: int, rot: float, corners: str = "negro") -> tuple[int, int]:
    """Tamaño de un cuadro de w×h después de girarlo (par, como al exportar)."""
    w, h = w + w % 2, h + h % 2
    q = quarter_turns(rot)
    if q is not None:
        return (h, w) if q % 2 else (w, h)
    if corners == "llenar":
        return w, h
    a = math.radians(norm_angle(rot))
    return (_even(abs(w * math.cos(a)) + abs(h * math.sin(a))), _even(abs(w * math.sin(a)) + abs(h * math.cos(a))))


CROP_MIN = 16


def crop_values(W: int, H: int, l: int, r: int, t: int, b: int) -> tuple[int, int, int, int] | None:
    """3.6: el recorte en rango: cada lado ≥ 0 y par, y que queden al menos 16 × 16 píxeles. None si no recorta."""
    def ev(v):
        return max(0, int(v)) // 2 * 2
    l, r, t, b = ev(l), ev(r), ev(t), ev(b)
    W, H = int(W), int(H)
    while W - l - r < CROP_MIN and (l or r):
        if r >= l:
            r = max(0, r - 2)
        else:
            l = max(0, l - 2)
    while H - t - b < CROP_MIN and (t or b):
        if b >= t:
            b = max(0, b - 2)
        else:
            t = max(0, t - 2)
    return (l, r, t, b) if (l or r or t or b) else None


def crop_for_ratio(W: int, H: int, rw: int, rh: int) -> tuple[int, int, int, int]:
    """3.6: el recorte centrado más grande con la proporción rw:rh."""
    W, H = int(W), int(H)
    if W * rh > H * rw:                       # sobra ancho
        nw = int(H * rw / rh) // 2 * 2
        d = W - nw
        l = d // 2 // 2 * 2
        return (l, d - l, 0, 0)
    nh = int(W * rh / rw) // 2 * 2
    d = H - nh
    t = d // 2 // 2 * 2
    return (0, 0, t, d - t)


Mat = tuple  # (a, b, c, d, e, f): x' = a x + c y + e ; y' = b x + d y + f


def _mat_mul(m: Mat, n: Mat) -> Mat:
    """m ∘ n (primero n, después m)."""
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


def _mat_inv(m: Mat) -> Mat:
    a, b, c, d, e, f = m
    det = a * d - b * c
    ia, ib, ic, id_ = d / det, -b / det, -c / det, a / det
    return (ia, ib, ic, id_, -(ia * e + ic * f), -(ib * e + id_ * f))


def seg_matrix(src_w: int, src_h: int, rot: float, flip: bool, W: int, H: int, fit: str = "encajar",
               corners: str = "negro") -> Mat:
    """De los píxeles del original (src_w×src_h) a los de la película (W×H): espejo, giro y ajuste de tamaño."""
    sw, sh = src_w + src_w % 2, src_h + src_h % 2
    tw, th = transformed_size(sw, sh, rot, corners)
    a = math.radians(norm_angle(rot))
    ca, sa = math.cos(a), math.sin(a)
    if quarter_turns(rot) is None and corners == "llenar":
        z = fill_scale(sw, sh, rot)
        ca, sa = ca * z, sa * z
    m = (1, 0, 0, 1, -sw / 2, -sh / 2)                                  # al centro
    if flip:
        m = _mat_mul((-1, 0, 0, 1, 0, 0), m)
    m = _mat_mul((ca, sa, -sa, ca, tw / 2, th / 2), m)                  # giro horario (y hacia abajo) y centro nuevo
    if fit == "estirar":
        sx, sy = W / tw, H / th
    elif fit == "llenar":
        sx = sy = max(W / tw, H / th)
    elif fit == "encajar_agrandando":
        sx = sy = min(W / tw, H / th)
    else:
        sx = sy = min(1.0, W / tw, H / th)
    return _mat_mul((sx, 0, 0, sy, (W - tw * sx) / 2, (H - th * sy) / 2), m)


class Doc:
    """La película abierta en una ventana: tramos + historial para deshacer."""

    def __init__(self):
        self.segments: list[Segment] = []
        self.file: str | None = None        # archivo de video (si se abrió uno solo)
        self.edit_path: str | None = None   # archivo .firuedit (si se guardó como edición)
        self.firu_mkv = False               # 3.2: es un .mkv guardado por FiruPlayer (con los dibujos adentro)
        self.modified = False
        self.undo_stack: list[tuple[list[Segment], dict]] = []
        self.redo_stack: list[tuple[list[Segment], dict]] = []
        # dibujos: (uid del tramo, cuadro en el original) -> Dibujo (inmutable; ver dibujos.py). No se guardan en
        # el .firuedit: se exportan aparte. Van en el mismo historial que los cortes (un solo Ctrl+Z).
        self.drawings: dict = {}
        self.drawings_dirty = False
        self.no_ask: dict = {}              # «no volver a preguntar en esta edición» (se guarda en el .firuedit)
        self.fit: str | None = None         # qué hacer con tramos de otro tamaño (None: lo de Preferencias)
        self.corners: str | None = None     # 3.0: esquinas con ángulo libre: "negro" | "llenar" (None: sin elegir todavía)
        self.canvas: tuple[int, int] | None = None   # 3.0: tamaño fijado de la película (None: el del primer tramo, ya girado)
        self.audio_delay = 0                # 3.6: desfase del audio de este archivo, en ms (+ = el audio más tarde)
        self.crop: tuple[int, int, int, int] | None = None   # 3.6: recorte (izq., der., arriba, abajo), px de la película

    # --- básicos ---
    @property
    def empty(self) -> bool:
        return not self.segments

    @property
    def duration(self) -> float:
        return sum(s.dur for s in self.segments)

    def is_plain_file(self) -> bool:
        """¿Es exactamente un archivo entero, sin cambios?"""
        return len(self.segments) == 1 and self.segments[0].whole

    def sources(self) -> list[str]:
        return sorted({s.path for s in self.segments})

    def boundaries(self) -> list[float]:
        out, t = [], 0.0
        for s in self.segments[:-1]:
            t += s.dur
            out.append(t)
        return out

    def locate(self, t: float) -> tuple[int, float]:
        """Índice del tramo que contiene el tiempo global t y su inicio global."""
        g = 0.0
        for i, s in enumerate(self.segments):
            if t < g + s.dur - EPS or i == len(self.segments) - 1:
                return i, g
            g += s.dur
        return 0, 0.0

    def fps_at(self, t: float) -> float:
        if self.empty:
            return 0.0
        return self.segments[self.locate(t)[0]].fps

    # --- cuadros ---
    def frame_at(self, t: float) -> tuple[int, Segment, float, int]:
        """(cuadro en el original, tramo, inicio global del tramo, índice del tramo) del cuadro visible en t."""
        i, g = self.locate(max(0.0, t))
        s = self.segments[i]
        if not s.fps:
            return 0, s, g, i
        local = s.start + (t - g)
        # 3.2: + 0,6 ms: en MKV (y en los MP4 con notas) los cuadros van en milisegundos redondeados, así que un cuadro
        # puede empezar hasta 0,5 ms antes de k/cps (p. ej. el cuadro 1 de 29,97 cps en 0,033 s)
        n = math.floor((local + 0.0006) * s.fps + 1e-3)
        n = max(s.first_frame(), min(s.first_frame() + max(0, s.frame_count() - 1), n))
        return n, s, g, i

    def cut_before(self, t: float) -> float:
        """Tiempo global del corte justo antes del cuadro visible en t."""
        if self.empty:
            return 0.0
        n, s, g, _ = self.frame_at(t)
        if not s.fps:
            return t
        src = max(s.start, min(s.end, (n - 0.5) / s.fps))
        return g + (src - s.start)

    def cut_after(self, t: float) -> float:
        """Tiempo global del corte justo después del cuadro visible en t."""
        if self.empty:
            return 0.0
        n, s, g, _ = self.frame_at(t)
        if not s.fps:
            return t
        src = max(s.start, min(s.end, (n + 0.5) / s.fps))
        return g + (src - s.start)

    def global_frame(self, t: float) -> int:
        if self.empty:
            return 0
        n, s, _, i = self.frame_at(t)
        return sum(x.frame_count() for x in self.segments[:i]) + (n - s.first_frame())

    def time_of_global_frame(self, k: int) -> float:
        """Tiempo global para pararse en el cuadro global k (mpv muestra el primer cuadro con pts >= t)."""
        g = 0.0
        for s in self.segments:
            c = s.frame_count()
            if k < c and s.fps:
                n = s.first_frame() + k
                return g + max(0.0, (n - 0.25) / s.fps - s.start)
            k -= c
            g += s.dur
        return max(0.0, self.duration - 1e-3)

    def total_frames(self) -> int:
        return sum(s.frame_count() for s in self.segments)

    # --- operaciones (no modifican: devuelven listas nuevas) ---
    def slice(self, a: float, b: float) -> list[Segment]:
        out, g = [], 0.0
        for s in self.segments:
            lo, hi = max(a, g), min(b, g + s.dur)
            if hi - lo > EPS:
                ns = copy.copy(s)
                ns.start = s.start + (lo - g)
                ns.end = s.start + (hi - g)
                ns.whole = s.whole and abs(ns.start - s.start) < EPS and abs(ns.end - s.end) < EPS
                out.append(ns)
            g += s.dur
        return out

    def without(self, a: float, b: float) -> list[Segment]:
        return _merge(self.slice(0, a) + self.slice(b, self.duration + 1))

    def with_inserted(self, t: float, segs: list[Segment]) -> list[Segment]:
        return _merge(self.slice(0, t) + [copy.copy(s) for s in segs] + self.slice(t, self.duration + 1))

    # --- historial (cortes y dibujos juntos) ---
    # Cada paso guarda la lista de tramos y el diccionario de dibujos (los dibujos son inmutables: se copian
    # referencias). max_undo sale de Preferencias; además hay un tope de memoria (memory_budget) por si acaso.
    max_undo = 200
    trimmed_for_memory = False

    def _snapshot(self):
        prev = self.undo_stack[-1][1] if self.undo_stack else {}
        new_pts = sum(d.puntos() for k, d in self.drawings.items() if prev.get(k) is not d)
        size = 400 + 220 * len(self.segments) + 60 * new_pts + 80 * len(self.drawings)
        return copy.deepcopy(self.segments), dict(self.drawings), size, self.canvas, self.crop

    def _trim(self):
        limit = max(1, int(self.max_undo))
        del self.undo_stack[:-limit]
        budget = memory_budget()
        total = sum(x[2] for x in self.undo_stack) + sum(x[2] for x in self.redo_stack)
        while total > budget and len(self.undo_stack) > 1:
            total -= self.undo_stack.pop(0)[2]
            Doc.trimmed_for_memory = True

    def history_bytes(self) -> int:
        return sum(x[2] for x in self.undo_stack) + sum(x[2] for x in self.redo_stack)

    def change(self, new_segments: list[Segment]):
        self._last_note = None
        self.undo_stack.append(self._snapshot())
        self.redo_stack.clear()
        self._trim()
        before = self.full_size() if self.crop else None
        self.segments = new_segments
        self.modified = True
        if self.crop and new_segments:       # 3.6: la película cambió de tamaño (otro primer tramo): que el recorte entre
            W, H = self.full_size()
            if (W, H) != before and W and H:
                self.crop = crop_values(W, H, *self.crop)

    _last_note: object = None

    def change_drawings(self, new_drawings: dict, note_of=None):
        """Cambió un dibujo o una nota (no toca la edición: no marca la película como modificada).
        note_of: la clave, si sólo cambió el texto de su nota. Escribir una nota de corrido es UN paso de deshacer
        (no uno por cada pausa al escribir)."""
        if note_of is not None and note_of == self._last_note and self.undo_stack and not self.redo_stack:
            self.drawings = {k: d for k, d in new_drawings.items() if not d.vacio}
            self.drawings_dirty = True
            return
        self._last_note = note_of
        self.undo_stack.append(self._snapshot())
        self.redo_stack.clear()
        self._trim()
        self.drawings = {k: d for k, d in new_drawings.items() if not d.vacio}
        self.drawings_dirty = True

    def _restore(self, snap):
        self._last_note = None
        segs, drw = snap[0], snap[1]
        canvas = snap[3] if len(snap) > 3 else None
        crop = snap[4] if len(snap) > 4 else None
        if segs != self.segments or canvas != self.canvas or crop != self.crop:
            self.modified = True
        if drw != self.drawings:
            self.drawings_dirty = True
        self.segments, self.drawings, self.canvas, self.crop = segs, drw, canvas, crop

    def undo(self) -> bool:
        if not self.undo_stack:
            return False
        self.redo_stack.append(self._snapshot())
        self._restore(self.undo_stack.pop())
        return True

    def redo(self) -> bool:
        if not self.redo_stack:
            return False
        self.undo_stack.append(self._snapshot())
        self._restore(self.redo_stack.pop())
        return True

    # --- girar y espejar (3.0) ---
    def transform_preview(self, a: float, b: float, op: str, arg: float = 0.0) -> list[Segment]:
        """Los tramos como quedarían si se aplica `op` entre a y b (segundos de la película). No cambia nada."""
        mid = []
        for sg in self.slice(a, b):
            sg.rot, sg.flip = compose_transform(sg.rot, sg.flip, op, arg)
            mid.append(sg)
        return _merge(self.slice(0, a) + mid + self.slice(b, self.duration + 1))

    def transform_changes_size(self, a: float, b: float, op: str, arg: float = 0.0) -> bool:
        """¿Girar así cambia el tamaño de la película? (la película sigue al primer tramo)"""
        if self.canvas:
            return False
        segs = self.transform_preview(a, b, op, arg)
        return segs != self.segments and self.first_size(segs) != self.first_size()

    def _seg_of_key(self, segs: list[Segment], key) -> Segment | None:
        uid, n = key
        for sg in segs:
            if sg.uid == uid and sg.first_frame() <= n < sg.first_frame() + sg.frame_count():
                return sg
        return None

    def _matrix_for(self, sg: Segment, canvas: tuple[int, int], fit: str) -> Mat | None:
        try:
            i = probe(sg.path)
        except (OSError, ProbeError):
            return None
        if not (i.has_video and i.width and i.height):
            return None
        return seg_matrix(i.width, i.height, sg.rot, sg.flip, canvas[0], canvas[1], fit, self.corners or "negro")

    def _reproject(self, old_segs, old_canvas, new_segs, new_canvas, fit, old_crop=None, new_crop=None) -> dict:
        """Los dibujos acompañan a la imagen: cada trazo pasa de la película vieja al original y de ahí a la nueva.
        3.6: con recorte, los dibujos están en el cuadro recortado (se suma y se resta el borde de cada lado)."""
        l0, r0, t0, _b0 = old_crop or (0, 0, 0, 0)
        l1, r1, t1, _b1 = new_crop or (0, 0, 0, 0)
        out = {}
        for key, d in self.drawings.items():
            so, sn = self._seg_of_key(old_segs, key), self._seg_of_key(new_segs, key)
            mo = self._matrix_for(so, old_canvas, fit) if so else None
            mn = self._matrix_for(sn, new_canvas, fit) if sn else None
            if mo is None or mn is None or (mo == mn and old_canvas == new_canvas and old_crop == new_crop):
                out[key] = d
                continue
            m = _mat_mul(mn, _mat_inv(mo))
            wo, wn = float(old_canvas[0] - l0 - r0), float(new_canvas[0] - l1 - r1)

            def f(x, y, m=m, wo=wo, wn=wn):
                px, py = x * wo + l0, y * wo + t0
                return ((m[0] * px + m[2] * py + m[4] - l1) / wn, (m[1] * px + m[3] * py + m[5] - t1) / wn)

            k = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) * wo / wn
            out[key] = d.mapeado(f, k)
        return out

    def change_transform(self, a: float, b: float, op: str, arg: float = 0.0, fit: str = "encajar",
                         keep_canvas: bool = False) -> bool:
        """Girar / espejar / restablecer entre a y b. Un solo paso de deshacer (giro + dibujos + tamaño).
        keep_canvas: si el tamaño de la película cambiaría, mantener el actual (bordes negros). False si no hace nada."""
        segs = self.transform_preview(a, b, op, arg)
        if segs == self.segments:
            return False
        old_segs, old_canvas = self.segments, self.full_size()
        new_first = self.first_size(segs)
        final = old_canvas if (keep_canvas or self.canvas) else new_first
        new_crop = self.crop if final == old_canvas else None     # 3.6: si cambia el tamaño, el recorte se quita
        drawings = (self._reproject(old_segs, old_canvas, segs, final, fit, self.crop, new_crop) if self.drawings
                    else self.drawings)
        self._last_note = None
        self.undo_stack.append(self._snapshot())
        self.redo_stack.clear()
        self._trim()
        self.segments = segs
        self.canvas = final if final != new_first else None
        self.crop = new_crop
        if drawings is not self.drawings:
            self.drawings = {k: d for k, d in drawings.items() if not d.vacio}
            self.drawings_dirty = True
        self.modified = True
        return True

    # --- dibujos ---
    def key_at_frame(self, k: int) -> tuple[int, int] | None:
        """(uid del tramo, cuadro en el original) del cuadro global k."""
        for s in self.segments:
            c = s.frame_count()
            if k < c:
                return s.uid, s.first_frame() + k
            k -= c
        return None

    def frame_of_key(self, key) -> int | None:
        """Cuadro global donde se ve un dibujo, o None si ese cuadro ya no está en la película."""
        uid, n = key
        g = 0
        for s in self.segments:
            c = s.frame_count()
            if s.uid == uid and s.first_frame() <= n < s.first_frame() + c:
                return g + n - s.first_frame()
            g += c
        return None

    # 3.5: dibujos que duran varios cuadros. «imagen»: pegados a la imagen (lo borrado no se ve); «cuadros»: mantienen
    # su cantidad de cuadros en la película, contados desde el primero que quede (preferencia long_cuts).
    long_mode = "imagen"

    def drawing_intervals(self, key, d) -> list[tuple[int, int]]:
        """Cuadros globales [a, b) donde se ve el dibujo `d` guardado en `key` (uid del tramo, cuadro del original)."""
        uid, n = key
        N = max(1, int(getattr(d, "cuadros", 1) or 1))
        to_end = bool(getattr(d, "hasta_fin_clip", False))
        hi = math.inf if to_end else n + N
        out: list[tuple[int, int]] = []
        g = 0
        for s in self.segments:
            c = s.frame_count()
            if s.uid == uid and c:
                f0 = s.first_frame()
                a, b = max(n, f0), min(hi, f0 + c)
                if a < b:
                    ga, gb = g + a - f0, g + int(b) - f0
                    if out and out[-1][1] == ga:
                        out[-1] = (out[-1][0], gb)
                    else:
                        out.append((ga, gb))
            g += c
        if out and self.long_mode == "cuadros" and not to_end:
            a = out[0][0]
            return [(a, min(a + N, g))]
        return out

    def drawing_spans(self) -> list[tuple[int, int, tuple, object, list]]:
        """(inicio, fin, clave, dibujo, intervalos) de los dibujos que se ven en la película, ordenados por inicio."""
        out = []
        for key, d in self.drawings.items():
            iv = self.drawing_intervals(key, d)
            if iv:
                out.append((iv[0][0], iv[-1][1], key, d, iv))
        return sorted(out, key=lambda x: (x[0], x[2]))

    def visible_drawings(self) -> list[tuple[int, tuple, object]]:
        """(cuadro global donde empieza, clave, dibujo) de los dibujos que están en la película, ordenados."""
        return [(a, key, d) for a, _b, key, d, _iv in self.drawing_spans()]

    def drawings_at(self, k: int) -> list[tuple[tuple, object]]:
        """Los dibujos que se ven en el cuadro global k: el que empieza antes primero (el último queda encima)."""
        return [(key, d) for _a, _b, key, d, iv in self.drawing_spans() if any(a <= k < b for a, b in iv)]

    def edit_key(self, k: int):
        """3.5: la clave del dibujo que se edita en el cuadro k: el de arriba de los que se ven ahí; si no hay
        ninguno, la del cuadro (un dibujo nuevo de 1 cuadro). Dibujar sobre un dibujo largo suma a ese dibujo."""
        at = self.drawings_at(k)
        return at[-1][0] if at else self.key_at_frame(k)

    # --- tamaño de la película ---
    def seg_size(self, s: Segment) -> tuple[int, int] | None:
        """Tamaño de un tramo ya girado (par); None si no tiene imagen."""
        try:
            i = probe(s.path)
        except (OSError, ProbeError):
            return None
        if not (i.has_video and i.width and i.height):
            return None
        return transformed_size(i.width, i.height, s.rot, self.corners or "negro")

    def first_size(self, segs: list[Segment] | None = None) -> tuple[int, int]:
        """Tamaño del primer tramo con imagen, ya girado."""
        for s in (self.segments if segs is None else segs):
            z = self.seg_size(s)
            if z:
                return z
        return 0, 0

    def full_size(self) -> tuple[int, int]:
        """Tamaño de la película sin recortar: el fijado (si se eligió «mantener») o el del primer tramo, ya girado."""
        return self.canvas or self.first_size()

    def frame_size(self) -> tuple[int, int]:
        """Tamaño de la película que se ve y se exporta (3.6: ya recortada). Los dibujos van en este cuadro."""
        W, H = self.full_size()
        if self.crop and W and H:
            l, r, t, b = self.crop
            return max(2, W - l - r), max(2, H - t - b)
        return W, H

    def crop_filter(self) -> str:
        """3.6: el filtro del recorte ('' sin recorte)."""
        if not self.crop:
            return ""
        W, H = self.frame_size()
        return f"crop={W}:{H}:{self.crop[0]}:{self.crop[2]}"

    def change_crop(self, crop) -> bool:
        """3.6: recortar los bordes (un paso de deshacer). Los dibujos quedan pegados a la imagen."""
        W, H = self.full_size()
        new = crop_values(W, H, *crop) if crop else None
        if new == self.crop:
            return False
        l0, r0, t0, _b0 = self.crop or (0, 0, 0, 0)
        l1, r1, t1, _b1 = new or (0, 0, 0, 0)
        wo, wn = float(W - l0 - r0), float(W - l1 - r1)

        def f(x, y):
            return (x * wo + l0 - l1) / wn, (y * wo + t0 - t1) / wn

        self._last_note = None
        self.undo_stack.append(self._snapshot())
        self.redo_stack.clear()
        self._trim()
        if self.drawings:
            self.drawings = {k: d.mapeado(f, wo / wn) for k, d in self.drawings.items()}
            self.drawings = {k: d for k, d in self.drawings.items() if not d.vacio}
            self.drawings_dirty = True
        self.crop = new
        self.modified = True
        return True

    def mixed_sizes(self) -> bool:
        """¿Hay tramos de otro tamaño que el de la película?"""
        size = self.full_size()
        return any((z := self.seg_size(s)) is not None and z != size for s in self.segments)

    def has_transforms(self) -> bool:
        return any(s.rot or s.flip for s in self.segments)

    def transform_groups(self) -> list[tuple[float, bool]]:
        """Los giros distintos que hay, en el orden en que aparecen."""
        out: list[tuple[float, bool]] = []
        for s in self.segments:
            g = (s.rot, s.flip)
            if g not in out:
                out.append(g)
        return out

    def screen_filter(self, fit: str = "encajar") -> str:
        """El filtro de video que mpv aplica a toda la película ('' si no hace falta). Con un solo giro: giro + ajuste.
        Con giros distintos: un grafo que parte el video en una rama por giro y las junta con overlay, mostrando
        cada rama sólo en el tiempo de sus tramos (los cortes caen entre cuadros, así que no hay duda de cuál es)."""
        crop = self.crop_filter()                       # 3.6: el recorte, al final
        if not (self.has_transforms() or self.mixed_sizes()):
            return crop
        W, H = self.full_size()
        fit_f = fit_filter(fit, W, H)
        groups = self.transform_groups()
        if len(groups) <= 1:
            g = groups[0] if groups else (0.0, False)
            return ",".join(x for x in (transform_filter(*g, self.corners or "negro"), fit_f, crop) if x)
        spans: dict[int, list[tuple[float, float]]] = {}
        t = 0.0
        for s in self.segments:
            k = groups.index((s.rot, s.flip))
            if spans.get(k) and abs(spans[k][-1][1] - t) < 1e-9:
                spans[k][-1] = (spans[k][-1][0], t + s.dur)
            else:
                spans.setdefault(k, []).append((t, t + s.dur))
            t += s.dur
        n = len(groups)
        parts = ["split=%d%s" % (n, "".join(f"[s{k}]" for k in range(n)))]
        for k, (rot, flip) in enumerate(groups):
            xf = transform_filter(rot, flip, self.corners or "negro")
            parts.append(f"[s{k}]{xf + ',' if xf else ''}{fit_f}[c{k}]")
        cur = "c0"
        for k in range(1, n):
            expr = "+".join(f"gte(t,{a:.6f})*lt(t,{b:.6f})" for a, b in spans.get(k, []))
            parts.append(f"[{cur}][c{k}]overlay=0:0:enable='{expr or 0}'" + (f",{crop}" if crop and k == n - 1 else "")
                         + (f"[o{k}]" if k < n - 1 else ""))
            cur = f"o{k}"
        return ";".join(parts)

    def image_fps(self) -> float:
        return next((s.fps for s in self.segments if s.image and s.fps), 0.0)

    # --- mpv ---
    def mpv_url(self) -> str | None:
        """Lo que reproduce mpv: el archivo solo, o un EDL con los tramos. Las imágenes seguidas van juntas en una
        lista mf:// (cada una repetida tantas veces como cuadros dura), a los cps de mpv (mf-fps)."""
        if self.empty:
            return None
        if self.is_plain_file():
            return self.segments[0].path
        parts, run, n_list = [], [], 0

        def flush():
            nonlocal run, n_list
            if not run:
                return
            n_list += 1
            lst = os.path.join(temp_dir(), f"imagenes_{uniq()}.txt")
            with open(lst, "w", encoding="utf-8") as f:
                for s in run:
                    f.write((s.path + "\n") * s.frame_count())
            url = "mf://@" + lst
            dur = sum(s.frame_count() for s in run) / run[0].fps
            parts.append(f"%{len(url.encode('utf-8'))}%{url},0,{dur:.6f}")
            run = []

        for s in self.segments:
            if s.image:
                # mpv elige el decodificador por la extensión del primero de la lista: PNG y JPG van en listas aparte
                if run and (abs(run[0].fps - s.fps) > 1e-6 or
                            Path(run[0].path).suffix.lower().replace("jpeg", "jpg")
                            != Path(s.path).suffix.lower().replace("jpeg", "jpg")):
                    flush()
                run.append(s)
                continue
            flush()
            p = s.path
            parts.append(f"%{len(p.encode('utf-8'))}%{p},{s.start:.6f},{s.dur:.6f}")
        flush()
        return "edl://" + ";".join(parts)

    # --- archivos que cambiaron en disco ---
    def refresh_source(self, path: str) -> bool:
        """El archivo cambió (p. ej. se volvió a renderizar): actualizar largos. True si algo cambió."""
        try:
            info = probe(path)
        except (OSError, ProbeError):
            return False
        changed = False
        for s in self.segments:
            if s.path != path or s.image:
                continue
            s.fps = info.fps or s.fps
            if s.whole and abs(s.end - info.duration) > EPS:
                s.end, changed = info.duration, True
            elif s.end > info.duration + EPS:
                s.end, changed = info.duration, True
        before = len(self.segments)
        self.segments = [s for s in self.segments if s.dur > EPS]
        return changed or before != len(self.segments)

    # --- guardar / abrir ediciones ---
    def save_edit(self, path: str):
        base = Path(path).resolve().parent
        giros = self.has_transforms() or self.canvas
        data = {"app": "Firu Player", "version": 3 if giros else 2, "segments": []}
        if self.canvas:
            data["lienzo"] = list(self.canvas)
        if self.corners:
            data["esquinas"] = self.corners
        if self.no_ask:
            data["no_preguntar"] = self.no_ask
        if self.fit:
            data["tamaño"] = self.fit
        if self.audio_delay:
            data["desfase_audio"] = int(self.audio_delay)        # 3.6
        if self.crop:
            data["recorte"] = list(self.crop)                    # 3.6: izquierda, derecha, arriba, abajo (px)
        for s in self.segments:
            d = asdict(s)
            d.pop("uid", None)
            if not s.rot:
                d.pop("rot", None)
            if not s.flip:
                d.pop("flip", None)
            try:
                d["rel"] = os.path.relpath(s.path, base)
            except ValueError:          # otra unidad en Windows
                d["rel"] = None
            data["segments"].append(d)
        # 3.2: los dibujos y las notas van en la edición, pegados a su tramo (número de tramo, cuadro del original)
        # (un tramo partido en dos por un corte conserva su uid: por eso se guarda el uid de cada tramo como «id»)
        import dibujos as DB
        ids = {s.uid for s in self.segments}
        dib = [dict(id=int(k[0]), n=int(k[1]), **DB.dibujo_to_json(d))
               for k, d in self.drawings.items() if k[0] in ids and not d.vacio]
        if dib:
            for seg_d, sg in zip(data["segments"], self.segments):
                seg_d["id"] = sg.uid
            data["dibujos"] = dib
            data["version"] = 4
            if any("cuadros" in j or "hasta_fin_clip" in j for j in dib):
                data["version"] = 5          # 3.5: dibujos que duran más de un cuadro
        if self.crop:
            data["version"] = 6              # 3.6: con recorte (una versión vieja mostraría los dibujos corridos)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        self.edit_path = os.path.abspath(path)
        self.modified = False
        self.drawings_dirty = False

    @classmethod
    def load_edit(cls, path: str) -> tuple["Doc", list[str]]:
        data = json.loads(Path(path).read_text("utf-8"))
        if int(data.get("version", 1) or 1) > 6:
            raise ProbeError(_("Esta edición es de una versión más nueva de FiruPlayer."))
        base = Path(path).resolve().parent
        doc, missing = cls(), []
        by_id: dict[int, int] = {}          # «id» guardado -> uid nuevo (los pedazos del mismo tramo comparten uid)
        for d in data.get("segments", []):
            p = d.get("path", "")
            if not os.path.isfile(p) and d.get("rel"):
                alt = os.path.normpath(base / d["rel"])
                if os.path.isfile(alt):
                    p = alt
            if not os.path.isfile(p):
                missing.append(d.get("path", "?"))
                continue
            s = Segment(p, float(d["start"]), float(d["end"]), bool(d.get("whole")), float(d.get("fps", 0)),
                        bool(d.get("image", False)), rot=norm_angle(d.get("rot", 0.0) or 0.0),
                        flip=bool(d.get("flip", False)))
            if "id" in d:
                sid = int(d["id"])
                if sid in by_id:
                    s.uid = by_id[sid]
                else:
                    by_id[sid] = s.uid
            doc.segments.append(s)
        doc.corners = data.get("esquinas") if data.get("esquinas") in ("negro", "llenar") else None
        lz = data.get("lienzo")
        if isinstance(lz, list) and len(lz) == 2 and all(isinstance(v, int) and v > 0 for v in lz):
            doc.canvas = (lz[0], lz[1])
        na = data.get("no_preguntar")
        doc.no_ask = dict(na) if isinstance(na, dict) else {}
        fit = data.get("tamaño")
        doc.fit = fit if fit in FIT_MODES else None
        try:                                # 3.6: desfase del audio (ms)
            doc.audio_delay = max(-5000, min(5000, int(data.get("desfase_audio", 0) or 0)))
        except (TypeError, ValueError):
            doc.audio_delay = 0
        for p in doc.sources():
            doc.refresh_source(p)    # releer: si los originales cambiaron, la edición se actualiza
        rc = data.get("recorte")     # 3.6
        if isinstance(rc, list) and len(rc) == 4 and all(isinstance(v, int) and v >= 0 for v in rc) and doc.segments:
            W, H = doc.full_size()
            doc.crop = crop_values(W, H, *rc) if W and H else None
        if data.get("dibujos"):     # 3.2
            import dibujos as DB
            for j in data["dibujos"]:
                try:
                    uid = by_id.get(int(j["id"]))
                    if uid is not None:
                        d = DB.dibujo_from_json(j)
                        if not d.vacio:
                            doc.drawings[(uid, int(j["n"]))] = d
                except (KeyError, ValueError, TypeError):
                    continue
        doc.edit_path = os.path.abspath(path)
        doc.modified = False
        doc.drawings_dirty = False
        return doc, missing


_BUDGET: list[int] = []


def memory_budget() -> int:
    """Tope de memoria para el historial de deshacer: 10 % de la RAM, sin pasar de 256 MB."""
    if _BUDGET:
        return _BUDGET[0]
    ram = 4 << 30
    try:
        if sys.platform == "win32":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                ram = int(m.ullTotalPhys)
        else:
            ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (OSError, ValueError, AttributeError):
        pass
    _BUDGET.append(min(256 << 20, ram // 10))
    return _BUDGET[0]


def _merge(segs: list[Segment]) -> list[Segment]:
    """Unir tramos contiguos del mismo archivo (después de borrar y volver a pegar, etc.)."""
    out: list[Segment] = []
    for s in segs:
        if s.fps and s.frame_count() == 0:      # restito de menos de un cuadro (al cortar justo al final)
            continue
        if (out and out[-1].path == s.path and out[-1].uid == s.uid and abs(out[-1].end - s.start) < EPS
                and not s.image and out[-1].rot == s.rot and out[-1].flip == s.flip):
            out[-1] = copy.copy(out[-1])
            out[-1].end = s.end
        else:
            out.append(copy.copy(s))
    for s in out:
        if s.image:
            s.whole = False
            continue
        try:
            full = probe(s.path).duration
            s.whole = abs(s.start) < EPS and abs(s.end - full) < EPS
        except (OSError, ProbeError):
            pass
    return out


# ---------------------------------------------------------------------------
# Exportar con FFmpeg
# ---------------------------------------------------------------------------
SHORT = {"whatsapp": "WhatsApp", "instagram": "Instagram", "h264": "H.264", "prores": "ProRes"}
PRESETS = {
    "whatsapp": ("Para WhatsApp (lo deja listo para mandar)", ".mp4"),
    "instagram": ("Para Instagram", ".mp4"),
    "h264": ("H.264 alta calidad", ".mp4"),
    "prores": ("ProRes 422 HQ (para seguir editando)", ".mov"),
}


def preset_for_overwrite(path: str) -> str | None:
    ext = Path(path).suffix.lower()
    if ext == ".mov":
        try:
            if probe(path).vcodec.startswith("prores"):
                return "prores"
        except (OSError, ProbeError):
            pass
        return "h264"
    if ext in (".mp4", ".m4v", ".mkv"):
        return "h264"
    return None


def export_args(doc: Doc, preset: str, out: str, fit: str = "encajar", overlay: dict | None = None,
                sound: dict | None = None) -> list[str]:
    """Exportar con uno de los atajos (WhatsApp, Instagram, H.264, ProRes)."""
    from formatos import PRESET_OPTS
    return export_args_opts(doc, PRESET_OPTS[preset], out, fit, overlay, sound)


def sequence_pattern(out: str) -> str:
    """Para secuencias de imágenes: «plano.png» -> «plano_00001.png», «plano_00002.png», …"""
    p = Path(out)
    return str(p.with_name(f"{p.stem}_%05d{p.suffix}"))


def _ffconcat_path(p: str) -> str:
    return p.replace("\\", "/").replace("'", "'\\''")


def export_inputs(doc: Doc, fps: Fraction) -> list[tuple[list[str], int, MediaInfo, list[Segment]]]:
    """Entradas de FFmpeg: una por tramo de video, y una por cada grupo de imágenes seguidas del mismo tamaño y
    tipo (con el «concat demuxer»: así una secuencia de 500 imágenes es una sola entrada).
    Devuelve (argumentos de la entrada, cuadros que tiene que dar, info, tramos)."""
    out = []
    run: list[Segment] = []
    run_key = None

    def flush():
        nonlocal run, run_key
        if not run:
            return
        lst = os.path.join(temp_dir(), f"exportar_{uniq()}.ffconcat")
        with open(lst, "w", encoding="utf-8") as f:
            f.write("ffconcat version 1.0\n")
            for sg in run:
                f.write(f"file '{_ffconcat_path(sg.path)}'\nduration {sg.frame_count() / float(fps):.9f}\n")
            f.write(f"file '{_ffconcat_path(run[-1].path)}'\n")
        n = sum(sg.frame_count() for sg in run)
        out.append((["-f", "concat", "-safe", "0", "-i", lst], n, probe(run[0].path), list(run)))
        run, run_key = [], None

    for sg in doc.segments:
        info = probe(sg.path)
        if sg.image:
            k = (info.width, info.height, info.pix_fmt, sg.rot, sg.flip)
            if run and k != run_key:
                flush()
            run.append(sg)
            run_key = k
            continue
        flush()
        n = max(1, round(sg.frame_count() / sg.fps * float(fps))) if sg.fps else max(1, round(sg.dur * float(fps)))
        out.append((["-ss", f"{sg.start:.6f}", "-t", f"{sg.dur:.6f}", "-i", sg.path], n, info, [sg]))
    flush()
    return out


def output_frame_map(doc: Doc, fps: Fraction) -> dict[int, int]:
    """Cuadro global de la película -> cuadro del video exportado (los tramos con otros cps se convierten a los cps
    de la película, así que el número puede cambiar)."""
    out: dict[int, int] = {}
    base, g = 0, 0
    for _iargs, n, _info, segs in export_inputs(doc, fps):
        j = 0
        for sg in segs:
            c = sg.frame_count()
            for i in range(c):
                if sg.image or not sg.fps:
                    K = base + j + i
                else:            # como el filtro fps de FFmpeg: al más cercano, las mitades para arriba
                    src = Fraction(sg.fps).limit_denominator(1001)
                    K = base + math.floor(Fraction(j + i) * Fraction(fps) / src + Fraction(1, 2))
                out[g + i] = min(base + n - 1, K)
            g += c
            j += c
        base += n
    return out


def out_lens(lens: dict, kmap: dict) -> dict:
    """3.5: {cuadro global: largo} -> {cuadro del video exportado: largo en cuadros exportados}."""
    out = {}
    for k, n in lens.items():
        if k in kmap:
            last = min(k + max(1, int(n)) - 1, len(kmap) - 1)
            out[kmap[k]] = max(1, kmap.get(last, kmap[k]) + 1 - kmap[k])
    return out


def movie_fps(doc: Doc) -> Fraction:
    """Los cps del video exportado (los mismos que usa export_args_opts)."""
    for s in doc.segments:
        try:
            i = probe(s.path)
        except (OSError, ProbeError):
            continue
        if i.has_video:
            if i.fps:
                return Fraction(i.fps_str)
            return Fraction(s.fps or 24).limit_denominator(1001)
    return Fraction(24)


def frame_ms(K: int, fps: Fraction) -> int:
    """Milisegundo en el que cae el cuadro K. Es el mismo redondeo que hace FFmpeg al guardar el video con tiempos
    en milisegundos (MKV siempre; MP4/MOV con notas, ver export_args_opts): así el subtítulo empieza justo en su
    cuadro y se ve en ese cuadro en mpv, VLC y el resto (3.2; antes se redondeaba hacia abajo y VLC la mostraba
    un cuadro antes)."""
    x = Fraction(K * 1000) / Fraction(fps)
    return int(math.floor(x + Fraction(1, 2)))


def srt_ms(ms: int) -> str:
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


NOTE_FRAMES = [1]       # 3.3: cuántos cuadros dura cada nota como subtítulo (preferencia note_frames; de fábrica 1)


def note_end(K: int, keys: list, n: int, total: int | None, length: int = 1) -> int:
    """Cuadro en el que termina la nota que empieza en K: K + lo más largo entre n (el mínimo) y length (lo que dura
    su dibujo, 3.5), sin pisar la nota siguiente ni pasar el final."""
    end = K + max(1, int(n), int(length or 1))
    later = [k for k in keys if k > K]
    if later:
        end = min(end, later[0])
    if total:
        end = min(end, max(K + 1, total))
    return end


def srt_text(notes: dict, fps: Fraction, offset_ms: int = 0, total: int | None = None,
             frames: int | None = None, lens: dict | None = None) -> str:
    """Notas {cuadro: texto} como .srt: cada nota dura al menos `frames` cuadros (de fábrica 1, NOTE_FRAMES) y, 3.5,
    lo que dura su dibujo (lens: {cuadro: cuadros}). offset_ms: dónde empieza el video (copias); total: cuadros del
    video (la última nota no pasa el final)."""
    n = frames or NOTE_FRAMES[0]
    keys = sorted(notes)
    lens = lens or {}
    out = []
    for i, K in enumerate(keys, 1):
        e = note_end(K, keys, n, total, lens.get(K, 1))
        out.append(f"{i}\n{srt_ms(frame_ms(K, fps) + offset_ms)} --> {srt_ms(frame_ms(e, fps) + offset_ms)}\n{notes[K]}\n")
    return "\n".join(out)


FIRU_ATTACH = "firuplayer.firudibujos"      # 3.2: nombre del adjunto con los dibujos y notas dentro de un .mkv


def attach_args(path: str) -> list[str]:
    return ["-attach", path, "-metadata:s:t:0", "mimetype=application/json",
            "-metadata:s:t:0", f"filename={FIRU_ATTACH}"]


def read_firu_attachment(path: str) -> str | None:
    """Si el .mkv lo guardó FiruPlayer, sacar el adjunto con los dibujos a un archivo temporal y devolver su ruta."""
    if not path.lower().endswith(".mkv"):
        return None
    ffprobe, ffmpeg = find_tool("ffprobe"), find_tool("ffmpeg")
    if not ffprobe or not ffmpeg:
        return None
    try:
        r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "t", "-show_entries",
                            "stream=index:stream_tags=filename", "-of", "json", path],
                           capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        streams = json.loads(r.stdout or "{}").get("streams", [])
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    n = next((i for i, st in enumerate(streams) if (st.get("tags") or {}).get("filename") == FIRU_ATTACH), None)
    if n is None:
        return None
    out = os.path.join(temp_dir(), f"adjunto_{abs(hash(path))}.firudibujos")
    try:
        if os.path.exists(out):
            os.remove(out)
        subprocess.run([ffmpeg, "-v", "error", "-y", f"-dump_attachment:t:{n}", out, "-i", path, "-t", "0",
                        "-f", "null", "-"], capture_output=True, timeout=60, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return None
    return out if os.path.isfile(out) else None


def video_start_ms(path: str) -> int:
    """Tiempo (ms) del primer cuadro de video de un archivo (0 casi siempre; algunos MOV de celular, .ts…)."""
    ffprobe = find_tool("ffprobe")
    if not ffprobe:
        return 0
    try:
        r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=start_time",
                            "-of", "csv=p=0", path], capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        return max(0, int(round(float(r.stdout.strip().split()[0]) * 1000)))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return 0


_FIRU_MKV: dict = {}


def is_firu_mkv(path: str) -> bool:
    """¿Es un .mkv guardado por FiruPlayer (con los dibujos adentro)? Se mira una vez por archivo y fecha."""
    if not path or not path.lower().endswith(".mkv"):
        return False
    try:
        key = (os.path.normcase(os.path.abspath(path)), os.path.getmtime(path))
    except OSError:
        return False
    if key not in _FIRU_MKV:
        ffprobe = find_tool("ffprobe")
        ok = False
        if ffprobe:
            try:
                r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "t", "-show_entries",
                                    "stream_tags=filename", "-of", "csv=p=0", path],
                                   capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
                ok = FIRU_ATTACH in r.stdout
            except (OSError, subprocess.SubprocessError):
                ok = False
        _FIRU_MKV[key] = ok
    return _FIRU_MKV[key]


def plain_movie(doc: Doc) -> bool:
    """¿La película es un solo video entero, sin cortes, giros ni lienzo? Entonces se guarda en .mkv copiando el
    video tal cual (sin recomprimir) y no hace falta preguntar el formato (3.2)."""
    if len(doc.segments) != 1 or doc.canvas or doc.audio_delay or getattr(doc, "crop", None):
        return False                     # 3.6: con desfase o recorte hay que volver a comprimir
    s = doc.segments[0]
    return bool(s.whole and not s.image and not s.rot and not s.flip)


MKV_EDIT_OPTS = dict(container="mkv", vcodec="h264", quality="max", crf=12, size="orig", fps="orig", acodec="flac")


def mkv_copy_args(doc: Doc, out: str, notes: dict, attach: str | None, lens: dict | None = None) -> list[str]:
    """Guardar un video sin edición como .mkv sin recomprimir: video y audio copiados, notas como subtítulo (un cuadro
    cada una, en el milisegundo de su cuadro), un capítulo por dibujo y los dibujos adjuntos."""
    s = doc.segments[0]
    info = probe(s.path)
    fps = Fraction(info.fps_str) if info.fps else Fraction(24)
    off = video_start_ms(s.path)          # los cuadros copiados conservan su tiempo: notas y capítulos van corridos igual
    args = ["-hide_banner", "-y", "-i", s.path]
    sub_idx = None
    if notes:
        srt = os.path.join(temp_dir(), f"notas_{uniq()}.srt")
        with open(srt, "w", encoding="utf-8") as f:
            f.write(srt_text(notes, fps, off, total=doc.total_frames(), lens=lens))
        args += ["-i", srt]
        sub_idx = 1
    marks = sorted((k, None) for k in (attach_frames(attach) if attach else []))
    chap_idx = _chapters_input(args, marks, notes, doc.total_frames(), fps, off) if marks else None
    args += ["-map", "0:v:0"]
    if info.has_audio:
        args += ["-map", "0:a?"]
    args += ["-c", "copy"]
    if sub_idx is not None:
        args += ["-map", f"{sub_idx}:s", "-c:s", "srt"]
    args += ["-map_chapters", str(chap_idx) if chap_idx is not None else "-1"]   # no copiar capítulos viejos
    if attach:
        args += attach_args(attach)
    # con B-frames el MKV corre el video unos ms si no se desactiva: el cuadro 0 tiene que quedar en 0
    args += ["-avoid_negative_ts", "disabled", "-progress", "pipe:1", "-nostats", out]
    return args


def attach_frames(path: str) -> list[int]:
    try:
        data = json.loads(Path(path).read_text("utf-8"))
        return sorted({int(j["cuadro"]) for j in data.get("dibujos", [])})
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _chapters_input(args: list, marks: list, notes: dict, total: int, fps: Fraction, offset_ms: int = 0) -> int:
    """Marcas de capítulo: una por dibujo (con la nota como nombre), para saltar en cualquier reproductor. Agrega la
    entrada a args y devuelve su número."""
    idx = sum(1 for a in args if a == "-i")
    meta = os.path.join(temp_dir(), f"capitulos_{uniq()}.txt")
    with open(meta, "w", encoding="utf-8") as f:
        f.write(";FFMETADATA1\n")
        # MP4 pone el primer capítulo en 0 y los hace seguidos: va uno de «inicio» y cada dibujo dura
        # hasta el siguiente (al saltar al capítulo, se cae justo en el cuadro dibujado)
        chaps = ([(0, "▶")] if marks and marks[0][0] > 0 else [])
        chaps += [(K, (notes.get(K) or f"#{i}").replace("\n", " ")[:120]) for i, (K, _p) in enumerate(marks, 1)]
        for i, (K, title) in enumerate(chaps):
            end = chaps[i + 1][0] if i + 1 < len(chaps) else total
            title = "".join("\\" + ch if ch in "=;#\\" else ch for ch in title)
            f.write(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={frame_ms(K, fps) + (offset_ms if K else 0)}\n"
                    f"END={frame_ms(end, fps) + offset_ms}\ntitle={title}\n")
    args += ["-i", meta]
    return idx


def export_args_opts(doc: Doc, opts: dict, out: str, fit: str = "encajar", overlay: dict | None = None,
                     sound: dict | None = None) -> list[str]:
    """Argumentos de FFmpeg para exportar la película con cualquier formato (ver formatos.py).
    fit: qué hacer con los tramos de otro tamaño (ver fit_filter).
    overlay: dibujos pegados encima (2.0): {"pngs": {cuadro global: png W×H}, "blank": png transparente W×H,
    "notes": {cuadro global: texto}, "notes_mode": "no" | "subtitulos" | "archivo"}. 3.5: "lens": {cuadro global:
    cuántos cuadros se ve ese png} (sin "lens", un cuadro), "starts": cuadros donde empieza cada dibujo (capítulos),
    "note_lens": {cuadro global de la nota: cuadros que dura su dibujo}.
    3.2: "burn": False no pega los dibujos (guardar .mkv); "attach": ruta del .firudibujos que va adentro del .mkv.
    3.6: sound = {"volume": %, "eq": filtros, "delay": ms} (ver sonido.audio_filters); el largo no cambia."""
    from formatos import VCODECS, audio_args, size_filter, video_args

    c = opts["container"]
    audio_only = c == "audio"
    segs = doc.segments
    infos = [probe(s.path) for s in segs]
    first = next((i for i in infos if i.has_video), None)
    any_audio = any(i.has_audio for i in infos)
    if audio_only and not any_audio:
        raise ProbeError(_("Este video no tiene audio."))
    if not audio_only and first is None:
        raise ProbeError(_("No hay video para exportar."))
    if first is not None:
        seg0 = segs[infos.index(first)]
        W, H = doc.canvas or transformed_size(first.width, first.height, seg0.rot, doc.corners or "negro")
        if first.fps:
            fps = Fraction(first.fps_str)
        else:                                       # la película empieza con una imagen: sus cps
            fps = Fraction(segs[infos.index(first)].fps or 24).limit_denominator(1001)
    else:
        W, H, fps = 2, 2, Fraction(24)
    want_audio = any_audio and (audio_only or (c not in ("gif", "seq") and opts.get("acodec", "none") != "none"))
    fit_f = fit_filter(fit if fit in FIT_MODES else "encajar", W, H)

    args = ["-hide_banner", "-y"]
    chains, labels = [], []
    inputs = export_inputs(doc, fps)
    for k, (iargs, n, info, _segs) in enumerate(inputs):
        args += iargs
        d = n / float(fps)
        lab = ""
        if not audio_only:
            if info.has_video:
                xf = transform_filter(_segs[0].rot, _segs[0].flip, doc.corners or "negro")
                chains.append(
                    f"[{k}:v:0]setpts=PTS-STARTPTS,{xf + ',' if xf else ''}{fit_f},fps={fps},"
                    f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={n},setpts=PTS-STARTPTS[v{k}]")
            else:
                chains.append(f"color=c=black:s={W}x{H}:r={fps},trim=end_frame={n},setsar=1[v{k}]")
            lab += f"[v{k}]"
        if want_audio:
            if info.has_audio:
                chains.append(f"[{k}:a:0]asetpts=PTS-STARTPTS,aresample=48000,"
                              f"aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=duration={d:.6f}[a{k}]")
            else:
                chains.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.6f}[a{k}]")
            lab += f"[a{k}]"
        labels.append(lab)
    nv, na = (0 if audio_only else 1), (1 if want_audio else 0)
    chains.append("".join(labels) + f"concat=n={len(inputs)}:v={nv}:a={na}"
                  + ("[vc]" if nv else "") + ("[ac]" if na else ""))
    asrc = "[ac]"
    if want_audio:                           # 3.6: desfase, ecualizador y volumen; el largo queda igual
        from sonido import audio_filters
        af = audio_filters(sound)
        if af:
            total_s = sum(x[1] for x in inputs) / float(fps)
            chains.append("[ac]" + ",".join(af) + f",apad,atrim=duration={total_s:.6f}[as]")
            asrc = "[as]"
    vsrc = "[vc]"
    if doc.crop and not audio_only and first is not None:      # 3.6: el recorte, antes de pegar los dibujos
        chains.append(f"[vc]{doc.crop_filter()}[vcc]")
        vsrc = "[vcc]"
    sub_idx = chap_idx = None
    if overlay and overlay.get("pngs") and not audio_only:
        kmap = output_frame_map(doc, fps)
        total = sum(x[1] for x in inputs)
        if overlay.get("out"):               # 3.5: los cuadros ya vienen en cuadros del video exportado
            kmap = {k: k for k in range(total)}
        lens = overlay.get("lens") or {}
        shown = []                           # (desde, hasta) en cuadros del video exportado, png (3.5: con su largo)
        for k, p in overlay["pngs"].items():
            if k in kmap:
                last = min(k + max(1, int(lens.get(k, 1))) - 1, len(kmap) - 1)
                K1 = kmap.get(last, kmap[k]) + 1
                shown.append((kmap[k], max(K1, kmap[k] + 1), p))
        shown.sort(key=lambda x: (x[0], x[1]))
        starts = overlay.get("starts")
        marks = sorted({kmap[k]: None for k in (starts if starts is not None else overlay["pngs"]) if k in kmap}.items())
        oi = len(inputs)
        nxt = oi
        if overlay.get("burn", True):        # 3.2: al guardar un .mkv los dibujos NO se pegan (van como datos)
            lst = os.path.join(temp_dir(), f"dibujos_{uniq()}.ffconcat")
            blank = _ffconcat_path(overlay["blank"])
            # «option framerate»: sin eso FFmpeg redondea los tiempos de los PNG a una grilla de 25 cps y, con 29,97 /
            # 30 / 60 cps, los dibujos caen en otro cuadro, se repiten o faltan (beta 2: arreglo)
            fps_opt = f"option framerate {fps.numerator}/{fps.denominator}\n"

            def entry(path: str, cuadros: int | None = None) -> str:
                t = f"file '{path}'\n{fps_opt}"
                return t + (f"duration {cuadros * fps.denominator / fps.numerator:.9f}\n" if cuadros else "")

            with open(lst, "w", encoding="utf-8") as f:
                f.write("ffconcat version 1.0\n")
                cur = 0
                for K0, K1, png in shown:
                    K0, K1 = max(K0, cur), min(K1, total)      # otros cps: dos pedazos en el mismo cuadro, gana el 1.º
                    if K0 >= K1:
                        continue
                    if K0 > cur:
                        f.write(entry(blank, K0 - cur))
                    f.write(entry(_ffconcat_path(png), K1 - K0))
                    cur = K1
                if cur < total:
                    f.write(entry(blank, total - cur))
                f.write(entry(blank))
            args += ["-f", "concat", "-safe", "0", "-i", lst]
            chains.append(f"[{oi}:v:0]fps={fps},format=rgba,setpts=PTS-STARTPTS,trim=end_frame={total}[ovr]")
            chains.append(f"{vsrc}[ovr]overlay=0:0:eof_action=pass:format=auto,setsar=1[vd]")
            vsrc = "[vd]"
            nxt = oi + 1
        notes = {kmap[k]: t.strip() for k, t in (overlay.get("notes") or {}).items() if k in kmap and t.strip()}
        note_lens = (dict(overlay.get("note_lens") or {}) if overlay.get("out")
                     else out_lens(overlay.get("note_lens") or {}, kmap))
        if c in ("mp4", "mov", "mkv"):
            if notes and overlay.get("notes_mode") == "subtitulos":
                srt = os.path.join(temp_dir(), f"notas_{uniq()}.srt")
                with open(srt, "w", encoding="utf-8") as f:
                    f.write(srt_text(notes, fps, total=total, lens=note_lens))
                args += ["-i", srt]
                sub_idx, nxt = nxt, nxt + 1
            chap_idx = _chapters_input(args, marks, notes, total, fps)

    venc, pix = ([], None)
    if not audio_only:
        v = opts.get("vcodec")
        venc, pix = video_args(opts)
        spec = VCODECS.get(v, {})
        even = c == "gif" or pix in ("yuv420p", "yuv422p", "yuv422p10le", "yuvj422p", "uyvy422") or spec.get("even")
        filters = []
        if opts.get("fps", "orig") != "orig":
            filters.append(f"fps={opts['fps']}")
        sz = size_filter(opts, even=bool(even), mult4=bool(spec.get("mult4")))
        if sz:
            filters.append(sz)
        if c == "gif":
            pre = ",".join(filters) + "," if filters else ""
            chains.append(f"{vsrc}{pre}split[g1][g2];[g1]palettegen=stats_mode=diff[gp];"
                          f"[g2][gp]paletteuse=dither=bayer:bayer_scale=4[vout]")
        else:
            if pix:
                filters.append(f"format={pix}")
            chains.append(f"{vsrc}{','.join(filters) or 'null'}[vout]")
    graph = ";".join(chains)
    if len(graph) > 6000:              # Windows corta la línea de comandos a ~32.000 letras: va en un archivo
        gf = os.path.join(temp_dir(), f"filtros_{uniq()}.txt")
        with open(gf, "w", encoding="utf-8") as f:
            f.write(graph)
        args += ["-filter_complex_script", gf]
    else:
        args += ["-filter_complex", graph]
    if not audio_only:
        args += ["-map", "[vout]"] + venc
    if want_audio:
        args += ["-map", asrc] + audio_args(opts)
    if sub_idx is not None:
        args += ["-map", f"{sub_idx}:s", "-c:s", "srt" if c == "mkv" else "mov_text"]
    if chap_idx is not None:
        args += ["-map_chapters", str(chap_idx)]
    ms_notes = bool(overlay and overlay.get("notes") and overlay.get("notes_mode") in ("srt", "txt_srt", "archivo"))
    if (sub_idx is not None or ms_notes) and c in ("mp4", "mov") and not audio_only:
        # 3.2: video en milisegundos, igual que el subtítulo, para que la nota caiga justo en su cuadro (ver frame_ms)
        args += ["-video_track_timescale", "1000"]
    if overlay and overlay.get("attach") and c == "mkv":
        args += attach_args(overlay["attach"])

    target = out
    if c in ("mp4", "mov"):
        args += ["-movflags", "+faststart"]
    elif c == "mxf":
        args += ["-f", "mxf"]
    elif c == "mpg":
        args += ["-f", "vob"]
    elif c == "gif":
        args += ["-loop", "0"]
    elif c == "seq":
        args += ["-f", "image2", "-start_number", "1"]
        target = sequence_pattern(out)
    args += ["-progress", "pipe:1", "-nostats", target]
    return args
