"""FiruPlayer (antes GabyPlayer) — reproductor y editor liviano estilo QuickTime.

Menús, pantalla de inicio, marcar entrada/salida (I/O), cortar/copiar/pegar, borrar cuadro, recortar a la
selección, sumar videos arrastrándolos (se insertan después del cuadro actual), deshacer/rehacer, guardar encima o
como "edición" (que relee los originales si cambian), exportar, scrubbing con imagen y audio por cuadro.
1.1 beta: ventana sin marco con controles flotantes (como QuickTime X), barra de abajo en un renglón, volumen,
timecode corto / número de cuadro, atajos editables.
"""
from __future__ import annotations

import copy
import glob
import json
import locale
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

APP_VERSION = "3.7 beta"


def build_info() -> str:
    """Fecha y hora de compilación: la escribe el armado del instalador en version_build.py. Corriendo desde el
    código, la de firuplayer.py."""
    try:
        from version_build import BUILD
        return BUILD
    except ImportError:
        pass
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(__file__)))
    except OSError:
        return "?"


def build_when() -> str:
    """«Compilado el 28/11/2026 a las 00:34 (hora de Argentina)». El armado escribe la zona en version_build.py
    (BUILD_TZ); si no la dice, o se corre desde el código, no se afirma ninguna zona."""
    b = build_info()
    try:
        import version_build as vb
        tz = getattr(vb, "BUILD_TZ", "America/Argentina/Buenos_Aires")   # los armados viejos eran de Argentina
    except ImportError:
        tz = ""
    zone = _(" (hora de Argentina)") if tz == "America/Argentina/Buenos_Aires" else ""
    try:
        d, h = b.split(" ")
        y, mo, da = d.split("-")
        return tr("Compilado el {date} a las {time}", date=f"{da}/{mo}/{y}", time=h) + zone
    except ValueError:
        return tr("Compilado: {a0}", a0=b) + zone

# --- Encontrar libmpv / ffmpeg al lado del programa (Windows / PyInstaller) ---
APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
EXE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else APP_DIR
for d in (APP_DIR, EXE_DIR, APP_DIR / "bin", EXE_DIR / "bin"):
    if d.is_dir():
        os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
        if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(str(d))
            except OSError:
                pass

from PySide6.QtCore import (QByteArray, QEvent, QFileSystemWatcher, QKeyCombination, QObject, QPoint, QPointF, QRect, QRectF, QSize,
                            QStandardPaths, Qt, QTimer, QUrl, Signal)
from PySide6.QtGui import (QAction, QActionGroup, QColor, QCursor, QDesktopServices, QIcon, QImage, QKeySequence, QOpenGLContext,
                           QPainter, QPainterPath, QPixmap, QPolygonF)
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import (QAbstractItemView, QAbstractSpinBox, QApplication, QLineEdit, QProxyStyle, QStyle, QButtonGroup, QCheckBox, QDialog, QDoubleSpinBox, QSpinBox,
                               QFileDialog, QComboBox, QFormLayout, QFrame, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                               QMainWindow, QMenuBar, QRadioButton, QMenu, QMessageBox, QProgressDialog, QPushButton,
                               QScrollArea, QSizePolicy, QSlider, QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser,
                               QToolBar, QToolButton, QVBoxLayout, QWidget)

import mpv  # python-mpv

from idioma import _, tr
import idioma
import diagnostico
from diagnostico import trace

import tema
import whatsapp as WA
import formatos as F
from iconos import icon
from miniaturas import HOVER, PREFETCH, THUMB_W, ThumbnailWorker
import dibujos as DB
from dibujos import Dibujo
import sonido  # noqa: E402  (3.6)
from sonido import VolumeSlider, eq_clean, eq_filter, mpv_af  # noqa: E402
from dibujo_vista import COLORS, DrawLayer, DrawWarnBar, NotesPanel, ToolPalette, render_image, render_stack
from edicion import crop_values  # noqa: E402  (3.6)
from edicion import (EDIT_EXT, EDIT_EXTS, EPS, FIT_MODES, IMAGE_EXTS, PRESETS, SHORT, export_args_opts, sequence_pattern, Doc,
                     ProbeError, Segment, cleanup_temp, compose_transform, export_args, find_tool, image_segment, is_image, natural_key,
                     quarter_turns,
                     NO_WINDOW, is_firu_mkv, plain_movie, preset_for_overwrite, probe, read_firu_attachment,
                     segment_for_file)

APP_NAME = "FiruPlayer"
APP_ID = "FiruPlayer"          # nombre sin espacios: carpeta de preferencias, temporales, registro
OLD_APP_ID = "GabyPlayer"      # de dónde se traen las preferencias la primera vez
EXPORT_ICONS = {"whatsapp": "chat", "instagram": "camara", "h264": "pelicula", "prores": "claqueta",
                "custom": "exportar"}
SPEEDS = [0.25, 0.5, 1.0, 2.0]
MIN_W = 620          # ancho mínimo de la ventana: que entren los controles en un renglón
MAX_ZOOM = 4.0
def video_filter() -> str:
    """Filtros del diálogo «Abrir» (en el idioma elegido)."""
    vids = ("*.mp4 *.mov *.m4v *.mkv *.avi *.webm *.mxf *.mpg *.mpeg *.wmv *.flv *.gif *.ogv *.3gp *.ts *.mts *.m2ts "
            + " ".join("*" + e for e in EDIT_EXTS + IMAGE_EXTS))
    return (_("Videos, imágenes y ediciones") + f" ({vids});;" + _("Ediciones") + " ("
            + " ".join("*" + e for e in EDIT_EXTS) + ");;" + _("Imágenes") + " ("
            + " ".join("*" + e for e in IMAGE_EXTS) + ");;" + _("Todos los archivos") + " (*)")


WINDOWS: list["PlayerWindow"] = []
THUMBS: "ThumbnailWorker | None" = None
THUMB_SLOTS = 120
CLIPBOARD: list[Segment] = []
DRAW_CLIPBOARD: dict = {}          # copiado en modo dibujo (3.6): {"range": tramo o no, "items": [(desplazamiento, Dibujo)]}
CUT_DRAWINGS: dict = {}            # al copiar o cortar video: dibujos de lo copiado (uid, cuadro) -> Dibujo (3.5)


def icon_path() -> Path:
    for d in (APP_DIR, EXE_DIR):
        if (d / "icono.png").exists():
            return d / "icono.png"
    return APP_DIR / "icono.png"


def window_icon_path() -> Path:
    """3.6: el .ico trae la cabeza del perrito en 16, 24 y 32 px (barra de tareas, título, junto al reloj) y el cuerpo
    entero de 48 a 256 px. Si no está, el .png."""
    for d in (APP_DIR, EXE_DIR):
        if (d / "icono.ico").exists():
            return d / "icono.ico"
    return icon_path()


# ---------------------------------------------------------------------------
# Preferencias (loops recordados, recientes, audio al arrastrar)
# ---------------------------------------------------------------------------
class Store:
    def __init__(self):
        base = Path(QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation) or Path.home() / f".{APP_ID}")
        base.mkdir(parents=True, exist_ok=True)
        self.path = base / "estado.json"
        self.migrated_from: Path | None = None
        self.volatile: set[str] = set()      # archivos que no van a «Recientes» ni recuerdan el loop (video de práctica)
        existed = self.path.exists()
        if not self.path.exists():           # primera vez: traer lo de GabyPlayer 1.0 (loops, recientes, preferencias)
            old = base.parent / OLD_APP_ID / "estado.json"
            if old.is_file():
                try:
                    d = json.loads(old.read_text("utf-8"))
                    # la 1.0 guardaba también los valores de fábrica: los nuevos (pedido del usuario) se aplican igual
                    d["hover_audio"] = False
                    d["whatsapp_open"] = "no"
                    self.path.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
                    self.migrated_from = old
                except (OSError, ValueError):
                    pass
        self.fresh = not existed and self.migrated_from is None      # primera vez en esta PC: va el asistente
        try:
            self.data = json.loads(self.path.read_text("utf-8"))
        except Exception:
            self.data = {}
            self.fresh = True                                           # estado.json ilegible: como la primera vez
        self.data.setdefault("loop", {})
        self.data.setdefault("recent", [])
        self.data.setdefault("scrub_audio", True)      # audio al arrastrar
        self.data.setdefault("hover_audio", False)     # audio al pasar el mouse por la barra (apagado de fábrica)
        self.data.setdefault("native_dialogs", False)   # 3.3: ventana de archivos de Windows (False = la propia)
        self.data.setdefault("note_frames", 1)          # 3.3: cuadros que dura cada nota como subtítulo
        self.data.setdefault("save_kind", "preguntar")   # 3.2: con cortes, guardar como "edicion" (.firuedit) o "mkv"
        self.data.setdefault("confirm_overwrite", True)
        self.data.setdefault("whatsapp_open", "no")    # auto | app | web | no (de fábrica: sólo exporta y copia)
        self.data.setdefault("scrub_chunk", 3.0)       # cuánto audio suena por cuadro al arrastrar...
        self.data.setdefault("scrub_chunk_unit", "cuadros")   # ...en "cuadros" o "segundos"
        self.data.setdefault("arrow_audio", False)     # que las flechas ← → también hagan sonar el pedacito
        self.data.setdefault("time_mode", "tc")        # "tc" (4:05) o "cuadros" (105): clic sobre el tiempo
        self.data.setdefault("volume", 100)
        self.data.setdefault("mute", False)
        self.data.setdefault("bars_pinned", False)     # Alt: barras fijas (fuera del video) o flotando
        self.data.setdefault("show_icons", False)      # A: barra de íconos de arriba desplegada
        self.data.setdefault("window_frame", False)    # usar el marco normal de Windows (si el sin-marco da problemas)
        self.data.setdefault("play_on_open", False)    # beta 2: abrir un video no lo reproduce solo
        self.data.setdefault("click_activates_play", False)   # beta 2: el clic que activa la ventana no es play
        self.data.setdefault("audio_active_only", True)  # 3.1: con varias ventanas suena sólo la activa (QuickTime)
        self.data.setdefault("shortcuts", {})          # atajos cambiados por el usuario: id → ["Ctrl+Y", ...]
        # --- 2.0 beta (pedidos de la 1.2) ---
        self.data.setdefault("language", "sistema")    # sistema | es | en
        self.data.setdefault("img_one", "preguntar")   # una imagen soltada: "preguntar" o N (en img_unit)
        self.data.setdefault("img_unit", "cuadros")    # cuadros | segundos
        self.data.setdefault("img_many", "uno")        # varias imágenes: uno (1 cuadro c/u) | una_vez | una_por_una
        self.data.setdefault("img_fps", "preguntar")   # imágenes en ventana vacía: "preguntar" o N cps
        self.data.setdefault("fit", "encajar")         # tamaño distinto: encajar | encajar_agrandando | estirar |
                                                       # llenar | preguntar
        self.data.setdefault("zoom_fs", "mantener")    # doble clic con zoom: mantener | sin_zoom
        self.data.setdefault("speed_ui", "boton")      # velocidades: boton (con lista) | barrita
        self.data.setdefault("vol_wheel", True)        # rueda del mouse sobre el parlante cambia el volumen
        self.data.setdefault("pinned_style", "gris")   # barras fijas: gris (oscuro) | windows (colores del tema)
        self.data.setdefault("atajos_btn", "prefs")    # botón Atajos / F1: prefs | lectura
        # --- 2.0 beta: dibujos ---
        self.data.setdefault("undo_levels", 200)       # pasos para deshacer (cortes y dibujos)
        self.data.setdefault("export_drawings", "preguntar")   # exportar con dibujos: preguntar | con | sin
        self.data.setdefault("export_notes", "preguntar")      # notas: preguntar | subtitulos | archivo | no
        self.data.setdefault("rot_size", "preguntar")      # 3.0: girar cambia el tamaño: preguntar | seguir | mantener
        self.data.setdefault("rot_corners", "negro")       # 3.0: ángulo libre: negro | llenar | preguntar
        self.data.setdefault("long_cuts", "imagen")             # 3.5: dibujos largos al cortar: imagen | cuadros
        self.data.setdefault("import_conflict", "preguntar")   # cuadro con dibujo: preguntar | reemplazar | ...

    def save(self):
        try:
            self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), "utf-8")
        except OSError:
            pass

    @staticmethod
    def _key(file: str) -> str:
        return os.path.normcase(os.path.abspath(file))

    def loop_for(self, file: str | None) -> bool:
        return bool(file) and bool(self.data["loop"].get(self._key(file), False))

    def set_loop(self, file: str | None, value: bool):
        if not file or self._key(file) in self.volatile:
            return
        if value:
            self.data["loop"][self._key(file)] = True
        else:
            self.data["loop"].pop(self._key(file), None)
        self.save()

    def add_recent(self, file: str):
        if self._key(file) in self.volatile:
            return
        f = os.path.abspath(file)
        r = [x for x in self.data["recent"] if os.path.normcase(x) != os.path.normcase(f)]
        self.data["recent"] = ([f] + r)[:12]
        self.save()

    def recent(self) -> list[str]:
        return [f for f in self.data["recent"] if os.path.exists(f)]


STORE: Store | None = None


def pref(key: str, default=None):
    return STORE.data.get(key, default) if STORE else default


# --- atajos de teclado editables (Preferencias → Atajos) ---
SHORTCUT_DEFAULTS: dict[str, list[str]] = {}          # id → atajos de fábrica
SHORTCUT_LABELS: dict[str, tuple[str, str]] = {}      # id → (menú, nombre de la acción)


def _slug(text: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", text.replace("&", "")).encode("ascii", "ignore").decode().lower()
    return "".join(ch if ch.isalnum() else "_" for ch in t).strip("_")[:40] or "accion"


def shortcut_keys(sid: str) -> list[str]:
    """Atajos actuales de una acción: los del usuario si los cambió, si no los de fábrica."""
    user = pref("shortcuts", {}) or {}
    if sid in user:
        return list(user[sid])
    return list(SHORTCUT_DEFAULTS.get(sid, []))


def key_text(k: str) -> str:
    """Atajo en texto para mostrar ("Ctrl+Shift+Z", "Supr"…)."""
    return QKeySequence(k).toString(QKeySequence.NativeText)


class AppStyle(QProxyStyle):
    """Fusion, pero Alt sola no activa la barra de menús (Alt sola es para fijar las barras). Alt+letra sigue
    abriendo los menús."""

    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if hint == QStyle.SH_MenuBar_AltKeyNavigation:
            return 0
        return super().styleHint(hint, option, widget, returnData)


def enter_confirms(obj) -> bool:
    """3.7: Enter en una casilla de número o de texto sólo confirma esa casilla (antes también apretaba el botón azul de
    la ventana: cerraba Recortar, guardaba Preferencias, ponía «Plano» en el ecualizador). True si `obj` es una casilla.
    La ventana de archivos queda como siempre: ahí Enter en el nombre es «Guardar»."""
    if isinstance(obj, QLineEdit) and isinstance(obj.parent(), QAbstractSpinBox):
        obj = obj.parent()
    in_dialog = isinstance(obj, QWidget) and isinstance(obj.window(), QDialog)
    if isinstance(obj, QAbstractSpinBox):
        obj.interpretText()
        if in_dialog:
            obj.selectAll()
        else:
            obj.clearFocus()                 # en el panel de notas: listo, como el Enter de la nota
        return True
    if isinstance(obj, QLineEdit) and in_dialog and not isinstance(obj.window(), QFileDialog):
        obj.selectAll()
        return True
    return False


def info(parent, text: str):
    QMessageBox.information(parent if parent is not None and parent.isVisible() else None, APP_NAME, text)


class AskDialog(QDialog):
    """La ventana de pregunta común (REQ-B3-12): la pregunta, las opciones como botones, y dos casillas:
    «No volver a preguntar» (guarda en Preferencias) y «No volver a preguntar en esta edición» (se guarda en el
    .firuedit). Opcionalmente, uno o dos números para completar (duración de una imagen, cps).

    Después de exec(): .choice (clave del botón, o None si se cerró), .values (los números), .remember_pref,
    .remember_doc."""

    def __init__(self, parent, text: str, options: list[tuple[str, str]], *, detail: str = "",
                 pref_tab: str | None = None, doc_option: bool = False, numbers: list[dict] | None = None,
                 cancel: bool = True, cancel_label: str | None = None):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME)
        self.choice: str | None = None
        self.values: list[float] = []
        self.remember_pref = False
        self.remember_doc = False
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        t = QLabel(text)
        t.setObjectName("dlgTitle")
        t.setWordWrap(True)
        lay.addWidget(t)
        if detail:
            d = QLabel(detail)
            d.setWordWrap(True)
            lay.addWidget(d)
        self.spins: list[QDoubleSpinBox] = []
        if numbers:
            form = QFormLayout()
            for n in numbers:
                sp = QDoubleSpinBox()
                sp.setDecimals(n.get("decimals", 0))
                sp.setRange(n.get("min", 1), n.get("max", 100000))
                sp.setSingleStep(n.get("step", 1))
                sp.setValue(n.get("value", 1))
                if n.get("suffix"):
                    sp.setSuffix(" " + n["suffix"])
                sp.setMinimumWidth(140)
                form.addRow(n.get("label", ""), sp)
                self.spins.append(sp)
            lay.addLayout(form)
        self.cb_pref = self.cb_doc = None
        if pref_tab is not None:
            self.cb_pref = QCheckBox(_("No volver a preguntar"))
            lay.addWidget(self.cb_pref)
            h = QLabel(tr("Podés cambiarlo en Preferencias → {tab}", tab=pref_tab))
            h.setObjectName("hint")
            h.setContentsMargins(26, 0, 0, 0)
            lay.addWidget(h)
        if doc_option:
            self.cb_doc = QCheckBox(_("No volver a preguntar en esta edición"))
            lay.addWidget(self.cb_doc)
        row = QHBoxLayout()
        row.addStretch()
        if cancel:
            c = QPushButton(cancel_label or _("Cancelar"))
            c.clicked.connect(self.reject)
            row.addWidget(c)
        for i, (key, label) in enumerate(options):
            b = QPushButton(label)
            if i == 0:
                b.setDefault(True)
                b.setAutoDefault(True)
            b.clicked.connect(lambda _=False, k=key: self._pick(k))
            row.addWidget(b)
        lay.addLayout(row)
        self.setMinimumWidth(420)
        if self.spins:
            QTimer.singleShot(0, lambda: (self.spins[0].setFocus(), self.spins[0].selectAll()))

    def _pick(self, key: str):
        self.choice = key
        self.values = [sp.value() for sp in self.spins]
        self.remember_pref = bool(self.cb_pref and self.cb_pref.isChecked())
        self.remember_doc = bool(self.cb_doc and self.cb_doc.isChecked())
        self.accept()


# pruebas automáticas: en vez de mostrar la ventana de pregunta, contestar con esto
#   ASK_HOOK(texto, opciones) -> (clave, valores, recordar_pref, recordar_edición) o None para cancelar
ASK_HOOK = None


def ask(parent, text: str, options: list[tuple[str, str]], **kw) -> AskDialog | None:
    """Mostrar la ventana de pregunta común. Devuelve el diálogo (con .choice, .values…) o None si se canceló."""
    dlg = AskDialog(parent, text, options, **kw)
    if ASK_HOOK is not None:
        r = ASK_HOOK(text, options)
        if r is None:
            return None
        dlg.choice, dlg.values, dlg.remember_pref, dlg.remember_doc = r
        return dlg
    dlg.exec()
    return dlg if dlg.choice is not None else None


def fmt_frames(frames: int, fps: float, total: int | None = None) -> str:
    """Timecode corto según el largo del video (total, en cuadros), sin ceros a la izquierda que no hacen falta:
    clip de segundos → 4:05 · con minutos → 1:04:05 · con horas → 2:01:04:05 (el último número son los cuadros)."""
    ifps = max(1, int(round(fps or 24)))
    ref = max(frames, total if total is not None else frames)
    f = frames % ifps
    s = frames // ifps
    rs = ref // ifps
    if rs >= 3600:
        return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}:{f:02d}"
    if rs >= 60:
        return f"{s // 60}:{s % 60:02d}:{f:02d}"
    return f"{s}:{f:02d}"


def fmt_time(frame: int, fps: float, total: int, mode: str) -> str:
    """Lo que muestra el reloj: timecode corto, o el número de cuadro contando desde 1."""
    if mode == "cuadros":
        return str(frame + 1)
    return fmt_frames(frame, fps, total)


# ---------------------------------------------------------------------------
# Superficie de video (mpv render API sobre OpenGL) + zoom / pan
# ---------------------------------------------------------------------------
class VideoWidget(QOpenGLWidget):
    frame_ready = Signal()
    clicked = Signal()
    double_clicked = Signal()
    zoom_changed = Signal(float)
    gl_ready = Signal()
    resized = Signal()
    move_window = Signal()

    def __init__(self, player: mpv.MPV, parent=None):
        super().__init__(parent)
        self.player = player
        self.ctx = None
        self.zoom = 0.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._drag_from: QPoint | None = None
        self._press_at: QPoint | None = None
        self._moved = False
        self._dbl = False
        self.setMinimumSize(320, 180)
        self.setMouseTracking(True)       # para mostrar los controles y los bordes al pasar el mouse
        self.frame_ready.connect(self.update, Qt.QueuedConnection)

        @mpv.MpvGlGetProcAddressFn
        def _get_proc(_ctx, name):
            glctx = QOpenGLContext.currentContext()
            if glctx is None:
                return 0
            addr = glctx.getProcAddress(QByteArray(name))
            return int(addr) if addr else 0

        self._get_proc = _get_proc

    def initializeGL(self):
        try:
            renderer = (self.context().functions().glGetString(0x1F01) or "").lower()
        except Exception:
            renderer = ""
        if any(k in renderer for k in ("llvmpipe", "softpipe", "software", "gdi generic", "basic render")):
            self.player["gpu-dumb-mode"] = "yes"
        self.ctx = mpv.MpvRenderContext(self.player, "opengl", opengl_init_params={"get_proc_address": self._get_proc})
        self.ctx.update_cb = self.frame_ready.emit
        self.gl_ready.emit()

    def paintGL(self):
        if self.ctx is None:
            return
        r = self.devicePixelRatioF()
        self.ctx.render(flip_y=True, opengl_fbo={"w": int(self.width() * r), "h": int(self.height() * r),
                                                  "fbo": self.defaultFramebufferObject()})

    def shutdown(self):
        if self.ctx is not None:
            self.makeCurrent()
            self.ctx.free()
            self.ctx = None
            self.doneCurrent()

    def _fit_size(self) -> tuple[float, float]:
        w, h = self.width(), self.height()
        try:
            vw, vh = self.player.dwidth, self.player.dheight
        except Exception:
            vw = vh = None
        if not vw or not vh:
            return float(w), float(h)
        ar = vw / vh
        if w / max(h, 1) > ar:
            return h * ar, float(h)
        return float(w), w / ar

    def _clamp_pan(self):
        s = 2 ** self.zoom
        fw, fh = self._fit_size()
        lim_x = max(0.0, (fw * s - self.width()) / 2) / (fw * s) if fw else 0
        lim_y = max(0.0, (fh * s - self.height()) / 2) / (fh * s) if fh else 0
        self.pan_x = max(-lim_x, min(lim_x, self.pan_x))
        self.pan_y = max(-lim_y, min(lim_y, self.pan_y))

    def _apply(self):
        if self.zoom <= 1e-6:
            self.zoom, self.pan_x, self.pan_y = 0.0, 0.0, 0.0
        else:
            self._clamp_pan()
        self.player["video-zoom"] = self.zoom
        self.player["video-pan-x"] = self.pan_x
        self.player["video-pan-y"] = self.pan_y
        self.setCursor(Qt.OpenHandCursor if self.zoom > 0 else Qt.ArrowCursor)
        self.zoom_changed.emit(self.zoom)

    def set_zoom(self, new_zoom: float, anchor: QPoint | None = None):
        new_zoom = max(0.0, min(MAX_ZOOM, new_zoom))
        fw, fh = self._fit_size()
        if anchor is not None and fw and fh:
            dx = anchor.x() - self.width() / 2
            dy = anchor.y() - self.height() / 2
            s, s2 = 2 ** self.zoom, 2 ** new_zoom
            self.pan_x += dx / (fw * s2) - dx / (fw * s)
            self.pan_y += dy / (fh * s2) - dy / (fh * s)
        self.zoom = new_zoom
        self._apply()

    def reset_zoom(self):
        self.set_zoom(0.0)

    def wheelEvent(self, e):
        steps = e.angleDelta().y() / 120.0
        if steps:
            self.set_zoom(self.zoom + steps * 0.2, e.position().toPoint())
        e.accept()

    # Sin zoom: clic (sin mover) = play/pausa; clic y arrastrar = mover la ventana.
    # Con zoom: clic y arrastrar = moverse por la imagen (pan).
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            if self.zoom > 0:
                self._drag_from = e.position().toPoint()
                self.setCursor(Qt.ClosedHandCursor)
            else:
                self._press_at = e.globalPosition().toPoint()
                self._moved = False
        elif e.button() == Qt.MiddleButton:
            self.reset_zoom()

    def mouseMoveEvent(self, e):
        if self._press_at is not None and not self._moved and e.buttons() & Qt.LeftButton:
            if (e.globalPosition().toPoint() - self._press_at).manhattanLength() >= QApplication.startDragDistance():
                self._moved = True
                self.move_window.emit()
            return
        if self._drag_from is not None:
            p = e.position().toPoint()
            d = p - self._drag_from
            self._drag_from = p
            s = 2 ** self.zoom
            fw, fh = self._fit_size()
            if fw and fh:
                self.pan_x += d.x() / (fw * s)
                self.pan_y += d.y() / (fh * s)
                self._apply()

    def mouseReleaseEvent(self, e):
        if self._drag_from is not None:
            self._drag_from = None
            self.setCursor(Qt.OpenHandCursor if self.zoom > 0 else Qt.ArrowCursor)
        if self._press_at is not None and e.button() == Qt.LeftButton:
            if not self._moved and not self._dbl:
                self.clicked.emit()
            self._press_at = None
            self._dbl = False

    def mouseDoubleClickEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if self.zoom == 0:
            self._dbl = True          # el segundo clic no vuelve a hacer play/pausa
            self._press_at = e.globalPosition().toPoint()
            self._moved = True
            self.clicked.emit()       # deshace el play/pausa del primer clic
            self.double_clicked.emit()
        else:                         # con zoom el clic no hace play/pausa: sólo pantalla completa (con el zoom)
            self._drag_from = None
            self.setCursor(Qt.OpenHandCursor)
            self.double_clicked.emit()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.zoom > 0:
            self._apply()
        self.resized.emit()


# ---------------------------------------------------------------------------
# Pantalla de inicio (ventana vacía)
# ---------------------------------------------------------------------------
class Welcome(QWidget):
    open_clicked = Signal()
    recent_clicked = Signal(str)
    tutorial_clicked = Signal()
    notice_seen = Signal()

    def _notice_see(self):
        self.notice.setVisible(False)
        self.tutorial_clicked.emit()

    def _notice_hide(self):
        self.notice.setVisible(False)

    def show_notice(self):
        """Una sola vez para quien ya usaba el programa (Store.onboarding.aviso)."""
        ob = STORE.data.get("onboarding") if STORE else None
        if STORE and not ob:
            STORE.data["onboarding"] = {"hecho": False, "aviso": True}
            STORE.save()
            self.notice.setVisible(True)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("welcome")
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(10)
        ic = QLabel()
        ic.setPixmap(QPixmap(str(icon_path())).scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        ic.setAlignment(Qt.AlignCenter)
        t = QLabel(_("Arrastrá videos acá"))
        t.setObjectName("welcomeTitle")
        t.setAlignment(Qt.AlignCenter)
        sub = QLabel(_("Si arrastrás varios, se suman uno detrás del otro en la misma línea de tiempo."))
        sub.setObjectName("welcomeSub")
        sub.setAlignment(Qt.AlignCenter)
        hint = QLabel(tr("O apretá {k}", k=key_text((shortcut_keys("abrir") or ["Ctrl+O"])[0])))
        hint.setObjectName("welcomeSub")
        hint.setAlignment(Qt.AlignCenter)
        b = QPushButton(_("Abrir video…"))
        b.setObjectName("bigButton")
        b.setCursor(Qt.PointingHandCursor)
        b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(self.open_clicked)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(b)
        row.addStretch()
        self.recent_box = QVBoxLayout()
        self.recent_box.setSpacing(2)
        for w in (ic, t, sub, hint):
            lay.addWidget(w)
        lay.addSpacing(6)
        lay.addLayout(row)
        self.tut_btn = QPushButton(_("Tutorial"))
        self.tut_btn.setObjectName("linkButton")
        self.tut_btn.setCursor(Qt.PointingHandCursor)
        self.tut_btn.setFocusPolicy(Qt.NoFocus)
        self.tut_btn.clicked.connect(self.tutorial_clicked)
        lay.addWidget(self.tut_btn, 0, Qt.AlignCenter)
        self.notice = QFrame()                      # aviso único para quien ya usaba el programa
        nl = QHBoxLayout(self.notice)
        nl.setContentsMargins(8, 4, 8, 4)
        nl.addWidget(QLabel(_("Novedad: tutorial y configuración rápida")))
        for text, slot in ((_("Ver"), self._notice_see), (_("No mostrar"), self._notice_hide)):
            nb = QPushButton(text)
            nb.setObjectName("linkButton")
            nb.setFocusPolicy(Qt.NoFocus)
            nb.clicked.connect(slot)
            nl.addWidget(nb)
        self.notice.setVisible(False)
        lay.addWidget(self.notice, 0, Qt.AlignCenter)
        lay.addSpacing(10)
        lay.addLayout(self.recent_box)

    def refresh(self):
        while self.recent_box.count():
            w = self.recent_box.takeAt(0).widget()
            if w:
                w.deleteLater()
        recent = STORE.recent()[:5] if STORE else []
        if recent:
            h = QLabel(_("Recientes"))
            h.setObjectName("welcomeSub")
            h.setAlignment(Qt.AlignCenter)
            self.recent_box.addWidget(h)
        for f in recent:
            b = QPushButton(Path(f).name)
            b.setObjectName("linkButton")
            b.setToolTip(f)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _=False, p=f: self.recent_clicked.emit(p))
            self.recent_box.addWidget(b, 0, Qt.AlignCenter)


# ---------------------------------------------------------------------------
# Línea de tiempo: scrubbing, selección (Shift+arrastrar) y uniones entre tramos
# ---------------------------------------------------------------------------
class Timeline(QWidget):
    scrub_started = Signal()
    scrub_to = Signal(float)
    scrub_ended = Signal()
    selection_drag = Signal(float, float)
    hovered = Signal(float, int)       # tiempo, x (en coordenadas de la barra)
    hover_left = Signal()

    M = 7

    def __init__(self, parent=None):
        super().__init__(parent)
        self.duration = 0.0
        self.position = 0.0
        self.sel: tuple[float, float] | None = None
        self.joins: list[float] = []
        self.marks: list[float] = []       # cuadros con dibujo (2.0)
        self.spans: list[tuple[float, float]] = []   # 3.5: (desde, hasta) de los dibujos de más de un cuadro
        self.dragging = False
        self.dark = True                   # las barras flotan siempre oscuras: la línea de tiempo usa colores claros
        self._sel_anchor: float | None = None
        self.setMinimumHeight(26)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)       # para la miniatura al pasar el mouse

    def set_state(self, pos, dur, sel, joins):
        self.duration = dur or 0.0
        if not self.dragging:
            self.position = pos or 0.0
        self.sel = sel
        self.joins = joins
        self.update()

    def _x(self, t: float) -> float:
        return self.M + (t / self.duration if self.duration else 0) * (self.width() - 2 * self.M)

    def _t_at(self, x: float) -> float:
        frac = (x - self.M) / max(1, self.width() - 2 * self.M)
        return max(0.0, min(1.0, frac)) * self.duration

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.duration > 0:
            self.dragging = True
            t = self._t_at(e.position().x())
            self._sel_anchor = t if e.modifiers() & Qt.ShiftModifier else None
            self.scrub_started.emit()
            self._move(e.position().x())

    def mouseMoveEvent(self, e):
        x = e.position().x()
        if self.dragging:
            self._move(x)
        if self.duration > 0:
            self.hovered.emit(self._t_at(x), int(min(max(x, self.M), self.width() - self.M)))

    def leaveEvent(self, e):
        if not self.dragging:
            self.hover_left.emit()
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e):
        if self.dragging:
            self._move(e.position().x())
            self.dragging = False
            self._sel_anchor = None
            self.scrub_ended.emit()
            if not self.rect().contains(e.position().toPoint()):
                self.hover_left.emit()

    def _move(self, x):
        self.position = self._t_at(x)
        if self._sel_anchor is not None:
            self.selection_drag.emit(min(self._sel_anchor, self.position), max(self._sel_anchor, self.position))
        self.update()
        self.scrub_to.emit(self.position)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        h = self.height()
        T = tema.DARK if self.dark else tema.T      # sobre la barra oscura, los colores del tema oscuro (se veía el cursor oscuro sobre oscuro)
        track = QRectF(self.M, h / 2 - 4, self.width() - 2 * self.M, 8)
        path = QPainterPath()
        path.addRoundedRect(track, 4, 4)
        p.fillPath(path, QColor(*T["track"]))
        if self.duration > 0:
            x = self._x(self.position)
            done = QPainterPath()
            done.addRoundedRect(QRectF(track.left(), track.top(), x - track.left(), track.height()), 4, 4)
            p.fillPath(done, QColor(*T["done"]))
            if self.sel:
                a, b = self._x(self.sel[0]), self._x(self.sel[1])
                p.fillRect(QRectF(a, track.top() - 4, max(2.0, b - a), track.height() + 8), QColor(255, 196, 61, 150))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 196, 61))
                for xx, dirn in ((a, 1), (b, -1)):
                    p.drawPolygon(QPolygonF([QPointF(xx, track.bottom() + 4), QPointF(xx + 6 * dirn, h - 1),
                                             QPointF(xx, h - 1)]))
            if self.spans:                     # 3.5: una raya del largo de cada dibujo largo
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 80, 70, 210))
                for a, b in self.spans:
                    xa, xb = self._x(a), self._x(b)
                    p.drawRect(QRectF(xa, 3.5, max(2.0, xb - xa), 2.5))
            if self.marks:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 80, 70))
                for tm in self.marks:
                    xx = self._x(tm)
                    p.drawPolygon(QPolygonF([QPointF(xx - 3.5, 1), QPointF(xx + 3.5, 1), QPointF(xx, 6)]))
            p.setPen(QColor(*T["joins"]))
            for j in self.joins:
                xx = self._x(j)
                p.drawLine(QPointF(xx, track.top() - 3), QPointF(xx, track.bottom() + 3))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(*T["playhead_edge"]))                 # borde de contraste: se ve sobre cualquier color
            p.drawRoundedRect(QRectF(x - 3.5, 0, 7, h), 3.5, 3.5)
            p.setBrush(QColor(*T["playhead"]))
            p.drawRoundedRect(QRectF(x - 2, 1.5, 4, h - 3), 2, 2)
        p.end()


# ---------------------------------------------------------------------------
# Miniatura flotante sobre la línea de tiempo
# ---------------------------------------------------------------------------
class ThumbPopup(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("thumb")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 2)
        lay.setSpacing(1)
        self.img = QLabel()
        self.img.setAlignment(Qt.AlignCenter)
        self.img.setFixedSize(THUMB_W, int(THUMB_W * 9 / 16))
        self.img.setObjectName("thumbImg")
        self.tc = QLabel(objectName="tc")
        self.tc.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.img)
        lay.addWidget(self.tc)
        self.hide()

    def set_image(self, img: QImage | None):
        if img is None or img.isNull():
            return
        h = max(40, min(int(THUMB_W * 1.2), round(THUMB_W * img.height() / max(1, img.width()))))
        if self.img.height() != h:
            self.img.setFixedSize(THUMB_W, h)
            self.adjustSize()
        self.img.setPixmap(QPixmap.fromImage(img).scaled(self.img.size(), Qt.KeepAspectRatio,
                                                         Qt.SmoothTransformation))


# ---------------------------------------------------------------------------
# Escenario (video + barras) y nombre del archivo arriba (sirve para arrastrar la ventana)
# ---------------------------------------------------------------------------
class VolumeButton(QToolButton):
    """El parlante: clic = silencio; al pasar el mouse aparece la barrita; la rueda cambia el volumen."""
    entered = Signal()
    left = Signal()
    wheel = Signal(float)

    def enterEvent(self, e):
        super().enterEvent(e)
        self.entered.emit()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self.left.emit()

    def wheelEvent(self, e):
        steps = e.angleDelta().y() / 120.0
        if steps:
            self.wheel.emit(steps)
        e.accept()


class VolumePopup(QFrame):
    """Barrita vertical del volumen, arriba del parlante."""
    left = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("volPop")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setMouseTracking(True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 8, 6, 8)
        self.slider = VolumeSlider(Qt.Vertical, objectName="vol")      # 3.6: verde hasta 100, naranja arriba
        self.slider.setRange(0, int(pref("vol_max", 150) or 150))
        self.slider.setFixedHeight(96)
        self.slider.setFocusPolicy(Qt.NoFocus)
        lay.addWidget(self.slider, 0, Qt.AlignHCenter)
        self.hide()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self.left.emit()


class EdgeTab(QToolButton):
    """3.4: flechita del borde del video que abre o cierra un panel lateral (la paleta a la izquierda, las notas a la
    derecha), como las de Blender pero hacia afuera. Aparece sólo con el mouse cerca del borde o sobre las barras."""
    W, H = 22, 64

    def __init__(self, parent, side: str):
        super().__init__(parent)
        self.side = side
        self.setObjectName("edgeTab")
        self.setFixedSize(self.W, self.H)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setAutoRaise(False)
        self.set_open(False)
        self.hide()

    def set_open(self, is_open: bool):
        """La flecha apunta hacia donde se va a mover el panel: hacia afuera para abrir, hacia adentro para cerrar."""
        out = "‹" if self.side == "left" else "›"
        inn = "›" if self.side == "left" else "‹"
        self.setText(inn if is_open else out)


class Stage(QWidget):
    def __init__(self, win: "PlayerWindow"):
        super().__init__(win)
        self._win = win

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._win._layout_stage()


class TitleLabel(QLabel):
    drag = Signal()
    double = Signal()

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.setMouseTracking(True)
        self._at = None

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._at = e.globalPosition().toPoint()

    def mouseMoveEvent(self, e):
        if self._at is not None and (e.globalPosition().toPoint() - self._at).manhattanLength() >= 3:
            self._at = None
            self.drag.emit()

    def mouseReleaseEvent(self, e):
        self._at = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.double.emit()


# ---------------------------------------------------------------------------
# Estilo
# ---------------------------------------------------------------------------
STYLE = tema.stylesheet(tema.DARK)   # (el tema real se elige al arrancar, según Windows)


# ---------------------------------------------------------------------------
# Ventana principal
# ---------------------------------------------------------------------------
# ------------------------------------------------------------------ ventanas de archivos (3.3)
def _dialog_options():
    """3.3: de fábrica, la ventana de archivos propia (la de Qt): la de Windows a veces se colgaba (errores.log del
    03/12: el programa quedó trabado adentro de ella). La de Windows se puede elegir en Preferencias → General."""
    native = bool(pref("native_dialogs", False))
    trace("ventana de archivos:", "Windows" if native else "propia")
    return QFileDialog.Options() if native else QFileDialog.Option.DontUseNativeDialog


def ask_open_file(parent, title: str, start: str = "", filt: str = "") -> str:
    path, _f = QFileDialog.getOpenFileName(parent, title, start, filt, options=_dialog_options())
    return path


def ask_open_files(parent, title: str, start: str = "", filt: str = "") -> list[str]:
    files, _f = QFileDialog.getOpenFileNames(parent, title, start, filt, options=_dialog_options())
    return files


def ask_save_file(parent, title: str, start: str = "", filt: str = "") -> str:
    path, _f = QFileDialog.getSaveFileName(parent, title, start, filt, options=_dialog_options())
    if path and not Path(path).suffix:
        # la ventana propia no agrega la extensión del filtro (la de Windows sí, y antes pregunta si reemplazar)
        m = re.search(r"\*(\.[A-Za-z0-9]+)", filt or "")
        if m:
            path += m.group(1)
            if os.path.exists(path) and QMessageBox.question(
                    parent, APP_NAME, tr("Ya existe «{a0}». ¿Lo reemplazo?", a0=Path(path).name)) \
                    != QMessageBox.StandardButton.Yes:
                return ""
    return path


WA.ASK_SAVE = ask_save_file


# ------------------------------------------------------------------ mpv sin scripts Lua incorporados (3.3)
MPV_NO_LUA = [("load_context_menu", False), ("load_positioning", False), ("load_commands", False),
              ("load_select", False), ("load_auto_profiles", False), ("load_osd_console", False),
              ("load_stats_overlay", False)]          # de la más nueva a la más vieja


_MPV_KNOWN: list = []


def _mpv_no_lua() -> dict:
    """Las opciones de MPV_NO_LUA que esta libmpv conoce (se pregunta una sola vez, con un mpv mínimo)."""
    if not _MPV_KNOWN:
        try:
            m = mpv.MPV(vo="null", ao="null", idle="yes", load_scripts=False, ytdl=False)
            names = set(m.options or [])
            m.terminate()
        except Exception as e:
            trace("mpv: no pude leer las opciones", repr(e)[:120])
            names = set()
        _MPV_KNOWN.append({k: v for k, v in MPV_NO_LUA if k.replace("_", "-") in names})
        missing = [k for k, _v in MPV_NO_LUA if k.replace("_", "-") not in names]
        if missing:
            trace("mpv: no conoce", ", ".join(missing))
    return _MPV_KNOWN[0]


def new_mpv(**kw) -> "mpv.MPV":
    """mpv con sus scripts Lua incorporados apagados (consola, estadísticas, select…: cada error interno de LuaJIT
    quedaba en errores.log como «0xe24c4a02»). Sólo se pasan las opciones que esta libmpv conoce."""
    return mpv.MPV(**kw, **_mpv_no_lua())


_QT_TR: list = []


def install_qt_translation():
    """3.3: la ventana de archivos propia (y los botones estándar de Qt) en el idioma del programa."""
    from PySide6.QtCore import QTranslator, QLibraryInfo
    if idioma.LANG != "es" or _QT_TR:
        return
    t = QTranslator()
    if t.load("qtbase_es", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        QApplication.instance().installTranslator(t)
        _QT_TR.append(t)
    else:
        trace("no encontré qtbase_es.qm")


def set_note_frames(n: int):
    """3.4: la duración de la nota cambiada desde el panel de notas: se guarda y se ve igual en todas las ventanas."""
    n = max(1, min(300, int(n or 1)))
    if STORE:
        STORE.data["note_frames"] = n
    apply_note_frames()
    for w in WINDOWS:
        try:
            w.notes.set_frames(n)
        except Exception:
            pass
    if _NOTE_SAVE[0] is None:                 # se guarda y se anota una vez, al terminar de cambiarlo
        _NOTE_SAVE[0] = QTimer(singleShot=True, interval=600,
                               timeout=lambda: (STORE and STORE.save(),
                                                trace("duración de la nota:", pref("note_frames", 1), "cuadros")))
    _NOTE_SAVE[0].start()


_NOTE_SAVE: list = [None]


def apply_note_frames():
    """Pasarle a edicion la preferencia de cuántos cuadros dura cada nota como subtítulo (y, 3.5, qué hacen los
    dibujos largos al cortar cuadros)."""
    import edicion as E
    E.Doc.long_mode = "cuadros" if pref("long_cuts", "imagen") == "cuadros" else "imagen"
    try:
        E.NOTE_FRAMES[0] = max(1, min(300, int(pref("note_frames", 1) or 1)))
    except (TypeError, ValueError):
        E.NOTE_FRAMES[0] = 1


def NOTES_CHOICES() -> list[tuple[str, str]]:
    """Qué hacer con las notas al exportar con los dibujos (3.2: .txt para leer y .srt para cargar en VLC u otros)."""
    return [("subtitulos", _("Como subtítulo")), ("txt_srt", _("Archivos .txt y .srt")), ("txt", _("Sólo .txt")),
            ("srt", _("Sólo .srt")), ("no", _("No ponerlas"))]


def notes_pref() -> str:
    v = pref("export_notes", "preguntar")
    return "txt_srt" if v == "archivo" else v           # «archivo de texto» de antes de la 3.2


class PlayerWindow(QMainWindow):
    _restart = Signal()
    _reconfig = Signal()
    _loaded = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowIcon(QIcon(str(window_icon_path())))
        self.setAcceptDrops(True)
        self.doc = Doc()
        self.sel: tuple[float, float] | None = None
        self.loop_on = False
        self.sized = False
        self._fit_memo = None                    # 3.7: (tamaño de la ventana, de la película, escala que se quería)
        self.scrubbing = False
        self.was_playing = False
        self.pending_seek: float | None = None
        self._scrub_frame: int | None = None     # cuadro al que saltó el arrastre (para no repetir el salto)
        self.seek_inflight = False
        self._queued: tuple[str, float, bool] | None = None
        self._watch_pending: set[str] = set()

        # 3.1: sin los scripts Lua que mpv carga por defecto (no se usan). En Windows cada error interno de LuaJIT
        # es una excepción 0xe24c4a02 que el registro de errores anotaba por cientos (y en la 2.0 beta 2, al
        # anotarlas leyendo la pila de todos los hilos, rompía el programa).
        # 3.2: sub_visibility=False: mpv no dibuja subtítulos (en la placa del usuario rompían la imagen con rayas); el texto
        # lo muestra Firu con su propio rótulo (sub_lbl, ver _update_subtitle)
        self.player = new_mpv(vo="libmpv", keep_open="yes", idle="yes", hr_seek="yes", load_scripts=False, ytdl=False,
                              sub_visibility=False,
                              input_default_bindings=False, input_vo_keyboard=False, osc=False,
                              hwdec="auto-copy-safe", audio_pitch_correction="yes",
                              demuxer_max_back_bytes="200MiB", loglevel="error",
                              log_handler=lambda l, c, m: (print("[mpv]", l, c, m.strip(), file=sys.stderr),
                                                           trace("mpv", l, c, m.strip())))

        # Reproductor sólo-audio para el sonido del scrubbing (el video queda en pausa y salta de cuadro en cuadro)
        self.scrub_player = new_mpv(vid="no", keep_open="yes", idle="yes", pause=True, hr_seek="yes",
                                    load_scripts=False, ytdl=False,
                                    input_default_bindings=False, input_vo_keyboard=False,
                                    audio_buffer=0.05, loglevel="error")
        self.scrub_url: str | None = None
        self.audio_target: tuple[float, float] | None = None
        self.audio_start = 0.0
        self.audio_end = 0.0
        self.audio_deadline = 0.0
        self.audio_seek_at = 0.0

        @self.player.event_callback("playback-restart")
        def _on_restart(_ev):
            self._restart.emit()

        @self.player.event_callback("video-reconfig")
        def _on_reconfig(_ev):
            self._reconfig.emit()

        # 3.7: la nota que mpv tiene «puesta», aunque dure menos que el reloj de la pantalla (ver _update_subtitle)
        self._sub_seen = ("", 0.0)

        @self.player.property_observer("sub-text")
        def _on_sub_text(_name, value):
            if value and value.strip():
                self._sub_seen = (value.strip(), time.monotonic())

        @self.player.event_callback("file-loaded")
        def _on_loaded(_ev):
            self._loaded.emit()

        self._restart.connect(self._after_seek, Qt.QueuedConnection)
        self._reconfig.connect(self._fit_window_to_video, Qt.QueuedConnection)
        self._loaded.connect(self._on_file_loaded, Qt.QueuedConnection)

        # --- video ---
        self.video = VideoWidget(self.player)
        # --- dibujos (2.0): capa sobre el video (debajo de los botones superpuestos y de la pantalla de inicio)
        self.draw_mode = False
        self.tool = "lapiz"
        self.color = COLORS[0]
        self.width_level = 6
        self.text_size = 2
        self.text_outline = True
        self.draw_opacity = 1.0
        self.notes_open = False
        self._draw_state = None
        self.layer = DrawLayer(self.video, self)
        self.sub_lbl = QLabel(self.video)       # 3.2: el subtítulo del archivo (notas exportadas), dibujado por Firu
        self.sub_lbl.setObjectName("subtitulo")
        self.sub_lbl.setAlignment(Qt.AlignCenter)
        self.sub_lbl.setWordWrap(True)
        self.sub_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.sub_lbl.setStyleSheet("QLabel#subtitulo { color: white; background: rgba(0,0,0,170); border-radius: 6px;"
                                   " padding: 4px 10px; font-size: 16px; }")
        self.sub_lbl.hide()
        self._sub_txt = ""
        self._sub_until = 0.0                   # 3.7: al reproducir, hasta cuándo queda la nota
        self._reconfig.connect(self.layer.update, Qt.QueuedConnection)     # 3.7: cambió la imagen: la marca y los dibujos
        self.layer.stroke_done.connect(self.add_op)
        self.layer.pan_by.connect(self._pan_by)
        self.layer.zoom_at.connect(lambda st, pos: self.video.set_zoom(self.video.zoom + st * 0.2, pos))
        self.layer.reset_zoom.connect(lambda: self.video.reset_zoom())
        self.video.clicked.connect(self._video_clicked)
        self.video.double_clicked.connect(self.toggle_fullscreen)
        self.video.zoom_changed.connect(self._on_zoom)
        self.video.gl_ready.connect(self._on_gl_ready, Qt.QueuedConnection)
        self.video.resized.connect(lambda: self._place_overlay())
        self.video.zoom_changed.connect(lambda _z: self.layer.update())

        self.ov_play = QToolButton(self.video, objectName="overlay")
        self.ov_play.setIconSize(QSize(22, 22))
        self.ov_play.setFocusPolicy(Qt.NoFocus)
        self.ov_play.setToolTip(_("Play / pausa (Espacio)"))
        self.ov_play.clicked.connect(self.toggle_play)
        self.ov_zoom = QToolButton(self.video, objectName="overlaySmall", text="Zoom 1x")
        self.ov_zoom.setFocusPolicy(Qt.NoFocus)
        self.ov_zoom.setToolTip(_("Quitar zoom (0 o botón del medio del mouse)"))
        self.ov_zoom.clicked.connect(self.video.reset_zoom)
        self.ov_play.hide()
        self.ov_zoom.hide()

        self.welcome = Welcome(self.video)
        self.welcome.open_clicked.connect(self.open_dialog)
        self.welcome.recent_clicked.connect(lambda f: self.open_paths([f]))
        self.welcome.tutorial_clicked.connect(self._popup_tutorial_menu)
        self.welcome.show_notice()

        # --- barra de controles: un solo renglón ---
        bar = QWidget(objectName="bar")
        bar.setAttribute(Qt.WA_StyledBackground, True)
        bar.setMouseTracking(True)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(4, 2, 6, 2)
        lay.setSpacing(1)

        def btn(text, tip, slot=None, checkable=False, name=None):
            b = QToolButton(text=text, toolTip=tip, checkable=checkable)
            if name:
                b.setObjectName(name)
            b.setFocusPolicy(Qt.NoFocus)
            if slot:
                b.clicked.connect(slot)
            return b

        self.b_play = btn("", _("Play / pausa (Espacio)"), self.toggle_play, name="play")
        self.b_back = btn("", _("Cuadro anterior (←)"), lambda: self.frame_step(-1))
        self.b_fwd = btn("", _("Cuadro siguiente (→)"), lambda: self.frame_step(1))
        self._play_state = None
        self.b_time = btn("0:00", _("Clic: cambia entre timecode y número de cuadro"), self.toggle_time_mode, name="tc")
        self.timeline = Timeline()
        self.timeline.setMinimumWidth(90)
        self.b_loop = btn("", _("Repetir en loop (Ctrl+L). Si hay un tramo marcado, repite sólo ese tramo."),
                          self.toggle_loop, checkable=True)
        self.speed_box = QWidget()
        sl = QHBoxLayout(self.speed_box)
        sl.setContentsMargins(4, 0, 2, 0)
        sl.setSpacing(1)
        self.speed_group = QButtonGroup(self)
        for i, sp_ in enumerate(SPEEDS):
            b = btn(f"{int(sp_ * 100)}%", _("Velocidad con audio  ([ más lento   ] más rápido)"), checkable=True)
            b.clicked.connect(lambda _=False, v=sp_: self.set_speed(v))
            self.speed_group.addButton(b, i)
            sl.addWidget(b)
        self.speed_group.button(SPEEDS.index(1.0)).setChecked(True)
        # versión compacta de la velocidad (cuando la ventana es angosta)
        self.b_speed = btn("100%", _("Velocidad con audio  ([ más lento   ] más rápido)"))
        self.b_speed.setPopupMode(QToolButton.InstantPopup)
        msp = QMenu(self.b_speed)
        for sp_ in SPEEDS:
            msp.addAction(f"{int(sp_ * 100)} %", lambda v=sp_: self.set_speed(v))
        self.b_speed.setMenu(msp)
        self.b_speed.hide()
        self.b_mute = VolumeButton(toolTip=_("Silenciar (M)"))
        self.b_mute.setFocusPolicy(Qt.NoFocus)
        self.b_mute.clicked.connect(self.toggle_mute)
        self.vol_pop = VolumePopup()
        self.vol = self.vol_pop.slider
        self.vol.setToolTip(_("Volumen (↑ ↓)"))
        self.vol.valueChanged.connect(self.set_volume)
        self.vol_hide_timer = QTimer(self, interval=450, singleShot=True, timeout=self._vol_maybe_hide)
        self.b_mute.entered.connect(self._vol_show)
        self.b_mute.left.connect(self.vol_hide_timer.start)
        self.vol_pop.left.connect(self.vol_hide_timer.start)
        self.b_mute.wheel.connect(self._vol_wheel)
        self.b_export = btn(_("Exportar ▾"), _("Exportar el video (Ctrl+E): elegí el formato"), None)
        self.b_export.setPopupMode(QToolButton.InstantPopup)
        self.b_pin = btn("", _("Fijar las barras (Alt)"), self.toggle_pin, checkable=True)
        self.lbl_sel = QLabel("", objectName="selInfo")
        for w in (self.b_back, self.b_play, self.b_fwd, self.b_time):
            lay.addWidget(w)
        lay.addSpacing(3)
        lay.addWidget(self.timeline, 1)
        lay.addSpacing(3)
        for w in (self.lbl_sel, self.speed_box, self.b_speed, self.b_loop, self.b_mute):
            lay.addWidget(w)

        self.timeline.scrub_started.connect(self._scrub_start)
        self.timeline.scrub_to.connect(self._scrub_to)
        self.timeline.scrub_ended.connect(self._scrub_end)
        self.timeline.selection_drag.connect(self._selection_from_drag)
        self.timeline.hovered.connect(self._thumb_hover)
        self.timeline.hover_left.connect(self._thumb_hide)
        self.bar = bar

        # --- arriba: menú + nombre + flechita de íconos + minimizar / maximizar / cerrar ---
        top = QWidget(objectName="top")
        top.setAttribute(Qt.WA_StyledBackground, True)
        top.setMouseTracking(True)
        tv = QVBoxLayout(top)
        tv.setContentsMargins(0, 0, 0, 0)
        tv.setSpacing(0)
        strip = QWidget()
        strip.setMouseTracking(True)
        hl = QHBoxLayout(strip)
        hl.setContentsMargins(4, 0, 0, 0)
        hl.setSpacing(0)
        self.mbar = QMenuBar()
        self.mbar.setNativeMenuBar(False)
        self.lbl_title = TitleLabel(objectName="winTitle")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.drag.connect(self._start_move)
        self.lbl_title.double.connect(self.toggle_maximized)
        self.b_icons = btn("", _("Mostrar / esconder los íconos (A)"), lambda: self.set_icons_visible(not self._icons_on))
        self.b_min = btn("", _("Minimizar"), self.showMinimized, name="winbtn")
        self.b_max = btn("", _("Maximizar"), self.toggle_maximized, name="winbtn")
        self.b_close = btn("", _("Cerrar"), self.close, name="winclose")
        hl.addWidget(self.mbar)
        hl.addWidget(self.lbl_title, 1)
        for w in (self.b_export, self.b_icons, self.b_pin, self.b_min, self.b_max, self.b_close):
            hl.addWidget(w)
        tv.addWidget(strip)
        self.top = top
        self.top_layout = tv

        # --- escenario: el video ocupa todo y las barras van arriba/abajo (fijas) o flotando encima ---
        self.stage = Stage(self)
        self.stage.setMouseTracking(True)
        self.video.setParent(self.stage)
        top.setParent(self.stage)
        bar.setParent(self.stage)
        self.setCentralWidget(self.stage)
        self.thumb = ThumbPopup(self.stage)
        self.vol_pop.setParent(self.stage)
        self.vol_pop.hide()
        self.palette = ToolPalette(self, self.stage)
        self.palette.tool_changed.connect(self._set_tool)
        self.palette.color_changed.connect(self._set_color)
        self.palette.opacity_preview.connect(self._opacity_preview)
        self.palette.opacity_set.connect(self._opacity_set)
        # 3.4: la paleta va en una franja a la izquierda del video (antes flotaba encima y tapaba esa parte)
        self.palette_open = False
        self.pal_strip = QScrollArea(self.stage)
        self.pal_strip.setObjectName("palStrip")
        self.pal_strip.setFrameShape(QFrame.NoFrame)
        self.pal_strip.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.pal_strip.setWidgetResizable(True)
        self.pal_strip.setWidget(self.palette)
        self.pal_strip.hide()
        self._pal_w = 0
        self._pal_applied = (0, 0)       # cuánto se corrió y creció la ventana al abrir la paleta (para deshacerlo)
        self.tab_left = EdgeTab(self.stage, "left")
        self.tab_left.setToolTip(_("Herramientas de dibujo"))
        self.tab_left.clicked.connect(self.toggle_palette)
        self.tab_right = EdgeTab(self.stage, "right")
        self.tab_right.setToolTip(_("Panel de notas"))
        self.tab_right.clicked.connect(self.toggle_notes)
        self._edge_n = 0
        self.notes = NotesPanel(self.stage)
        self.notes.go_to.connect(self._go_to_drawing)
        self.notes.note_edited.connect(self._note_edited)
        self.notes.delete_drawing.connect(self.delete_drawing_current)
        self.notes.frames_changed.connect(set_note_frames)
        self.notes.duration_changed.connect(self._duration_edited)
        self.notes.toggle_draw.connect(self.toggle_draw_mode)                 # 3.6: Tab en la nota
        self.notes.draw_keys = lambda: shortcut_keys("modo_dibujo")
        self.notes.set_frames(pref("note_frames", 1))
        self.notes.hide()
        self.warn_bar = DrawWarnBar(self.stage)          # 3.6: «Estás en modo dibujo»
        self.warn_bar.never_again.connect(self._warn_never)
        self.export_strip = DogRunner(self.stage, 22)   # 3.6: el avance de la exportación, abajo
        self.export_strip.hide()
        self._close_after_export = False
        EXPORTS.changed.connect(self._export_changed)
        EXPORTS.finished.connect(self._export_finished)
        self.draw_timer = QTimer(self, interval=0, singleShot=True, timeout=self._refresh_draw_ui)
        self.rec_timer = QTimer(self, interval=1000, singleShot=True, timeout=self._write_recovery)
        self.rec_path = None
        self._act_click_at = 0.0          # cuándo la activó un clic (ese clic no es play)
        self._swallow_press = False
        self._swallowed_at = 0.0
        self.thumb_wait = None
        self.thumb_x = 0
        if THUMBS is not None:
            THUMBS.ready.connect(self._thumb_ready, Qt.QueuedConnection)
        self.prefetch_timer = QTimer(self, interval=900, singleShot=True, timeout=self._thumb_prefetch)
        self.video.move_window.connect(self._start_move)
        self._pinned = bool(pref("bars_pinned", False))
        self._icons_on = bool(pref("show_icons", False))
        self._overlay_on = True
        self._alt_armed = False
        self._edge_cursor = False
        self._was_max = False
        self._fs_extra = 0
        self._cascaded = False            # 3.4: se abrió en cascada con otra: al ajustarse al video no va al centro
        self._frameless = True
        self.hide_timer = QTimer(self, interval=2500, singleShot=True, timeout=self._auto_hide)
        self.vol_save_timer = QTimer(self, interval=600, singleShot=True, timeout=lambda: STORE and STORE.save())

        # --- timers / vigilancia de archivos ---
        self.ui_timer = QTimer(self, interval=40, timeout=self._refresh_ui)
        self.ui_timer.start()
        self.audio_timer = QTimer(self, interval=15, timeout=self._audio_tick)
        self.seek_guard = QTimer(self, interval=700, singleShot=True, timeout=self._seek_timeout)
        self.watcher = QFileSystemWatcher(self)
        self.watcher.fileChanged.connect(self._source_changed)
        self.watch_timer = QTimer(self, interval=1500, singleShot=True, timeout=self._reload_changed_sources)

        self._build_menus()
        self._bar_icons()
        self._apply_vol_max()
        self.vol.setValue(int(pref("volume", 100)))
        self.set_volume(self.vol.value())          # (si es 0, setValue no avisa)
        self._apply_audio()
        self._apply_mute(bool(pref("mute", False)))
        self._size_time_button()
        self.setMinimumWidth(MIN_W)
        self._apply_frame(first=True)
        self.resize(900, 560)
        self._update_title()
        self._update_welcome()
        QApplication.instance().installEventFilter(self)

    # =================================================================== menús
    def _menu(self, parent, title_es: str) -> QMenu:
        """Menú con el título traducido; guarda el nombre en español (para agrupar los atajos)."""
        m = parent.addMenu(_(title_es))
        m.setProperty("group_es", title_es.replace("&", ""))
        return m

    def _act(self, menu: QMenu | None, text: str, slot, keys=None, checkable=False, tip=None,
             name: str | None = None, short: str | None = None, sid: str | None = None) -> QAction:
        """Acción de menú. `text` va en español: se traduce para mostrarlo, y el id del atajo sale del español
        (así los atajos que cambió el usuario siguen andando en cualquier idioma)."""
        a = QAction(_(text), self)
        if name:
            a.setIcon(icon(name))
            self.acts[name] = a
        if short:
            a.setIconText(_(short))
        a.setCheckable(checkable)
        if tip:
            a.setStatusTip(_(tip))
        a.triggered.connect(slot)
        if menu is not None:
            menu.addAction(a)
        self.addAction(a)       # que los atajos anden aunque el menú esté oculto (pantalla completa)
        self._register(a, sid or name or _slug(text), keys, menu, text)
        return a

    def _register(self, a: QAction, sid: str, keys, menu: QMenu | None = None, label_es: str | None = None):
        """Anotar la acción para el editor de atajos (Preferencias → Atajos) y ponerle su atajo."""
        keys = [] if not keys else (keys if isinstance(keys, list) else [keys])
        group = (menu.property("group_es") or menu.title().replace("&", "")) if menu is not None else ""
        self.shortcut_actions[sid] = a
        SHORTCUT_DEFAULTS.setdefault(sid, keys)
        SHORTCUT_LABELS.setdefault(sid, (group, (label_es or a.text()).replace("&", "").replace("…", "")))
        a.setShortcutContext(Qt.WindowShortcut)
        a.setShortcuts([QKeySequence(k) for k in shortcut_keys(sid)])

    def apply_shortcuts(self):
        for sid, a in self.shortcut_actions.items():
            a.setShortcuts([QKeySequence(k) for k in shortcut_keys(sid)])
        self._refresh_tooltips()

    def _build_menus(self):
        self.acts: dict[str, QAction] = {}
        self.shortcut_actions: dict[str, QAction] = {}
        mb = self.mbar
        # Archivo
        m = self._menu(mb, "&Archivo")
        self._act(m, "Nuevo", lambda: new_window().show(), "Ctrl+N", name="nuevo", short="Nuevo")
        self._act(m, "Abrir…", self.open_dialog, "Ctrl+O", name="abrir", short="Abrir")
        self.recent_menu = self._menu(m, "Abrir reciente")
        self.recent_menu.aboutToShow.connect(self._fill_recent)
        m.addSeparator()
        # 3.2: Guardar y Guardar como (edición .firuedit o video con dibujos .mkv); ya no hay «sobrescribir»
        self._act(m, "Guardar", self.save_default, "Ctrl+S", name="guardar", short="Guardar")
        self.a_save_edit = self._act(m, "Guardar como…", self.save_as, "Ctrl+Shift+S", name="guardar_como")
        m.addSeparator()
        exp = self._menu(m, "Exportar")
        self.file_export_menu = exp
        self._export_menu(exp)
        m.addSeparator()
        self._act(m, "Preferencias…", self.show_prefs, "Ctrl+,")
        m.addSeparator()
        self._act(m, "Cerrar video", self.close_video, "Ctrl+Shift+W")
        self._act(m, "Cerrar ventana", self.close, "Ctrl+W")
        self._act(m, "Salir", quit_all, "Ctrl+Q")
        # botón Exportar de arriba: siempre despliega la lista de formatos (no hay formato predeterminado)
        em = QMenu(self.b_export)
        self._export_menu(em, shortcuts=False)
        self.b_export.setMenu(em)
        self.export_menu = em

        # Edición
        m = self._menu(mb, "&Edición")
        self.a_undo = self._act(m, "Deshacer", self.undo, "Ctrl+Z", name="deshacer", short="Deshacer")
        self.a_redo = self._act(m, "Rehacer", self.redo, ["Ctrl+Y", "Ctrl+Shift+Z"], name="rehacer", short="Rehacer")
        m.addSeparator()
        self._act(m, "Cortar", self.cut, "Ctrl+X", name="cortar", short="Cortar")
        self._act(m, "Copiar", self.copy, "Ctrl+C", name="copiar", short="Copiar")
        self._act(m, "Pegar", self.paste, "Ctrl+V", name="pegar", short="Pegar")
        self._act(m, "Borrar (tramo marcado o cuadro actual)", self.delete, ["Del", "Backspace"], name="borrar", short="Borrar")
        m.addSeparator()
        self._act(m, "Recortar a la selección", self.trim_to_selection, "Ctrl+T", name="recortar", short="Recortar")
        m.addSeparator()
        self._build_rotate_menu(m)
        m.addSeparator()
        self._act(m, "Marcar entrada", self.mark_in, "I", name="entrada", short="Entrada")
        self._act(m, "Marcar salida", self.mark_out, "O", name="salida", short="Salida")
        self._act(m, "Seleccionar todo", self.select_all, "Ctrl+A")
        self._act(m, "Quitar selección", self.clear_selection, "Ctrl+D")

        # Reproducción
        m = self._menu(mb, "&Reproducción")
        self._act(m, "Play / pausa", self.toggle_play, "Space")
        self.a_loop = self._act(m, "Loop", self.toggle_loop, "Ctrl+L", checkable=True, name="loop", short="Loop")
        sp = self._menu(m, "Velocidad")
        self.speed_actions = QActionGroup(self)
        for s in SPEEDS:
            a = QAction(f"{int(s * 100)} %", self, checkable=True)
            a.triggered.connect(lambda _=False, v=s: self.set_speed(v))
            self.speed_actions.addAction(a)
            sp.addAction(a)
            if s == 1.0:
                a.setChecked(True)
        sp.addSeparator()
        self._act(sp, "Más lento", lambda: self.step_speed(-1), "[")
        self._act(sp, "Más rápido", lambda: self.step_speed(1), "]")
        m.addSeparator()
        self._act(m, "Cuadro siguiente", lambda: self.frame_step(1), "Right")
        self._act(m, "Cuadro anterior", lambda: self.frame_step(-1), "Left")
        self._act(m, "Adelantar 1 segundo", lambda: self.seek_rel(1), "Shift+Right")
        self._act(m, "Retroceder 1 segundo", lambda: self.seek_rel(-1), "Shift+Left")
        self._act(m, "Ir al principio", lambda: self.seek_abs(0), "Home")
        self._act(m, "Ir al final", lambda: self.seek_abs(max(0, self.doc.duration - 0.001)), "End")
        self._act(m, "Ir a la entrada", lambda: self.sel and self.seek_abs(self.sel[0] + 1e-3), "Shift+I")
        self._act(m, "Ir a la salida", lambda: self.sel and self.seek_abs(self.doc.cut_before(self.sel[1] - 1e-3)
                                                                          + 1e-3), "Shift+O")
        m.addSeparator()
        self._act(m, "Reproducir todas las ventanas a la vez", play_all_windows, ["Ctrl+Return", "Ctrl+Enter"], name="todas", short="Todas")

        # Ver
        m = self._menu(mb, "&Ver")
        self._act(m, "Acercar", lambda: self.video.set_zoom(self.video.zoom + 0.5), ["+", "Ctrl+="], name="zoom_mas", short="Zoom +")
        self._act(m, "Alejar", lambda: self.video.set_zoom(self.video.zoom - 0.5), ["-", "Ctrl+-"], name="zoom_menos", short="Zoom −")
        self._act(m, "Sin zoom", self.video.reset_zoom, ["0", "Ctrl+0"], name="sin_zoom", short="Sin zoom")
        m.addSeparator()
        self._act(m, "Ajustar la ventana al video", self._refit, "Ctrl+1")
        self._act(m, "Pantalla completa", self.toggle_fullscreen, ["F", "Ctrl+F"], name="pantalla", short="Pantalla")
        self._act(m, "Salir de pantalla completa / quitar selección", self._escape, "Escape")
        m.addSeparator()
        self.a_icons = self._act(m, "Mostrar los íconos de arriba", lambda: self.set_icons_visible(not self._icons_on),
                                 "A", checkable=True, sid="iconos")
        self.a_pin = QAction(_("Fijar las barras") + _("\tAlt"), self, checkable=True)
        self.a_pin.triggered.connect(self.toggle_pin)
        m.addAction(self.a_pin)

        # Dibujos (2.0)
        m = self._menu(mb, "&Dibujos")
        self.a_draw = self._act(m, "Modo dibujo", self.toggle_draw_mode, "Tab", checkable=True, name="dibujar",
                                short="Dibujar", sid="modo_dibujo")
        self.a_notes = self._act(m, "Panel de notas", self.toggle_notes, "N", checkable=True, name="notas",
                                 short="Notas", sid="panel_notas")
        self.a_palette = self._act(m, "Herramientas de dibujo", self.toggle_palette, checkable=True,
                                   sid="paleta_dibujo")
        self._act(m, "Dibujo siguiente", lambda: self.jump_drawing(1), "Ctrl+Right", sid="dibujo_sig")
        self._act(m, "Dibujo anterior", lambda: self.jump_drawing(-1), "Ctrl+Left", sid="dibujo_ant")
        self._act(m, "Borrar el dibujo de este cuadro", self.delete_drawing_current, sid="borrar_dibujo")
        m.addSeparator()
        self._act(m, "Exportar sólo los dibujos…", self.export_drawings_file, sid="exportar_dibujos")
        self._act(m, "Importar dibujos…", self.import_drawings_file, sid="importar_dibujos")

        # Sonido
        m = self._menu(mb, "&Sonido")
        self.a_mute = self._act(m, "Silenciar", self.toggle_mute, "M", checkable=True, sid="silenciar")
        self._act(m, "Subir volumen", lambda: self.vol.setValue(self.vol.value() + 10), "Up", sid="vol_mas")
        self._act(m, "Bajar volumen", lambda: self.vol.setValue(self.vol.value() - 10), "Down", sid="vol_menos")
        m.addSeparator()
        self._act(m, "Ecualizador y desfase…", show_eq_dialog, sid="ecualizador")

        # Ayuda
        m = self._menu(mb, "A&yuda")
        self._act(m, "Atajos de teclado", self.show_help, "F1", name="atajos", short="Atajos")
        self.tutorial_menu = self._build_tutorial_menu(m)
        self._act(m, "Abrir la carpeta de preferencias y registros", open_prefs_folder, sid="carpeta_prefs")
        self._act(m, "Acerca de FiruPlayer", self.show_about, sid="acerca_de_firu_player")
        self._build_toolbar()
        self.apply_prefs()

    def _popup_tutorial_menu(self):
        self.tutorial_menu.popup(QCursor.pos())

    def _build_tutorial_menu(self, parent: QMenu) -> QMenu:
        """Ayuda → Tutorial y configuración inicial: el asistente completo y una lección corta por tema."""
        import bienvenida
        tm = self._menu(parent, "Tutorial y configuración inicial")
        tm.setProperty("group_es", "Ayuda")
        self._act(tm, "Asistente de configuración inicial…", self.show_tutorial, sid="tutorial_asistente")
        tm.addSeparator()
        for sid, label, steps in bienvenida.LESSONS:
            self._act(tm, label, lambda _c=False, s=steps: self.show_lesson(s), sid=sid)
        return tm

    def _build_rotate_menu(self, edit_menu: QMenu):
        """Edición → Girar, espejar y recortar (y el mismo menú en el botón de los íconos). Todas las acciones tienen su atajo
        editable en Preferencias → Atajos."""
        gm = self._menu(edit_menu, "Girar, espejar y recortar")
        gm.setProperty("group_es", "Edición")
        self.rotate_menu = gm
        self._act(gm, "Girar a la derecha", lambda: self.transform("girar", 90), "Ctrl+R", sid="girar_derecha")
        self._act(gm, "Girar a la izquierda", lambda: self.transform("girar", -90), "Ctrl+Shift+R", sid="girar_izquierda")
        self._act(gm, "Espejo horizontal", lambda: self.transform("espejo_h"), "Ctrl+H", sid="espejo_horizontal")
        self._act(gm, "Espejo vertical", lambda: self.transform("espejo_v"), "Ctrl+Shift+H", sid="espejo_vertical")
        self._act(gm, "Ángulo…", lambda: self.rotate_angle(False), sid="girar_angulo")
        self._act(gm, "Restablecer el giro", lambda: self.transform("restablecer"), sid="girar_restablecer")
        gm.addSeparator()
        self._act(gm, "Recortar bordes…", self.crop_dialog, sid="recortar_bordes")      # 3.6
        gm.addSeparator()
        dm = self._menu(gm, "Desde el cabezal hasta el final")
        dm.setProperty("group_es", "Edición")
        self._act(dm, "Desde el cabezal: girar a la derecha", lambda: self.transform("girar", 90, True), sid="desde_girar_derecha")
        self._act(dm, "Desde el cabezal: girar a la izquierda", lambda: self.transform("girar", -90, True), sid="desde_girar_izquierda")
        self._act(dm, "Desde el cabezal: espejo horizontal", lambda: self.transform("espejo_h", 0, True), sid="desde_espejo_horizontal")
        self._act(dm, "Desde el cabezal: espejo vertical", lambda: self.transform("espejo_v", 0, True), sid="desde_espejo_vertical")
        self._act(dm, "Desde el cabezal: ángulo…", lambda: self.rotate_angle(True), sid="desde_girar_angulo")
        self._act(dm, "Desde el cabezal: restablecer el giro", lambda: self.transform("restablecer", 0, True), sid="desde_girar_restablecer")
        ma = gm.menuAction()                      # el mismo menú, como botón de la barra de íconos
        ma.setIcon(icon("girar"))
        ma.setIconText(_("Girar"))
        self.acts["girar"] = ma

    def transform_scope(self, from_playhead: bool = False) -> tuple[float, float]:
        """A qué se aplica girar o espejar: desde el cabezal hasta el final (si se pidió), la selección I–O si hay, o toda
        la película."""
        if from_playhead:
            return self.doc.cut_before(self.position()), self.doc.duration
        if self.sel:
            return self.sel[0], self.sel[1]
        return 0.0, self.doc.duration

    def transform(self, op: str, arg: float = 0.0, from_playhead: bool = False) -> bool:
        """Girar / espejar / restablecer lo que corresponda. Un solo paso de deshacer. True si cambió algo."""
        if self.doc.empty:
            return False
        a, b = self.transform_scope(from_playhead)
        if b - a < 1e-6:
            return False
        if self.doc.transform_preview(a, b, op, arg) == self.doc.segments:
            return False                         # 0°, 360°, o ya estaba así: no hace nada ni deja un paso
        free = any(quarter_turns(sg.rot) is None for sg in self.doc.transform_preview(a, b, op, arg))
        if free and not self._ask_corners():
            return False
        keep = False
        if self.doc.transform_changes_size(a, b, op, arg):
            keep = self._ask_rotate_size(a, b, op, arg)
            if keep is None:
                return False
        before = self.doc.frame_size()
        t = self.position()
        self.notes.flush()
        if not self.doc.change_transform(a, b, op, arg, fit=self.fit_mode(), keep_canvas=bool(keep)):
            return False
        self._after_transform(t, before)
        return True

    def _ask_corners(self) -> bool:
        """Ángulo libre: ¿bordes negros o agrandar para llenar? (una vez por edición; Preferencias → Edición)."""
        if self.doc.corners:
            return True
        mode = self.doc.no_ask.get("rot_corners") or pref("rot_corners", "negro")
        if mode == "preguntar":
            dlg = ask(self, _("Con un ángulo que no es de 90°, las esquinas quedan vacías. ¿Qué hago?"),
                      [("negro", _("Bordes negros (no se recorta nada)")), ("llenar", _("Agrandar para llenar el marco"))],
                      detail=_("Con «llenar» se pierde un poco de imagen en los costados."), pref_tab=_("Edición"),
                      doc_option=True)
            if dlg is None:
                return False
            mode = dlg.choice
            if dlg.remember_doc:
                self.doc.no_ask["rot_corners"] = mode
            if dlg.remember_pref and STORE:
                STORE.data["rot_corners"] = mode
                STORE.save()
        self.doc.corners = mode if mode in ("negro", "llenar") else "negro"
        return True

    def _ask_rotate_size(self, a: float, b: float, op: str, arg: float):
        """Girar cambia el tamaño de la película: ¿seguir al primer tramo o mantener el actual? True = mantener,
        False = seguir, None = cancelado."""
        mode = self.doc.no_ask.get("rot_size") or pref("rot_size", "preguntar")
        if mode == "preguntar":
            W, H = self.doc.full_size()
            n = self.doc.first_size(self.doc.transform_preview(a, b, op, arg))
            dlg = ask(self, tr("Al girar, la película pasa de {w}×{h} a {w2}×{h2}. ¿Qué hago?", w=W, h=H, w2=n[0], h2=n[1]),
                      [("seguir", _("Seguir al primer tramo (la ventana cambia de forma)")),
                       ("mantener", _("Mantener el tamaño actual (con bordes negros)"))],
                      detail=_("Si hay más tramos, siempre entran sin recortar ni estirar."), pref_tab=_("Edición"),
                      doc_option=True)
            if dlg is None:
                return None
            mode = dlg.choice
            if dlg.remember_doc:
                self.doc.no_ask["rot_size"] = mode
            if dlg.remember_pref and STORE:
                STORE.data["rot_size"] = mode
                STORE.save()
        return mode == "mantener"

    def _after_transform(self, t: float, size_before: tuple[int, int]):
        self._watch_sources()
        if self.video.zoom > 0:
            self.video.reset_zoom()
        self.reload(t, play=False)
        self._fit_window_to_change(size_before, self.doc.frame_size())
        self._after_drawing_change()
        self._update_title()

    def rotate_angle(self, from_playhead: bool = False):
        """Ángulo… : gira DE MÁS (relativo) los grados que se escriban, con vista previa en vivo."""
        if self.doc.empty:
            return
        dlg = AngleDialog(self, from_playhead)
        if dlg.exec() == QDialog.Accepted and dlg.value():
            self.transform("girar", dlg.value(), from_playhead)
        else:
            self._apply_video_filters()

    def preview_angle(self, deg: float, from_playhead: bool = False):
        """Vista previa del ángulo en la pantalla, sin tocar la edición (la película no cambia de tamaño)."""
        try:
            a, b = self.transform_scope(from_playhead)
            d2 = Doc()
            d2.segments = self.doc.transform_preview(a, b, "girar", deg)
            d2.canvas = self.doc.full_size()
            d2.crop = self.doc.crop
            d2.corners = self.doc.corners or pref("rot_corners", "negro")
            if d2.corners not in ("negro", "llenar"):
                d2.corners = "negro"
            vf = d2.screen_filter(self.fit_mode())
            self.player["vf"] = f"lavfi=[{vf}]" if vf else ""
        except (SystemError, ValueError, TypeError) as e:
            print("[vista previa]", e, file=sys.stderr)

    # --- 3.6: recortar bordes ---
    def crop_dialog(self):
        if self.doc.empty:
            return
        from recorte import CropDialog
        W, H = self.doc.full_size()
        if not (W and H):
            return
        self.notes.flush()
        self.player.pause = True
        self.preview_crop(self.doc.crop)
        dlg = CropDialog(W, H, self.doc.crop, self)
        dlg.preview.connect(self.preview_crop)
        trace("recortar bordes: abro la ventanita", f"{W}x{H}", self.doc.crop, self._where())
        if dlg.exec() == QDialog.Accepted:
            self.set_crop(dlg.value())
        else:
            self.end_crop_preview()

    def set_crop(self, crop) -> bool:
        before = self.doc.full_size() if self.layer.crop_preview else self.doc.frame_size()   # lo que se está viendo
        t = self.position()
        if not self.doc.change_crop(crop):
            self.end_crop_preview()
            return False
        self.layer.crop_preview = None
        self._layout_stage()
        trace("recortar bordes:", self.doc.crop or "sin recorte", "queda", self.doc.frame_size(), self._where())
        self._after_transform(t, before)
        return True

    def preview_crop(self, crop):
        """Vista previa del recorte en la pantalla, sin tocar la edición. 3.7: se ve la película entera, siempre del mismo
        tamaño, y la capa oscurece lo que se saca (antes mpv mostraba sólo lo que quedaba, agrandado)."""
        W, H = self.doc.full_size()
        if not (W and H):
            return
        if self.layer.crop_preview is None and self.doc.crop:      # ya estaba recortada: mostrarla entera
            try:
                d2 = Doc()
                d2.segments = self.doc.segments
                d2.canvas = self.doc.canvas
                d2.corners = self.doc.corners
                vf = d2.screen_filter(self.fit_mode())
                self.player["vf"] = f"lavfi=[{vf}]" if vf else ""
            except (SystemError, ValueError, TypeError) as e:
                print("[vista previa]", e, file=sys.stderr)
            self._fit_window_to_change(self.doc.frame_size(), (W, H))
        first = self.layer.crop_preview is None
        self.layer.crop_preview = (W, H, self.doc.crop, crop_values(W, H, *crop) if crop else None)
        if first:
            self._layout_stage()
        self.layer.update()

    def end_crop_preview(self):
        """Se canceló el recorte (o quedó igual): la imagen y la ventana vuelven a como estaban."""
        if self.layer.crop_preview is None:
            return
        self.layer.crop_preview = None
        self._apply_video_filters()
        self._fit_window_to_change(self.doc.full_size(), self.doc.frame_size())
        self._layout_stage()
        self.layer.update()

    def show_export_menu(self):
        """Ctrl+E: la lista de formatos, la misma del botón Exportar."""
        if self.doc.empty:
            return
        self._show_overlay()
        if self.b_export.isVisible():
            self.b_export.showMenu()
        else:
            self.export_menu.exec(QCursor.pos())

    def refresh_theme(self):
        """Volver a dibujar los íconos con el color del tema actual (claro / oscuro)."""
        for name, a in self.acts.items():
            a.setIcon(icon(name))
        for m in (self.export_menu, getattr(self, "file_export_menu", None)):
            if m is None:
                continue
            for a in m.actions():
                t = a.text()
                for key, (label, _e) in PRESETS.items():
                    if t.startswith(_(label)):
                        a.setIcon(icon(EXPORT_ICONS[key]))
                if t.startswith(_("Más formatos…")):
                    a.setIcon(icon("exportar"))
        self._bar_icons()
        self.timeline.update()
        self.welcome.refresh()

    def apply_prefs(self):
        """Atajos, textos y ventana según Preferencias."""
        self.apply_shortcuts()
        self.layer.mark = pref("draw_mark", "borde")
        self.layer.update()
        if hasattr(self, "stage") and bool(pref("window_frame", False)) == self._frameless:
            self._apply_frame()
        if hasattr(self, "stage"):
            self._layout_stage()

    def _refresh_tooltips(self):
        """Tooltips de la barra de íconos con el atajo actual de cada acción."""
        if not hasattr(self, "toolbar"):
            return
        for name, a in self.acts.items():
            w = self.toolbar.widgetForAction(a)
            if w is None:
                continue
            keys = a.shortcut().toString(QKeySequence.NativeText)
            tip = a.text().replace("…", "")
            if name == "guardar":
                tip = _("Guardar: dibujos, notas y cortes, sin tocar los originales")
                w.setToolTip(f"{tip}  ({keys})" if keys else tip)
                continue
            w.setToolTip(f"{tip}  ({keys})" if keys else tip)

    def _build_toolbar(self):
        tb = QToolBar(_("Herramientas"), self)
        tb.setObjectName("tools")
        tb.setMovable(False)
        tb.setFloatable(False)
        tb.setIconSize(QSize(20, 20))
        tb.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        tb.setContextMenuPolicy(Qt.PreventContextMenu)
        # (Exportar está arriba, en el renglón del nombre; + y − del zoom siguen con las teclas)
        groups = [["abrir", "guardar", "deshacer", "rehacer"],
                  ["entrada", "salida", "borrar", "recortar", "girar", "copiar", "pegar"],
                  ["loop", "todas"],
                  ["dibujar"],                  # 3.4: las notas se abren con la flechita del borde derecho
                  ["sin_zoom"],
                  ["atajos"]]
        for i, g in enumerate(groups):
            if i:
                tb.addSeparator()
            for name in g:
                a = self.acts[name]
                tb.addAction(a)
                w = tb.widgetForAction(a)
                w.setFocusPolicy(Qt.NoFocus)
                if name == "girar":
                    w.setPopupMode(QToolButton.InstantPopup)
        tb.setIconSize(QSize(18, 18))
        self.top_layout.addWidget(tb)
        self.toolbar = tb
        tb.setVisible(self._icons_on)
        self._refresh_tooltips()

    def _export_menu(self, menu: QMenu, shortcuts=True):
        for key, (label, _ext) in PRESETS.items():
            menu.addAction(icon(EXPORT_ICONS[key]), _(label) + "…", lambda k=key: self.export(k))
        menu.addSeparator()
        mf = menu.addAction(icon("exportar"), _("Más formatos…") + "  " +
                            _("(MOV, MKV, WebM, AVI, MXF, GIF, imágenes, solo audio…)"), self.export_custom)
        if shortcuts:
            self.addAction(mf)
            self._register(mf, "mas_formatos", "Ctrl+Shift+E", self.file_export_menu, "Más formatos…")
            menu.addSeparator()
            d = QAction(_("Elegir el formato…"), self)
            d.triggered.connect(self.show_export_menu)
            menu.addAction(d)
            self.addAction(d)
            self._register(d, "exportar_pred", "Ctrl+E", self.file_export_menu, "Elegir el formato…")

    def _fill_recent(self):
        self.recent_menu.clear()
        files = STORE.recent() if STORE else []
        if not files:
            a = self.recent_menu.addAction(_("(vacío)"))
            a.setEnabled(False)
        for f in files:
            self.recent_menu.addAction(Path(f).name, lambda p=f: self.open_paths([p])).setToolTip(f)

    # ============================================================ abrir archivos
    def open_dialog(self):
        start = ""
        if self.doc.file:
            start = str(Path(self.doc.file).parent)
        elif STORE and STORE.recent():
            start = str(Path(STORE.recent()[0]).parent)
        files = ask_open_files(self, _("Abrir video"), start, video_filter())
        if files:
            self.open_paths(files)

    def open_paths(self, files: list[str]):
        """Abrir: si esta ventana está vacía usa ésta; si no, una ventana nueva por archivo."""
        files = [f for f in files if f and os.path.isfile(f)]
        for i, f in enumerate(files):
            target = self if (i == 0 and self.doc.empty) else new_window(near=self)
            target.load_path(f)
            target.show()

    def load_path(self, path: str) -> bool:
        """Cargar un video o una edición en esta ventana (reemplaza lo que haya). Una imagen sola abre en la
        ventana vacía como si se la soltara (pregunta cps y duración)."""
        if is_image(path):
            if not self.doc.empty:
                if not self._confirm_discard(after=lambda: self.load_path(path)):
                    return False
                self.set_draw_mode(False)
                self.doc = Doc()
                self.reload(0.0)
            self.insert_paths([path])
            if STORE and not self.doc.empty:
                STORE.add_recent(path)
            return not self.doc.empty
        try:
            if path.lower().endswith(EDIT_EXTS):
                doc, missing = Doc.load_edit(path)
                if missing:
                    QMessageBox.warning(self, APP_NAME, _("No encontré estos archivos de la edición:\n\n")
                                        + "\n".join(missing))
            else:
                doc = Doc()
                doc.segments = [segment_for_file(path)]
                doc.file = os.path.abspath(path)
                att = read_firu_attachment(path)        # 3.2: .mkv guardado por FiruPlayer: trae los dibujos
                if att:
                    try:
                        _meta, items = DB.importar(att)
                        for k, d in items:
                            key = doc.key_at_frame(k)
                            if key is not None and not d.vacio:
                                doc.drawings[key] = d
                        doc.firu_mkv = True
                    except DB.FormatoError as e:
                        trace("abre: no pude leer los dibujos del mkv", repr(e))
        except (OSError, ProbeError, ValueError, KeyError) as e:
            QMessageBox.warning(self, APP_NAME, tr('No pude abrir {a0}:\n\n{a1}', a0=Path(path).name, a1=e))
            return False
        self.doc = doc
        self.sel = None
        self.sized = False
        self._drop_recovery()
        self._draw_state = None
        if STORE:
            STORE.add_recent(path)
        self.loop_on = STORE.loop_for(self.doc_key()) if STORE else False
        self.video.reset_zoom()
        self._watch_sources()
        trace("abre", path, f"fps={doc.segments[0].fps if doc.segments else '?'} dur={doc.duration:.2f}",
              f"dibujos={len(doc.drawings)}" if doc.drawings else "")
        self.reload(0.0, play=bool(pref("play_on_open", False)))
        if doc.drawings:
            self._after_drawing_change()
            doc.drawings_dirty = False
            self._drop_recovery()
        return True

    def append_paths(self, files: list[str]):
        """Sumar videos al final de la línea de tiempo."""
        self.insert_paths(files, at_end=True)

    # --- imágenes que se sueltan (REQ-B3-01) ---
    def _ask_image_fps(self, one_image: bool) -> tuple[float, int | None] | None:
        """Imágenes en una ventana vacía: cps de la película (y con una sola imagen, también su duración, en la
        misma ventana). Devuelve (cps, cuadros o None) o None si se canceló."""
        fixed_fps = pref("img_fps", "preguntar")
        need_fps = fixed_fps == "preguntar" and "img_fps" not in self.doc.no_ask
        fps = float(self.doc.no_ask.get("img_fps") or (fixed_fps if fixed_fps != "preguntar" else 24) or 24)
        frames = None
        need_dur = one_image and self._image_frames_fixed(fps) is None
        if not need_fps and not need_dur:
            return fps, (self._image_frames_fixed(fps) if one_image else None)
        nums = []
        if need_fps:
            nums.append(dict(label=_("Cuadros por segundo"), value=fps, min=1, max=240, decimals=3, step=1))
        if need_dur:
            nums.append(self._dur_spin())
        text = (_("¿A cuántos cuadros por segundo va la película?") if not need_dur else
                _("¿A cuántos cuadros por segundo va la película y cuánto dura la imagen?"))
        dlg = ask(self, text, [("ok", _("Aceptar"))], pref_tab=_("Edición"), doc_option=True, numbers=nums)
        if dlg is None:
            return None
        vals = list(dlg.values)
        if need_fps:
            fps = float(vals.pop(0))
            if dlg.remember_pref and STORE:
                STORE.data["img_fps"] = fps
            if dlg.remember_doc:
                self.doc.no_ask["img_fps"] = fps
        if need_dur:
            frames = self._remember_dur(dlg, vals.pop(0), fps)
        elif one_image:
            frames = self._image_frames_fixed(fps)
        if STORE and dlg.remember_pref:
            STORE.save()
        return fps, frames

    def _dur_spin(self) -> dict:
        unit = pref("img_unit", "cuadros")
        if unit == "segundos":
            return dict(label=_("Duración"), value=1, min=0.01, max=3600, decimals=2, step=0.5, suffix=_("segundos"))
        return dict(label=_("Duración"), value=1, min=1, max=100000, decimals=0, suffix=_("cuadros"))

    def _to_frames(self, v: float, fps: float) -> int:
        if pref("img_unit", "cuadros") == "segundos":
            return max(1, int(round(v * fps)))
        return max(1, int(round(v)))

    def _image_frames_fixed(self, fps: float | None = None) -> int | None:
        """Duración fija de una imagen (Preferencias o «en esta edición»), en cuadros; None = preguntar."""
        fps = fps or self._fps()
        if "img_one" in self.doc.no_ask:
            return max(1, int(self.doc.no_ask["img_one"]))
        v = pref("img_one", "preguntar")
        if v == "preguntar":
            return None
        try:
            return self._to_frames(float(v), fps)
        except (TypeError, ValueError):
            return None

    def _remember_dur(self, dlg: "AskDialog", v: float, fps: float) -> int:
        frames = self._to_frames(v, fps)
        if dlg.remember_pref and STORE:
            STORE.data["img_one"] = v
            STORE.save()
        if dlg.remember_doc:
            self.doc.no_ask["img_one"] = frames
        return frames

    def _ask_image_frames(self, name: str, fps: float, text: str | None = None) -> int | None:
        fixed = self._image_frames_fixed(fps)
        if fixed is not None:
            return fixed
        if not text:
            text = (tr("¿Cuántos cuadros dura «{name}»?", name=name) if pref("img_unit", "cuadros") == "cuadros"
                    else tr("¿Cuánto dura «{name}»?", name=name))
        dlg = ask(self, text, [("ok", _("Aceptar"))], pref_tab=_("Edición"), doc_option=True, numbers=[self._dur_spin()])
        if dlg is None:
            return None
        return self._remember_dur(dlg, dlg.values[0], fps)

    def _image_segments(self, files: list[str], fps: float, frames_one: int | None) -> list[Segment] | None:
        """Tramos para las imágenes soltadas (en el orden en que vienen). None = se canceló."""
        images = [f for f in files if is_image(f)]
        only_images = len(images) == len(files)
        many = pref("img_many", "uno") if (len(images) > 1 and only_images) else "uno"
        out, once = [], None
        if len(images) == 1 and only_images:
            n = frames_one if frames_one is not None else self._ask_image_frames(Path(images[0]).name, fps)
            if n is None:
                return None
            return [image_segment(images[0], n, fps)]
        if many == "una_vez":
            once = self._ask_image_frames("", fps, tr("¿Cuántos cuadros dura cada una de las {n} imágenes?",
                                                       n=len(images)))
            if once is None:
                return None
        for f in images:
            if many == "una_por_una":
                n = self._ask_image_frames(Path(f).name, fps)
                if n is None:
                    return None
            else:
                n = once or 1
            out.append(image_segment(f, n, fps))
        return out

    def _check_fit(self, new: list[Segment]) -> bool:
        """Si algo soltado es de otro tamaño y Preferencias dice «preguntar»: qué hacer. False = se canceló."""
        if pref("fit", "encajar") != "preguntar" or "fit" in self.doc.no_ask:
            return True
        test = Doc()
        test.segments = list(self.doc.segments) + list(new)
        if not test.mixed_sizes():
            return True
        W, H = test.frame_size()
        opts = [("encajar", _("Encajar sin agrandar")), ("encajar_agrandando", _("Encajar agrandando")),
                ("estirar", _("Estirar")), ("llenar", _("Llenar recortando"))]
        dlg = ask(self, tr("Hay videos o imágenes de otro tamaño que la película ({w}×{h}). ¿Qué hago?", w=W, h=H),
                  opts, detail=_("«Encajar» no recorta ni deforma: deja bordes negros."), pref_tab=_("Edición"),
                  doc_option=True)
        if dlg is None:
            return False
        self.doc.fit = dlg.choice
        if dlg.remember_doc:
            self.doc.no_ask["fit"] = dlg.choice
        if dlg.remember_pref and STORE:
            STORE.data["fit"] = dlg.choice
            STORE.save()
        return True

    def fit_mode(self) -> str:
        m = self.doc.no_ask.get("fit") or self.doc.fit or pref("fit", "encajar")
        return m if m in FIT_MODES else "encajar"

    def insert_paths(self, files: list[str], at_end: bool = False):
        """Soltar videos o imágenes sobre la ventana: parado en el primer cuadro van al principio de todo; en el
        último, al final; si no, justo DESPUÉS del cuadro actual. Entra exactamente lo que se suelta (no se mira
        el nombre ni la carpeta)."""
        files = [f for f in files if f]
        if not files:
            return
        was_empty = self.doc.empty
        images = [f for f in files if is_image(f)]
        if len(images) > 1 and len(images) == len(files):     # sólo imágenes: en orden natural de nombre
            files = sorted(files, key=natural_key)
        frames_one = None
        if images and was_empty:
            r = self._ask_image_fps(len(images) == 1 and len(files) == 1)
            if r is None:
                return
            fps, frames_one = r
        else:
            fps = self.doc.image_fps() or self._fps()      # todas las imágenes de la película a los mismos cps
        new = []
        img_segs = None
        if images:
            try:
                img_segs = self._image_segments(files, fps, frames_one)
            except (OSError, ProbeError) as e:
                QMessageBox.warning(self, APP_NAME, tr("No pude agregar las imágenes:\n\n{e}", e=e))
                return
            if img_segs is None:
                return
        it = iter(img_segs or [])
        for f in files:
            if is_image(f):
                new.append(next(it))
                continue
            try:
                new.append(segment_for_file(f))
            except (OSError, ProbeError) as e:
                QMessageBox.warning(self, APP_NAME, tr("No pude agregar {name}:\n\n{e}", name=Path(f).name, e=e))
        if not new:
            return
        if was_empty and len(new) == 1 and not new[0].image:
            self.load_path(new[0].path)
            return
        if not self._check_fit(new):
            return
        if was_empty or at_end:
            k = self.doc.global_frame(self.position()) if not was_empty else 0
            self.doc.change(self.doc.segments + new)
        else:
            pos = self.position()
            k = self.doc.global_frame(pos)
            if k == 0:
                cut = 0.0                               # en el primer cuadro: al principio de todo
                k = sum(sg.frame_count() for sg in new)  # el cabezal sigue sobre el mismo cuadro de antes
            elif k >= self.doc.total_frames() - 1:
                cut = self.doc.duration + 1             # en el último cuadro: al final
            else:
                cut = self.doc.cut_after(pos)           # el final del cuadro actual
            self.doc.change(self.doc.with_inserted(cut, new))
        if was_empty:
            self.sized = False
        self.sel = None
        self._watch_sources()
        self.reload(0.0 if was_empty else self.doc.time_of_global_frame(k), play=False if images else was_empty)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        files = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        files = [f for f in files if os.path.isfile(f)]
        edits = [f for f in files if f.lower().endswith(EDIT_EXTS)]
        media = [f for f in files if f not in edits]
        if edits:
            self.open_paths(edits)
        if media:
            if e.modifiers() & Qt.ControlModifier:      # Ctrl + soltar: cada uno en su ventana
                self.open_paths(media)
            else:
                self.insert_paths(media)                # principio / final / después del cuadro actual

    # ============================================================ reproducción
    def doc_key(self) -> str | None:
        return self.doc.edit_path or self.doc.file

    def position(self) -> float:
        try:
            return float(self.player.time_pos or 0.0)
        except Exception:
            return 0.0

    def reload(self, t: float, play: bool | None = None):
        """(Re)cargar la película en mpv, parándose en el tiempo t."""
        sync_forget(self, "(recarga)")
        url = self.doc.mpv_url()
        self._update_title()
        self._update_welcome()
        self._size_time_button()
        if url is None:
            self.cmd("stop")
            self.scrub_url = None
            try:
                self.scrub_player.command("stop")
            except SystemError:
                pass
            return
        if self.video.ctx is None:           # todavía no existe la superficie OpenGL
            self._queued = (url, t, bool(play))
            return
        if play is not None:
            self.player.pause = not play
        self._apply_video_filters()
        self._apply_audio()
        if self is _eq_window():
            _eq_refresh_file()               # 3.6: otro archivo en esta ventana: su desfase
        if THUMBS is not None:
            THUMBS.new_generation()
            self.prefetch_timer.start()
        self.player["start"] = f"{max(0.0, t):.6f}"
        self.player.play(url)
        if url != self.scrub_url:            # el reproductor de audio del scrubbing carga lo mismo
            self.scrub_url = url
            self.scrub_player.pause = True
            self.scrub_player.play(url)

    def _apply_video_filters(self):
        """Imágenes: a los cps de la película (mf-fps). Tamaños distintos: bordes negros sin agrandar (o lo que
        diga Preferencias); el filtro se pone sólo si hace falta, así un video común no hace trabajo de más."""
        try:
            self.player["mf-fps"] = self.doc.image_fps() or self._fps()
            vf = self.doc.screen_filter(self.fit_mode())      # giros y tamaños distintos (ver Doc.screen_filter)
            self.player["vf"] = f"lavfi=[{vf}]" if vf else ""
        except (SystemError, ValueError, TypeError) as e:
            print("[filtros]", e, file=sys.stderr)

    def _on_gl_ready(self):
        if self._queued:
            _url, t, play = self._queued
            self._queued = None
            self.reload(t, play)

    def _on_file_loaded(self):
        self.player["start"] = "none"
        self._apply_loop()

    def cmd(self, *args):
        try:
            self.player.command(*args)
        except SystemError:
            pass

    def at_end(self) -> bool:
        try:
            return bool(self.player.eof_reached)
        except Exception:
            return False

    def _video_clicked(self):
        """Clic en el video = play/pausa. El clic que sólo trae la ventana al frente no cuenta (se puede cambiar en
        Preferencias → Ventana)."""
        now = time.monotonic()
        if not pref("click_activates_play", False):
            # 3.1: Windows a veces avisa la activación DESPUÉS de apretar el botón; entonces el clic se reconoce
            # porque la ventana se activó con el botón apretado hace un instante.
            late = self._act_click_at and now - self._act_click_at < 0.6
            if self._swallow_press or late:
                self._swallow_press = False
                self._act_click_at = 0.0
                self._swallowed_at = now
                trace("clic que activa: no es play")
                return
            if now - self._swallowed_at < QApplication.doubleClickInterval() / 1000:
                self._swallowed_at = 0.0        # el segundo clic de un doble clic que empezó activando la ventana
                return
        self.toggle_play()

    def toggle_play(self):
        trace("play/pausa", self._where())
        sync_forget(self, "(play/pausa)")
        if self.doc.empty:
            self.open_dialog()
            return
        if self.draw_mode and self.player.pause:
            self.set_draw_mode(False)          # play vuelve al modo video
        if self.player.pause:
            pos = self.position()
            if self.loop_on and self.sel and not (self.sel[0] - EPS <= pos < self.sel[1] - 1e-3):
                self.seek_abs(self.sel[0] + 1e-3)
            elif self.at_end():
                self.seek_abs(0)
        self.player.pause = not self.player.pause

    def frame_step(self, direction: int):
        sync_forget(self, "(cuadro a cuadro)")
        if not self.doc.empty:
            k = self.doc.global_frame(self.position()) + direction
            self.cmd("frame-step" if direction > 0 else "frame-back-step")
            if pref("arrow_audio", False) and 0 <= k < self.doc.total_frames():
                self._audio_preview(self.doc.time_of_global_frame(k))   # el pedacito de audio de ese cuadro

    def seek_rel(self, s: float):
        sync_forget(self, "(salto)")
        if not self.doc.empty:
            self.cmd("seek", s, "relative+exact")

    def seek_abs(self, s: float):
        sync_forget(self, "(salto)")
        if not self.doc.empty:
            self.cmd("seek", max(0.0, s), "absolute+exact")

    def go_to_frame(self, k: int):
        self.seek_abs(self.doc.time_of_global_frame(max(0, k)))

    # --- loop ---
    def toggle_loop(self):
        if self.doc.empty:
            self._sync_loop_ui()
            return
        self.loop_on = not self.loop_on
        trace("loop", self.loop_on, self._where())
        if STORE:
            STORE.set_loop(self.doc_key(), self.loop_on)
        self._apply_loop()

    def _apply_loop(self):
        if self.loop_on and self.sel:
            self.player["loop-file"] = "no"
            self.player["ab-loop-a"] = self.sel[0] + 1e-4
            self.player["ab-loop-b"] = self.sel[1] - 1e-4
        elif self.loop_on and not self.doc.empty and not (self.doc.mpv_url() or "").startswith("edl://"):
            # 3.3: un archivo suelto se repite en el final del video, no del archivo (el audio o los capítulos pueden
            # durar unos ms más: con Ctrl+Enter cada vuelta sumaba desfase)
            self.player["loop-file"] = "no"
            self.player["ab-loop-a"] = 0.0
            self.player["ab-loop-b"] = max(0.0, self.doc.duration - 1e-4)
        else:
            self.player["ab-loop-a"] = "no"
            self.player["ab-loop-b"] = "no"
            self.player["loop-file"] = "inf" if self.loop_on else "no"
        self._sync_loop_ui()

    def _sync_loop_ui(self):
        self.b_loop.setChecked(self.loop_on)
        self.a_loop.setChecked(self.loop_on)

    # --- velocidad ---
    def set_speed(self, v: float):
        self.speed_base = v                    # 3.4: la elegida (la sincro la ajusta un poco y vuelve a ésta)
        self._sync_nudge = None
        self.player.speed = v
        i = SPEEDS.index(v)
        self.b_speed.setText(f"{int(v * 100)}%")
        self.speed_group.button(i).setChecked(True)
        self.speed_actions.actions()[i].setChecked(True)

    # --- volumen ---
    def _apply_vol_max(self):
        """3.6: el tope del volumen (Preferencias → Sonido: 150 %, 200 % o 300 %)."""
        top = int(pref("vol_max", 150) or 150)
        top = top if top in sonido.VOL_MAX_CHOICES else 150
        for p in (self.player, self.scrub_player):
            try:
                p["volume-max"] = top
            except Exception:
                pass
        self.vol.setRange(0, top)

    def audio_delay_ms(self) -> int:
        """3.6: el desfase que suena: el general más el de este archivo."""
        return sonido.clamp_delay(int(pref("audio_delay", 0) or 0) + int(self.doc.audio_delay or 0))

    def _apply_audio(self):
        """3.6: el ecualizador (uno para todas las ventanas) y el desfase, en mpv. El reproductor del arrastre no
        lleva desfase de mpv: toca desde t − desfase (ver _audio_preview)."""
        af = mpv_af(pref("eq"))
        if af != getattr(self, "_af_set", ""):
            for p in (self.player, self.scrub_player):
                try:
                    p["af"] = af
                except Exception as e:
                    trace("sonido: no pude poner el ecualizador", repr(e))
            self._af_set = af
        try:
            self.player["audio-delay"] = self.audio_delay_ms() / 1000.0
        except Exception as e:
            trace("sonido: no pude poner el desfase", repr(e))

    def set_volume(self, v: int):
        for p in (self.player, self.scrub_player):
            try:
                p.volume = v
            except Exception:
                pass
        self.vol.setToolTip(tr('Volumen: {a0} %  (↑ ↓)', a0=v))
        if STORE and STORE.data.get("volume") != v:
            STORE.data["volume"] = v
            self.vol_save_timer.start()

    def toggle_mute(self):
        on = not pref("mute", False)
        if STORE:
            STORE.data["mute"] = on
            STORE.save()
        for w in WINDOWS:
            w._apply_mute(on)

    def _apply_mute(self, on: bool):
        """`on` = el silencio general (M). Además, con «sólo la ventana activa» (3.1, de fábrica) las otras ventanas
        no suenan: dos copias del mismo audio, desfasadas unos milisegundos, se oyen con eco."""
        bg = bool(pref("audio_active_only", True)) and LAST_ACTIVE in WINDOWS and LAST_ACTIVE is not self
        for p, m in ((self.player, on or bg), (self.scrub_player, on)):
            try:
                if p.mute != m:
                    p.mute = m
            except Exception:
                pass
        self.a_mute.setChecked(on)
        self.b_mute.setToolTip(_("Volver a escuchar (M)") if on else _("Silenciar (M)"))
        self._bar_icons()

    def step_speed(self, d: int):
        cur = getattr(self, "speed_base", None) or self.player.speed or 1.0
        i = min(range(len(SPEEDS)), key=lambda k: abs(SPEEDS[k] - cur))
        self.set_speed(SPEEDS[max(0, min(len(SPEEDS) - 1, i + d))])

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showMaximized() if self._was_max else self.showNormal()
            if not self._was_max:          # si se fijaron las barras o los íconos en pantalla completa
                self._keep_video_size(self._fs_extra)
        else:
            self._was_max = self.isMaximized()
            self._fs_extra = self._bars_extra()
            if self.video.zoom > 0 and pref("zoom_fs", "mantener") == "sin_zoom":
                self.video.reset_zoom()
            self.showFullScreen()
        self._layout_stage()

    def toggle_maximized(self):
        if self.isFullScreen():
            return
        self.showNormal() if self.isMaximized() else self.showMaximized()

    # ========================================================= ventana y barras
    # Sin marco de Windows (salvo que se elija en Preferencias): arriba va una franja con el menú, el nombre y
    # minimizar / maximizar / cerrar. Las barras flotan encima del video y aparecen al pasar el mouse; con Alt
    # (o la chinche) quedan fijas, por fuera del video.
    def _apply_frame(self, first: bool = False):
        self._frameless = not bool(pref("window_frame", False))
        visible = self.isVisible()
        geo = self.geometry()
        state = self.windowState()
        flags = Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint | Qt.WindowSystemMenuHint
        if self._frameless:
            flags |= Qt.FramelessWindowHint
        else:
            flags |= Qt.WindowTitleHint
        self.setWindowFlags(flags)
        for w in (self.b_min, self.b_max, self.b_close, self.lbl_title):
            w.setVisible(self._frameless)
        if not first and visible:
            if state & (Qt.WindowMaximized | Qt.WindowFullScreen):
                self.setWindowState(state)
                self.show()
            else:
                self.setGeometry(geo)
                self.show()
        self._layout_stage()

    def showEvent(self, e):
        super().showEvent(e)
        if sys.platform == "win32" and self._frameless:
            try:      # Windows 11: esquinas redondeadas aunque no tenga marco
                import ctypes
                pref_round = ctypes.c_int(2)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(int(self.winId()), 33, ctypes.byref(pref_round), 4)
            except Exception:
                pass

    def _floating(self) -> bool:
        return (not self._pinned) or self.isFullScreen()

    def _layout_stage(self):
        if not hasattr(self, "stage"):
            return
        floating = self._floating()
        dark = self._bars_dark()
        if self.timeline.dark != dark:
            self.timeline.dark = dark
            self.timeline.update()
        fs = self.isFullScreen()               # en pantalla completa no hay menú ni botones de ventana (3.0 beta)
        self.mbar.setVisible(not fs)
        for w in (self.lbl_title, self.b_min, self.b_max, self.b_close):
            w.setVisible(self._frameless and not fs)
        for w in (self.top, self.bar):
            if w.property("floating") != floating or w.property("dark") != dark:
                w.setProperty("floating", floating)
                w.setProperty("dark", dark)
                w.style().unpolish(w)
                w.style().polish(w)
                for c in w.findChildren(QWidget):
                    c.style().unpolish(c)
                    c.style().polish(c)
                self._bar_icons()
        W, H = self.stage.width(), self.stage.height()
        pw = self._right_extra()
        lw = self._left_extra()                 # 3.4: la franja de la paleta, a la izquierda
        Wv = max(1, W - pw - lw)                # el panel de notas ocupa su franja (también en pantalla completa)
        self._fit_bar(Wv - (20 if floating else 0))
        th, bh = self.top.sizeHint().height(), self.bar.sizeHint().height()
        xs = self.export_strip.height() if self._exporting_here() else 0   # 3.6: la franja de exportar, abajo
        self.export_strip.setHidden(not xs)
        if xs:
            self.export_strip.setGeometry(lw, H - xs, Wv, xs)
        H -= xs
        if floating:
            self.video.setGeometry(lw, 0, Wv, H)
            self.top.setGeometry(0, 0, W, th)
            m = 10
            self.bar.setGeometry(lw + m, H - bh - m, Wv - 2 * m, bh)
            # (3.7: al elegir el recorte se esconden, así se ven los bordes de arriba y de abajo)
            show = (self._overlay_on or self.doc.empty or self.draw_mode) and self.layer.crop_preview is None
            self.top.setVisible(show)
            self.bar.setVisible(show)
            ny = th if show else 0
        else:
            self.top.setGeometry(0, 0, W, th)
            self.video.setGeometry(lw, th, Wv, max(1, H - th - bh))
            self.bar.setGeometry(lw, H - bh, Wv, bh)
            self.top.show()
            self.bar.show()
            ny = th
        self.layer.setGeometry(self.video.rect())
        self._place_subtitle()
        self.notes.setVisible(bool(pw))
        if pw:
            self.notes.setGeometry(lw + Wv, ny, pw, H - ny)
            self.notes.raise_()
        self.pal_strip.setVisible(bool(lw))
        if lw:
            self.pal_strip.setGeometry(0, ny, lw, H - ny)
            self.pal_strip.raise_()
        self.top.raise_()
        self.bar.raise_()
        if xs:
            self.export_strip.raise_()
        self._place_tabs()
        self.thumb.raise_()
        self.b_pin.setChecked(self._pinned)
        self.a_pin.setChecked(self._pinned)
        self._place_overlay()

    def _fit_bar(self, width: int):
        """Velocidades: un botón con la lista (de fábrica) o la barrita de botones (Preferencias → Ventana). Con la
        barrita, si la ventana es angosta pasa al botón."""
        barrita = pref("speed_ui", "boton") == "barrita"
        self.speed_box.setVisible(barrita)
        self.b_speed.setVisible(not barrita)
        if barrita and self.bar.minimumSizeHint().width() > width:
            self.speed_box.hide()
            self.b_speed.show()

    # --- volumen: barrita que aparece arriba del parlante ---
    def _vol_show(self):
        self.vol_hide_timer.stop()
        pop = self.vol_pop
        pop.adjustSize()
        p = self.b_mute.mapTo(self.stage, QPoint(self.b_mute.width() // 2, 0))
        x = max(2, min(self.stage.width() - pop.width() - 2, p.x() - pop.width() // 2))
        pop.move(x, max(0, p.y() - pop.height() - 2))
        pop.show()
        pop.raise_()

    def _vol_maybe_hide(self):
        gp = QCursor.pos()
        for w in (self.b_mute, self.vol_pop):
            if w.isVisible() and w.rect().contains(w.mapFromGlobal(gp)):
                self.vol_hide_timer.start()
                return
        if QApplication.mouseButtons() != Qt.NoButton and self.vol.isSliderDown():
            self.vol_hide_timer.start()
            return
        self.vol_pop.hide()

    def _vol_wheel(self, steps: float):
        if pref("vol_wheel", True):
            self.vol.setValue(int(round(self.vol.value() + 5 * steps)))
            self._vol_show()

    def _bars_dark(self) -> bool:
        """Barras oscuras: flotando siempre; fijas, gris oscuro salvo que se elija «colores de Windows»."""
        return self._floating() or pref("pinned_style", "gris") == "gris"

    def _bar_icons(self):
        """Íconos de las barras: blancos sobre las barras oscuras, del color del tema si no."""
        c = "#f0f0f4" if self._bars_dark() else None
        self.ic_play, self.ic_pause = icon("play", c), icon("pausa", c)
        self.ic_play_ov, self.ic_pause_ov = icon("play", "#ffffff"), icon("pausa", "#ffffff")
        for b, name, sz in ((self.b_back, "anterior", 16), (self.b_fwd, "siguiente", 16), (self.b_loop, "loop", 16),
                            (self.b_pin, "chinche", 16), (self.b_min, "minimizar", 14), (self.b_close, "cerrar", 14)):
            b.setIcon(icon(name, c))
            b.setIconSize(QSize(sz, sz))
        self.b_max.setIcon(icon("restaurar" if self.isMaximized() else "maximizar", c))
        self.b_max.setIconSize(QSize(13, 13))
        self.b_icons.setIcon(icon("arriba" if self._icons_on else "abajo", c))
        self.b_icons.setIconSize(QSize(15, 15))
        self.b_mute.setIcon(icon("silencio" if pref("mute", False) else "volumen", c))
        self.b_mute.setIconSize(QSize(17, 17))
        self.b_play.setIconSize(QSize(20, 20))
        self._play_state = None

    def toggle_pin(self):
        self._set_pinned(not self._pinned)

    def _set_pinned(self, on: bool):
        if on == self._pinned:
            self._layout_stage()
            return
        old_extra = self._bars_extra()
        self._pinned = on
        if STORE:
            STORE.data["bars_pinned"] = on
            STORE.save()
        self._overlay_on = True
        self._layout_stage()
        self._keep_video_size(old_extra)

    def set_icons_visible(self, on: bool):
        old_extra = self._bars_extra()
        self._icons_on = on
        if STORE:
            STORE.data["show_icons"] = on
            STORE.save()
        self.toolbar.setVisible(on)
        self.a_icons.setChecked(on)
        self._bar_icons()
        self._overlay_on = True
        self._layout_stage()
        self._keep_video_size(old_extra)

    def _right_extra(self) -> int:
        return NotesPanel.WIDTH if (self.notes_open and not self.doc.empty) else 0

    def _palette_width(self) -> int:
        if not self._pal_w:                       # fijo: así el video no se corre si cambia el alto de la ventana
            sb = self.pal_strip.verticalScrollBar().sizeHint().width()
            self._pal_w = self.palette.sizeHint().width() + sb + 2
        return self._pal_w

    def _left_extra(self) -> int:
        return self._palette_width() if (self.draw_mode and self.palette_open and not self.doc.empty) else 0

    def _panel_extra(self) -> int:
        """Ancho de los paneles laterales (notas a la derecha y, 3.4, paleta a la izquierda)."""
        return self._right_extra() + self._left_extra()

    def _apply_left_change(self, old: int):
        """3.4: la franja de la paleta apareció o desapareció: con la ventana normal, crece o se achica hacia la
        izquierda, así el video no se achica ni se mueve (si choca con el borde de la pantalla, se corre lo justo)."""
        d = self._left_extra() - old
        if not d:
            return
        if d < 0:                                 # se cierra: se deshace exactamente lo que se hizo al abrir
            shift, grow = self._pal_applied
            self._pal_applied = (0, 0)
            if (shift or grow) and not (self.isMaximized() or self.isFullScreen()):
                self.move(self.x() + shift, self.y())
                self.resize(max(self.minimumWidth(), self.width() - grow), self.height())
            return
        self._pal_applied = (0, 0)
        if self.isMaximized() or self.isFullScreen() or not self.isVisible():
            return
        x = self.x() - d
        scr = self.screen() or QApplication.primaryScreen()
        if scr is not None:
            x = max(scr.availableGeometry().left(), x)
        shift = self.x() - x
        w0 = self.width()
        self.move(x, self.y())
        self.resize(max(self.minimumWidth(), w0 + d), self.height())
        self._pal_applied = (shift, self.width() - w0)

    def toggle_palette(self):
        """Flechita izquierda o menú Dibujos → Herramientas de dibujo. En modo video entra al modo dibujo con la paleta
        abierta; en modo dibujo la abre o la cierra."""
        if self.doc.empty:
            self.a_palette.setChecked(False)
            return
        if not self.draw_mode:
            self.palette_open = True
            self.set_draw_mode(True)
            return
        self._set_palette_open(not self.palette_open)

    def _set_palette_open(self, on: bool):
        old = self._left_extra()
        self.palette_open = bool(on) and self.draw_mode
        trace("paleta", "abierta" if self.palette_open else "cerrada", self._where())
        self._apply_left_change(old)
        self._layout_stage()

    def _place_tabs(self):
        """Las flechitas en el medio de cada borde del video, apuntando según el panel esté abierto o cerrado."""
        if not hasattr(self, "tab_left") or not hasattr(self, "a_palette"):
            return
        self.a_palette.setChecked(self.draw_mode and self.palette_open)
        if self.doc.empty:
            self.tab_left.hide()
            self.tab_right.hide()
            return
        g = self.video.geometry()
        y = g.y() + max(0, (g.height() - EdgeTab.H) // 2)
        self.tab_left.move(g.x(), y)
        self.tab_right.move(g.x() + g.width() - EdgeTab.W, y)
        self.tab_left.set_open(self.draw_mode and self.palette_open)
        self.tab_right.set_open(self.notes_open)
        for t in (self.tab_left, self.tab_right):
            if t.isVisible():
                t.raise_()

    EDGE_ZONE = 56          # px desde el borde del video en que aparece la flechita

    def _edge_hover(self):
        """3.4: mostrar cada flechita sólo con el mouse cerca de su borde del video, sobre las barras o sobre ella."""
        if not hasattr(self, "tab_left"):
            return
        show_l = show_r = False
        if not self.doc.empty and self.isVisible() and not self.isMinimized():
            gp = QCursor.pos()
            p = self.stage.mapFromGlobal(gp)
            here = self.stage.rect().contains(p) and QApplication.topLevelAt(gp) is self
            if here:
                g = self.video.geometry()
                over_bars = any(w.isVisible() and w.geometry().contains(p) for w in (self.top, self.bar))
                in_rows = g.top() <= p.y() <= g.bottom()
                drawing = self.draw_mode and QApplication.mouseButtons() != Qt.NoButton
                show_l = (self.tab_left.isVisible() and self.tab_left.geometry().contains(p)) or (not drawing and (
                    over_bars or (in_rows and abs(p.x() - g.left()) < self.EDGE_ZONE)))
                show_r = (self.tab_right.isVisible() and self.tab_right.geometry().contains(p)) or (not drawing and (
                    over_bars or (in_rows and abs(p.x() - g.right()) < self.EDGE_ZONE)))
        for t, on in ((self.tab_left, show_l), (self.tab_right, show_r)):
            if t.isVisible() != on:
                t.setVisible(on)
                if on:
                    t.raise_()

    def _bars_extra(self) -> int:
        """Alto que ocupan las barras por fuera del video (0 si flotan). Sin contar la pantalla completa."""
        if not self._pinned:
            return 0
        return self.top.sizeHint().height() + self.bar.sizeHint().height()

    def _keep_video_size(self, old_extra: int):
        """Al fijar/soltar las barras o mostrar los íconos, el video mantiene su tamaño y la ventana se ajusta."""
        if self.isMaximized() or self.isFullScreen():
            return
        d = self._bars_extra() - old_extra
        if d:
            self.resize(self.width(), max(self.minimumSizeHint().height(), self.height() + d))

    def _start_move(self):
        if self.isMaximized() or self.isFullScreen():
            return
        h = self.windowHandle()
        if h is not None:
            h.startSystemMove()

    # --- mostrar / esconder las barras flotantes ---
    def _show_overlay(self):
        if not self._floating():
            return
        self.hide_timer.start(2500)
        if not self._overlay_on:
            self._overlay_on = True
            self._layout_stage()

    def _auto_hide(self):
        if not self._floating() or self.doc.empty or not self._overlay_on or self.draw_mode:
            return
        inside = self.rect().contains(self.mapFromGlobal(QCursor.pos()))
        over_bars = any(w.isVisible() and w.rect().contains(w.mapFromGlobal(QCursor.pos()))
                        for w in (self.top, self.bar, self.vol_pop))
        busy = (QApplication.activePopupWidget() is not None or self.scrubbing
                or QApplication.mouseButtons() != Qt.NoButton)
        paused = bool(self.player.pause) if not self.doc.empty else True
        if busy or over_bars or (inside and paused):
            self.hide_timer.start(2500)
            return
        self._overlay_on = False
        self.thumb.hide()
        self.vol_pop.hide()
        self._layout_stage()

    # --- bordes para agrandar la ventana sin marco ---
    def _edges_at(self, gp: QPoint):
        if not self._frameless or self.isMaximized() or self.isFullScreen():
            return Qt.Edges()
        p = self.mapFromGlobal(gp)
        m = 6
        e = Qt.Edges()
        if p.x() < m:
            e |= Qt.LeftEdge
        if p.x() >= self.width() - m:
            e |= Qt.RightEdge
        if p.y() < m:
            e |= Qt.TopEdge
        if p.y() >= self.height() - m:
            e |= Qt.BottomEdge
        return e

    def _edge_cursor_for(self, e):
        if (e & Qt.LeftEdge and e & Qt.TopEdge) or (e & Qt.RightEdge and e & Qt.BottomEdge):
            return Qt.SizeFDiagCursor
        if (e & Qt.RightEdge and e & Qt.TopEdge) or (e & Qt.LeftEdge and e & Qt.BottomEdge):
            return Qt.SizeBDiagCursor
        if e & (Qt.LeftEdge | Qt.RightEdge):
            return Qt.SizeHorCursor
        return Qt.SizeVerCursor

    def _set_edge_cursor(self, e):
        if e:
            cur = self._edge_cursor_for(e)
            if self._edge_cursor:
                QApplication.changeOverrideCursor(cur)
            else:
                QApplication.setOverrideCursor(cur)
                self._edge_cursor = True
        elif self._edge_cursor:
            QApplication.restoreOverrideCursor()
            self._edge_cursor = False

    def _owns(self, obj) -> bool:
        return isinstance(obj, QWidget) and obj.window() is self

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.KeyPress and ev.key() in (Qt.Key_Return, Qt.Key_Enter) and enter_confirms(obj):
            return True                          # 3.7
        if t == QEvent.MouseMove and self._owns(obj):
            self._show_overlay()
            if ev.buttons() == Qt.NoButton:
                on_btn = isinstance(obj, (QToolButton, QMenuBar))
                self._set_edge_cursor(Qt.Edges() if on_btn else self._edges_at(ev.globalPosition().toPoint()))
        elif t == QEvent.WindowActivate and obj is self:
            global LAST_ACTIVE
            if LAST_ACTIVE is not self:
                LAST_ACTIVE = self
                refresh_audio_focus()
            if QApplication.mouseButtons() & Qt.LeftButton:
                self._act_click_at = time.monotonic()
        elif t == QEvent.MouseButtonPress and self._owns(obj):
            self._swallow_press = (ev.button() == Qt.LeftButton and time.monotonic() - self._act_click_at < 0.5)
            self._act_click_at = 0.0
            self._alt_armed = False
            if ev.button() == Qt.LeftButton and not isinstance(obj, (QToolButton, QMenuBar)):
                e = self._edges_at(ev.globalPosition().toPoint())
                if e and self.windowHandle() is not None:
                    self.windowHandle().startSystemResize(e)
                    return True
        elif t == QEvent.ShortcutOverride and self._owns(obj):
            if ev.key() != Qt.Key_Alt:
                self._alt_armed = False      # Alt+letra que es un atajo: Qt no manda el KeyPress, sólo esto
        elif t == QEvent.Wheel and self._owns(obj):
            self._alt_armed = False
        elif t == QEvent.KeyPress and self._owns(obj):
            k, mods = ev.key(), ev.modifiers() & ~Qt.KeypadModifier
            if k == Qt.Key_Alt:
                # Alt sola (apretar y soltar sin otra tecla) fija o suelta las barras
                self._alt_armed = not ev.isAutoRepeat() and mods in (Qt.AltModifier, Qt.NoModifier)
            else:
                self._alt_armed = False
                if k == Qt.Key_F4 and mods & Qt.AltModifier:     # Alt+F4 cierra, como siempre en Windows
                    self.close()
                    return True
        elif t == QEvent.KeyRelease and self._owns(obj) and ev.key() == Qt.Key_Alt:
            if self._alt_armed and not ev.isAutoRepeat():
                self._alt_armed = False
                self.toggle_pin()
                return True
        elif t in (QEvent.WindowDeactivate, QEvent.ApplicationDeactivate) and (obj is self or t ==
                                                                                QEvent.ApplicationDeactivate):
            self._alt_armed = False          # Alt+Tab: al irse a otra ventana no cuenta como "Alt sola"
            self._set_edge_cursor(Qt.Edges())
        elif t == QEvent.Leave and obj is self:
            self._set_edge_cursor(Qt.Edges())
            if self._floating() and not self.doc.empty:
                self.hide_timer.start(700)
        return False

    # --- 3.2: el clic que activa la ventana (Windows) ---
    WM_MOUSEACTIVATE, WM_LBUTTONDOWN = 0x0021, 0x0201

    def nativeEvent(self, eventType, message):
        """Windows manda WM_MOUSEACTIVATE justo cuando un clic va a activar esta ventana, ANTES del clic. Qt avisa la
        activación cuando todavía no registró el botón apretado, así que la 3.1 no reconocía ese clic y lo tomaba como
        play (al usuario le pasaba siempre). Con este aviso el clic se marca como «de activación»."""
        if sys.platform == "win32":
            try:
                if bytes(eventType) == b"windows_generic_MSG":
                    import ctypes.wintypes
                    msg = ctypes.wintypes.MSG.from_address(int(message))
                    if msg.message == self.WM_MOUSEACTIVATE and (int(msg.lParam) >> 16) & 0xFFFF == self.WM_LBUTTONDOWN \
                            and not self.isActiveWindow():
                        self._mouse_activate()
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    def _mouse_activate(self):
        self._act_click_at = time.monotonic()
        trace("clic que activa la ventana", self._where() if not self.doc.empty else "")

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.WindowStateChange and hasattr(self, "stage"):
            self._bar_icons()
            self.b_max.setToolTip(_("Restaurar") if self.isMaximized() else _("Maximizar"))
            self._layout_stage()

    def _escape(self):
        if self.draw_mode:
            self.set_draw_mode(False)
        elif self.isFullScreen():
            self.toggle_fullscreen()
        else:
            self.clear_selection()

    # ============================================================== scrubbing
    # Se pide un cuadro, se espera a que mpv lo muestre (playback-restart), suena un pedacito
    # de audio (~70 ms) y recién ahí se pide el siguiente. Así siempre se ve la imagen.
    def _scrub_start(self):
        trace("barra: empieza a arrastrar en", f"{self.timeline.position:.3f}", self._where())
        sync_forget(self, "(barra)")
        self.thumb_wait = None
        self.thumb.hide()
        self.scrubbing = True
        self._scrub_frame = None
        self.was_playing = not self.player.pause
        self.player.pause = True

    def _snap_to_frame(self, t: float) -> float:
        """Un tiempo cualquiera de la barra -> el instante del cuadro que contiene a t. Si se pide un instante a
        mitad de un cuadro, mpv muestra el SIGUIENTE (soltar en el 10 mostraba el 11), y la barra ya había contado
        el 10."""
        if self.doc.empty:
            return t
        return self.doc.time_of_global_frame(self.doc.global_frame(t))

    def _scrub_to(self, t: float):
        self.pending_seek = t
        self._pump_seek()
        if pref("scrub_audio", True):
            self._audio_preview(t)

    def _pump_seek(self):
        """3.1: durante el arrastre también se salta al comienzo del cuadro que cuenta la barra (como la 2.0 beta 2):
        la imagen, el número y el dibujo son siempre del mismo cuadro, y al soltar no se mueve. Si el mouse sigue
        dentro del mismo cuadro no se vuelve a saltar. (Los cierres de la beta 2 no venían de acá: eran del
        registro de errores; ver las notas internas del proyecto.)"""
        if not self.scrubbing or self.seek_inflight or self.pending_seek is None:
            return
        t, self.pending_seek = self.pending_seek, None
        if not self.doc.empty:
            k = self.doc.global_frame(t)
            if k == self._scrub_frame:
                return
            self._scrub_frame = k
            t = self.doc.time_of_global_frame(k)
        self.seek_inflight = True
        self.seek_guard.start()
        trace_seek = diagnostico.TRACE.throttled_seek if diagnostico.TRACE else None
        if trace_seek:
            trace_seek(t)
        self.cmd("seek", t, "absolute+exact")

    def _after_seek(self):
        if not self.scrubbing:
            return
        self.seek_inflight = False
        self.seek_guard.stop()
        self._pump_seek()

    def _seek_timeout(self):
        self.seek_inflight = False
        self._pump_seek()

    # --- sonido en la línea de tiempo (al arrastrar, al pasar el mouse y con las flechas) ---
    # Un reproductor aparte, sólo de audio. Por cada cuadro suena un pedacito corto (3 cuadros de fábrica:
    # el cuadro y sus vecinos, alcanza para una sílaba) y después silencio. Si el mouse va rápido, los pedacitos
    # se encadenan y suena de corrido (no se salta de lugar todo el tiempo: en Windows cada salto vacía el búfer
    # de audio y saltar sin parar daba silencio).
    def _chunk_len(self) -> float:
        v = float(pref("scrub_chunk", 3.0) or 3.0)
        if pref("scrub_chunk_unit", "cuadros") == "segundos":
            return max(0.02, v)
        return max(0.02, v / self._fps())

    def _audio_preview(self, t: float):
        L = self._chunk_len()
        t -= self.audio_delay_ms() / 1000.0                    # 3.6: con desfase, el audio que suena en ese cuadro
        start = max(0.0, t + 0.5 / self._fps() - L / 2)       # centrado en el cuadro
        self.audio_target = (start, start + L)
        if not self.audio_timer.isActive():
            self._audio_tick()
            self.audio_timer.start()

    def _audio_tick(self):
        sp = self.scrub_player
        now = time.monotonic()
        try:
            if self.audio_target is not None:
                start, end = self.audio_target
                self.audio_target = None
                cur = sp.time_pos
                settled = not sp.seeking and now - self.audio_seek_at > 0.08
                if settled and cur is not None:
                    near = cur - 0.25 <= start <= min(self.audio_end + 0.03, cur + 0.25)   # sin atrasarse
                else:      # el salto anterior todavía no terminó: se compara con el pedacito que está por sonar
                    near = self.audio_start - 0.05 <= start <= self.audio_end + 0.03
                    cur = self.audio_start
                if not sp.pause and near:
                    self.audio_end = max(self.audio_end, end)          # sigue de corrido
                else:
                    sp.command("seek", start, "absolute+exact")
                    self.audio_seek_at = now
                    self.audio_start = start
                    self.audio_end = end
                    if sp.pause:
                        sp.pause = False
                    cur = start
                self.audio_deadline = now + max(0.0, self.audio_end - (cur or 0.0)) + 0.35
                return
            if sp.pause:
                self.audio_timer.stop()
                return
            cur = sp.time_pos
            settled = not sp.seeking and now - self.audio_seek_at > 0.08
            if (settled and cur is not None and cur >= self.audio_end) or now > self.audio_deadline:
                sp.pause = True                # terminó el pedacito: silencio
                self.audio_timer.stop()
        except (SystemError, mpv.ShutdownError):
            self.audio_timer.stop()

    def _audio_stop(self):
        self.audio_timer.stop()
        self.audio_target = None
        try:
            self.scrub_player.pause = True
        except mpv.ShutdownError:
            pass

    def _where(self) -> str:
        """Dónde está parada la ventana (para la bitácora)."""
        try:
            name = (os.path.basename(self.doc.edit_path) if self.doc.edit_path else       # 3.6: el .firuedit
                    os.path.basename(self.doc.segments[0].path) if not self.doc.empty else '—')
            return (f"[{name} "
                    f"cuadro {self.doc.global_frame(self.position())}/{self.doc.total_frames()} "
                    f"pausa={self.player.pause} loop={self.loop_on}]")
        except Exception as e:
            return f"[? {e!r}]"

    def _scrub_end(self):
        trace("barra: suelta en", f"{self.timeline.position:.3f}", "->", f"{self._snap_to_frame(self.timeline.position):.4f}",
              self._where())
        self.seek_guard.stop()
        self._audio_stop()
        self.scrubbing = False
        self.seek_inflight = False
        self.pending_seek = None
        self.cmd("seek", self._snap_to_frame(self.timeline.position), "absolute+exact")
        self.player.pause = not self.was_playing

    # ============================================================ miniaturas
    def _slot_source(self, t: float) -> tuple[str, float, float]:
        """Ubicación (archivo, tiempo en el original) de la miniatura más cercana a t, y su tiempo global."""
        dur = self.doc.duration
        slot = round(t / dur * THUMB_SLOTS) if dur else 0
        ts = min(slot / THUMB_SLOTS * dur, max(0.0, dur - 0.05))
        i, g = self.doc.locate(ts)
        seg = self.doc.segments[i]
        if seg.image:
            return seg.path, 0.0, ts
        src = min(seg.start + (ts - g), max(seg.start, seg.end - 0.05))
        return seg.path, src, ts

    def _thumb_hover(self, t: float, x: int):
        if self.doc.empty:
            return
        if self.timeline.dragging or self.scrubbing:
            # haciendo clic y arrastrando ya se ve en la ventana: la miniatura no hace falta (y taparía)
            self.thumb_wait = None
            self.thumb.hide()
            return
        if pref("hover_audio", False) and self.player.pause:
            self._audio_preview(t)            # escuchar al pasar el mouse (con el video en pausa)
        if THUMBS is None:
            return
        path, src, _ts = self._slot_source(t)
        self.thumb_wait = THUMBS.key(path, src)
        img = THUMBS.get(path, src)
        if img is not None:
            self.thumb.set_image(img)
        else:
            THUMBS.request(path, src, HOVER)
        self.thumb.tc.setText(self._time_text(t))
        self.thumb_x = x
        self._place_thumb()
        if self.thumb.img.pixmap() is not None and not self.thumb.img.pixmap().isNull():
            self.thumb.show()
            self.thumb.raise_()

    def _place_thumb(self):
        self.thumb.adjustSize()
        p = self.timeline.mapTo(self.stage, QPoint(self.thumb_x, 0))
        cw = self.stage.width()
        x = max(4, min(cw - self.thumb.width() - 4, p.x() - self.thumb.width() // 2))
        y = self.bar.geometry().top() - self.thumb.height() - 6
        self.thumb.move(x, max(0, y))
        self.thumb.raise_()

    def _thumb_ready(self, key, img: QImage):
        if key == self.thumb_wait and self.timeline.underMouse() and not self.timeline.dragging:
            self.thumb.set_image(img)
            self._place_thumb()
            self.thumb.show()
            self.thumb.raise_()

    def _thumb_hide(self):
        if not self.scrubbing:
            self._audio_stop()
        self.thumb_wait = None
        self.thumb.hide()

    def _thumb_prefetch(self):
        """Pre-cargar miniaturas repartidas: primero cada 16 lugares, después cada 8, 4, 2, 1."""
        if self.doc.empty or THUMBS is None:
            return
        seen = set()
        for step in (16, 8, 4, 2, 1):
            for slot in range(0, THUMB_SLOTS + 1, step):
                if slot in seen:
                    continue
                seen.add(slot)
                dur = self.doc.duration
                path, src, _ = self._slot_source(slot / THUMB_SLOTS * dur)
                THUMBS.request(path, src, PREFETCH)

    # ============================================================== selección
    def _set_sel(self, a: float | None, b: float | None):
        if a is None or b is None or b - a < EPS:
            self.sel = None
        else:
            self.sel = (a, b)
        self._apply_loop()

    def _selection_from_drag(self, a: float, b: float):
        if self.doc.empty:
            return
        self._set_sel(self.doc.cut_before(a), self.doc.cut_after(b))

    def mark_in(self):
        if self.doc.empty:
            return
        a = self.doc.cut_before(self.position())
        b = self.sel[1] if self.sel and self.sel[1] > a + EPS else self.doc.duration
        self._set_sel(a, b)

    def mark_out(self):
        if self.doc.empty:
            return
        b = self.doc.cut_after(self.position())
        a = self.sel[0] if self.sel and self.sel[0] < b - EPS else 0.0
        self._set_sel(a, b)

    def select_all(self):
        if not self.doc.empty:
            self._set_sel(0.0, self.doc.duration)

    def clear_selection(self):
        self._set_sel(None, None)

    # ================================================================ edición
    def _apply_edit(self, new_segments: list[Segment], new_time: float, new_sel=None):
        self.doc.change(new_segments)
        self.sel = new_sel
        self._watch_sources()
        self.reload(new_time, play=False)

    def _sel_frames(self) -> tuple[int, int] | None:
        """El tramo marcado en cuadros globales [ka, kb) (None sin tramo)."""
        if not self.sel or self.doc.empty:
            return None
        ka = sum(sg.frame_count() for sg in self.doc.slice(0.0, self.sel[0]))     # los cortes caen entre cuadros
        kb = sum(sg.frame_count() for sg in self.doc.slice(0.0, self.sel[1]))
        return (ka, kb) if kb > ka else None

    def _sel_text(self) -> str:
        r = self._sel_frames()
        return f"tramo cuadros {r[0]}–{r[1] - 1}" if r else "sin tramo"

    def _range_drawings(self, ka: int, kb: int) -> list:
        """3.6: los dibujos que empiezan en [ka, kb): (inicio, clave, dibujo)."""
        return [(a0, key, d) for a0, _b0, key, d, _iv in self._spans() if ka <= a0 < kb]

    def copy(self):
        global CLIPBOARD, DRAW_CLIPBOARD, CUT_DRAWINGS
        if self.doc.empty:
            return
        mode = "modo dibujo" if self.draw_mode else "modo video"
        if self.draw_mode:
            rng = self._sel_frames()
            if rng:                            # 3.6: los dibujos y notas del tramo, sin el video
                ka, kb = rng
                items = []
                for a0, _b0, key, d, _iv in self._spans():
                    if ka <= a0 < kb:
                        items.append((a0, d.con_duracion(max(1, min(_b0, kb) - a0), False)))
                # el primero va a caer en el cuadro donde se pega; los otros, con la misma separación
                items = [(a0 - items[0][0], d) for a0, d in items] if items else []
                trace("copiar:", mode, self._sel_text(), f"{len(items)} dibujos", self._where())
                if not items:
                    self.draw_warning("copiar: no hay dibujos en el tramo")
                    return
                DRAW_CLIPBOARD = {"range": True, "items": items}
                return
            d = self.doc.drawings.get(self._draw_key())   # sin tramo: sólo el dibujo del cuadro
            trace("copiar:", mode, "dibujo del cuadro" if d is not None else "(no hay dibujo)", self._where())
            if d is None:
                self.draw_warning("copiar: no hay dibujo en el cuadro")
                return
            DRAW_CLIPBOARD = {"range": False, "items": [(0, d)]}
            return
        CUT_DRAWINGS = {}
        a, b = self.sel if self.sel else (0.0, self.doc.duration)
        CLIPBOARD = self.doc.slice(a, b)
        # 3.5 (Juan Manuel, 11/12): copiar también lleva los dibujos, recortados a lo copiado; la copia es independiente
        uids = {sg.uid for sg in CLIPBOARD}
        CUT_DRAWINGS = {k: d for k, d in self.doc.drawings.items() if k[0] in uids}
        trace("copiar:", mode, self._sel_text() if self.sel else "toda la película",
              f"{sum(sg.frame_count() for sg in CLIPBOARD)} cuadros, {len(CUT_DRAWINGS)} dibujos", self._where())

    def _delete_range_drawings(self, why: str) -> bool:
        """3.6: modo dibujo con tramo: borra los dibujos que empiezan en el tramo. False si no había."""
        rng = self._sel_frames()
        found = self._range_drawings(*rng) if rng else []
        if not found:
            return False
        drw = dict(self.doc.drawings)
        for _a0, key, _d in found:
            drw.pop(key, None)
        self.doc.change_drawings(drw)
        self._after_drawing_change()
        trace(why + ":", f"borré {len(found)} dibujos del tramo", self._where())
        return True

    def cut(self):
        global CUT_DRAWINGS
        if self.draw_mode:
            if self._sel_frames():
                trace("cortar: modo dibujo", self._sel_text(), self._where())
                if self._range_drawings(*self._sel_frames()):
                    self.copy()
                    self._delete_range_drawings("cortar")
                else:
                    self.draw_warning("cortar: no hay dibujos en el tramo")
                return
            trace("cortar: modo dibujo, dibujo del cuadro", self._where())
            if self.doc.drawings.get(self._draw_key()) is None:
                self.draw_warning("cortar: no hay dibujo en el cuadro")
                return
            self.copy()
            self.delete_drawing_current()
            return
        if not self.sel:
            QMessageBox.information(self, APP_NAME, _("Marcá primero un tramo con I (entrada) y O (salida)."))
            return
        trace("cortar: modo video", self._sel_text(), self._where())
        self.copy()                            # (lleva los dibujos de lo cortado: cortar y pegar es mover)
        self.delete()

    def delete(self):
        """Borra el tramo marcado y une lo que queda; sin tramo, borra el cuadro actual. En modo dibujo: borra el
        dibujo del cuadro (3.6: con un tramo marcado, los dibujos que empiezan en el tramo)."""
        if self.doc.empty:
            return
        if self.draw_mode:
            if self._sel_frames():
                if not self._delete_range_drawings("borrar"):
                    self.draw_warning("borrar: no hay dibujos en el tramo")
                return
            key = self._draw_key()
            if key is None or key not in self.doc.drawings:
                self.draw_warning("borrar: no hay dibujo en el cuadro")
                return
            trace("borrar: modo dibujo, dibujo del cuadro", self._where())
            self.delete_drawing_current()
            return
        if self.sel:
            a, b = self.sel
        else:
            t = self.position()
            a, b = self.doc.cut_before(t), self.doc.cut_after(t)
        trace("borrar: modo video", self._sel_text() if self.sel else "cuadro actual", self._where())
        k = self.doc.global_frame(a + 1e-4)
        self.doc.change(self.doc.without(a, b))
        self.sel = None
        self._watch_sources()
        t = self.doc.time_of_global_frame(min(k, self.doc.total_frames() - 1)) if not self.doc.empty else 0.0
        self.reload(t, play=False)

    def trim_to_selection(self):
        if not self.sel:
            QMessageBox.information(self, APP_NAME, _("Marcá primero un tramo con I (entrada) y O (salida)."))
            return
        a, b = self.sel
        self._apply_edit(self.doc.slice(a, b), 0.0)

    def paste(self):
        if self.draw_mode:
            self._paste_drawings()
            return
        if not CLIPBOARD:
            trace("pegar: modo video, no hay nada copiado", self._where() if not self.doc.empty else "")
            return
        was_empty = self.doc.empty
        trace("pegar: modo video", ("reemplaza el " + self._sel_text()) if self.sel else "en el cuadro actual",
              f"{sum(sg.frame_count() for sg in CLIPBOARD)} cuadros", self._where() if not was_empty else "")
        if self.sel and not was_empty:         # 3.6: con un tramo marcado, lo pegado lo reemplaza (como QuickTime)
            t = self.sel[0]
            base = self.doc.without(*self.sel)
        else:
            t = 0.0 if was_empty else self.doc.cut_before(self.position())
            base = list(self.doc.segments)
        import dataclasses
        from edicion import new_uid
        # lo pegado es una copia independiente: tramos nuevos (uid nuevo). 3.5: con copias de los dibujos de lo copiado
        # o cortado, recortados a esos cuadros (antes, REQ-B4-13, copiar no los llevaba). Cada pegada los lleva.
        fresh = [dataclasses.replace(sg, uid=new_uid()) for sg in CLIPBOARD]
        moved = {}
        for old, sg in zip(CLIPBOARD, fresh):
            moved.update(moved_drawings(CUT_DRAWINGS, old.uid, sg))
        tmp = Doc()
        tmp.segments = base
        k = tmp.global_frame(t + 1e-4) if base else 0
        self.doc.change(tmp.with_inserted(t, fresh))   # 3.6: un solo paso de deshacer (borrar el tramo, pegar, dibujos)
        if moved:
            self.doc.drawings = {**self.doc.drawings, **moved}
            self.doc.drawings_dirty = True
            self._after_drawing_change()
        self.sel = None                        # 3.6: no queda marcado (un 2.º Ctrl+V no reemplaza lo recién pegado)
        self._watch_sources()
        if was_empty:
            self.sized = False
        self.reload(self.doc.time_of_global_frame(k), play=False)

    def _paste_drawings(self):
        """Modo dibujo: el dibujo copiado se suma al de este cuadro; 3.6: los de un tramo, desde este cuadro con la
        misma separación (también en otra ventana)."""
        clip = DRAW_CLIPBOARD if isinstance(DRAW_CLIPBOARD, dict) else {}
        items = clip.get("items") or []
        if self.doc.empty or not items:
            trace("pegar: modo dibujo, no hay dibujos copiados", self._where() if not self.doc.empty else "")
            if not self.doc.empty:
                self.draw_warning("pegar: no hay dibujos copiados")
            return
        if not clip.get("range"):
            key = self._draw_key()
            if key is None:
                self.draw_warning("pegar: no hay cuadro")
                return
            cur = self.doc.drawings.get(key)
            d = items[0][1]
            trace("pegar: modo dibujo, un dibujo", self._where())
            self._set_drawing(key, cur.junto_con(d) if cur else d)
            return
        k0 = self.doc.global_frame(self.position())
        total = self.doc.total_frames()
        drw = dict(self.doc.drawings)
        n = 0
        for off, d in items:
            k = k0 + off
            if k >= total:
                continue
            key = self.doc.key_at_frame(k)
            if key is None:
                continue
            cur = drw.get(key)
            drw[key] = cur.junto_con(d) if cur else d
            n += 1
        trace("pegar: modo dibujo, dibujos de un tramo", f"{n} de {len(items)} desde el cuadro {k0}", self._where())
        if n:
            self.doc.change_drawings(drw)
            self._after_drawing_change()
        else:
            self.draw_warning("pegar: los dibujos caen después del final")

    def undo(self):
        self.notes.flush()
        before = self._seg_sig()
        ok = self.doc.undo()
        trace("deshacer:", "modo dibujo" if self.draw_mode else "modo video", self._sel_text(),
              "listo" if ok else "(nada que deshacer)",
              self._where() if not self.doc.empty else "")
        if ok:
            self._after_history(before)

    def redo(self):
        self.notes.flush()
        before = self._seg_sig()
        ok = self.doc.redo()
        trace("rehacer:", "modo dibujo" if self.draw_mode else "modo video", self._sel_text(),
              "listo" if ok else "(nada que rehacer)",
              self._where() if not self.doc.empty else "")
        if ok:
            self._after_history(before)

    def _seg_sig(self):
        """Lo que obliga a recargar el video: tramos, giros y tamaño de la película."""
        return ([(sg.path, sg.start, sg.end, sg.uid, sg.rot, sg.flip) for sg in self.doc.segments],
                self.doc.canvas, self.doc.corners, self.doc.crop, self.doc.frame_size())

    def _after_history(self, before):
        self._after_drawing_change()
        if before == self._seg_sig():
            self._update_title()               # sólo cambió un dibujo: no hace falta recargar el video
            return
        t = min(self.position(), max(0.0, self.doc.duration - 1e-3))
        self.sel = None
        self._watch_sources()
        self.reload(t, play=False)
        self._fit_window_to_change(before[-1], self.doc.frame_size())     # 3.7: deshacer un giro o un recorte

    # ============================================================= dibujos (2.0)
    def stroke_width(self) -> float:
        return self.width_level / 1000.0

    def _draw_key(self):
        """La clave del dibujo que se edita en este cuadro (3.5: el de arriba de los que se ven acá, aunque haya
        empezado antes; si no hay ninguno, la del cuadro)."""
        if self.doc.empty:
            return None
        return self._edit_key(self.doc.global_frame(self.position()))

    def _drawings_at(self, k: int) -> list:
        return [(key, d) for _a, _b, key, d, iv in self._spans() if any(a <= k < b for a, b in iv)]

    def _edit_key(self, k: int):
        at = self._drawings_at(k)
        return at[-1][0] if at else self.doc.key_at_frame(k)

    def toggle_draw_mode(self):
        self.set_draw_mode(not self.draw_mode)

    def draw_warning(self, why: str):
        """3.6: algo que en modo dibujo no hace nada (Supr, Ctrl+X o Ctrl+C sin dibujo, Ctrl+V sin dibujos copiados):
        el sonido de Windows y la barrita «Estás en modo dibujo» (según Preferencias → Edición)."""
        mode = pref("draw_warn", "todo")
        trace("modo dibujo: no se puede", why, f"(aviso: {mode})", self._where())
        if mode == "nada":
            return
        QApplication.beep()
        if mode == "todo":
            area = QRectF(self.video.geometry())
            self.warn_bar.show_bar(area)

    def _warn_never(self):
        if STORE:
            STORE.data["draw_warn"] = "sonido"
            STORE.save()
        trace("modo dibujo: «No volver a mostrar» la barrita")

    def set_draw_mode(self, on: bool):
        if on and self.doc.empty:
            on = False
        if on != self.draw_mode:
            trace("modo dibujo" if on else "modo video", self._where())
        if on:
            self.player.pause = True
        old_left = self._left_extra()
        self.draw_mode = on
        if not on:
            self.palette_open = False      # 3.4: la paleta arranca cerrada cada vez que se entra al modo dibujo
        self.a_draw.setChecked(on)
        self.layer.set_active(on)
        self._overlay_on = True
        self._apply_left_change(old_left)
        self._layout_stage()
        self._refresh_draw_ui()
        if on:                             # 3.7: en una PC la primera vez no apareció el borde rojo: se insiste
            self.layer.mark_painted = None
            for ms in (0, 150, 500):
                QTimer.singleShot(ms, self._repaint_mark)
            QTimer.singleShot(900, self._trace_mark)
        else:
            self.setFocus()

    def _repaint_mark(self):
        """Volver a pintar el video y la capa de encima (la marca del modo dibujo)."""
        if self.draw_mode:
            self.layer.setGeometry(self.video.rect())
            self.video.update()
            self.layer.update()

    def _trace_mark(self):
        if self.draw_mode and self.layer.mark != "nada":
            r = self.layer.mark_painted
            trace("marca de modo dibujo:", f"pintada en {r}" if r else "NO SE PINTÓ", "video",
                  self.video.geometry().getRect())

    def toggle_notes(self):
        self._set_notes_open(not self.notes_open)

    def _set_notes_open(self, on: bool):
        if self.doc.empty:
            on = False
        old = self._panel_extra()
        self.notes_open = on
        self.a_notes.setChecked(on)
        if not (self.isMaximized() or self.isFullScreen()):
            d = self._panel_extra() - old           # el video mantiene su tamaño: la ventana se agranda
            if d:
                self.resize(max(self.minimumWidth(), self.width() + d), self.height())
        self._layout_stage()
        self._refresh_draw_ui()

    def _set_tool(self, t: str):
        self.tool = t
        self.layer._cancel_text()

    def _set_color(self, c: str):
        self.color = c
        self.palette.set_color(c)

    def _opacity_preview(self, o: float):
        self.layer.preview_opacity = o
        self.layer.update()

    def _opacity_set(self, o: float):
        self.layer.preview_opacity = None
        self.draw_opacity = o
        key = self._draw_key()
        d = self.doc.drawings.get(key) if key else None
        if d is not None and abs(d.opacidad - o) > 1e-3:
            self._set_drawing(key, d.con_opacidad(o))
        self.layer.update()

    def _pan_by(self, d: QPoint):
        v = self.video
        if v.zoom <= 0:
            return
        s = 2 ** v.zoom
        fw, fh = v._fit_size()
        if fw and fh:
            v.pan_x += d.x() / (fw * s)
            v.pan_y += d.y() / (fh * s)
            v._apply()
        self.layer.update()

    def add_op(self, op):
        key = self._draw_key()
        if key is None:
            return
        d = self.doc.drawings.get(key) or Dibujo(opacidad=self.draw_opacity)
        self._set_drawing(key, d.con_trazo(op))

    def _set_drawing(self, key, d):
        drw = dict(self.doc.drawings)
        if d is None or d.vacio:
            drw.pop(key, None)
        else:
            drw[key] = d
        self.doc.change_drawings(drw)
        self._after_drawing_change()

    def _after_drawing_change(self):
        self._update_title()
        if self.doc.drawings_dirty:
            self.rec_timer.start()
        self._draw_state = None
        self.draw_timer.start()

    def delete_drawing_current(self):
        key = self._draw_key()
        if key is not None and key in self.doc.drawings:
            self._set_drawing(key, None)

    def _note_edited(self, key, text: str):
        if key is None or self.doc.empty:
            return
        d = self.doc.drawings.get(key) or Dibujo(opacidad=self.draw_opacity)
        if d.nota != text:
            drw = dict(self.doc.drawings)
            drw[key] = d.con_nota(text)
            self.doc.change_drawings(drw, note_of=key)      # escribir de corrido = un solo paso de deshacer
            self._after_drawing_change()

    def _duration_edited(self, key, n: int, to_end: bool):
        """3.5: la duración del dibujo, cambiada desde el panel de notas. n = cuadros en el original."""
        if key is None or self.doc.empty:
            return
        d = self.doc.drawings.get(key)
        if d is None:
            return
        nd = d.con_duracion(n, to_end)
        if nd != d:
            trace("duración del dibujo:", "todo el clip" if nd.hasta_fin_clip else f"{nd.cuadros} cuadros",
                  self._where())
            self._set_drawing(key, nd)

    def _go_to_drawing(self, k: int):
        self.player.pause = True
        self.go_to_frame(k)

    def jump_drawing(self, direction: int):
        if self.doc.empty:
            return
        cur = self.doc.global_frame(self.position())
        frames = [k for k, _key, _d in self.doc.visible_drawings()]
        nxt = [k for k in frames if (k > cur if direction > 0 else k < cur)]
        if nxt:
            self._go_to_drawing(nxt[0] if direction > 0 else nxt[-1])

    def _fmt_frame(self, k: int) -> str:
        return fmt_time(k, self._fps(), self.doc.total_frames(), pref("time_mode", "tc"))

    def _refresh_draw_ui(self):
        """Qué dibujo se ve (sólo en pausa / cuadro por cuadro), las marcas y el panel de notas."""
        if self.doc.empty:
            self.layer.drawing = None
            self.layer.below = []
            self.layer.update()
            self.timeline.marks = []
            self.timeline.spans = []
            return
        try:
            paused = bool(self.player.pause) or self.scrubbing
        except Exception:
            paused = True
        frame = self.doc.global_frame(self.timeline.position if self.scrubbing else self.position())
        at = self._drawings_at(frame)          # 3.5: los dibujos que se ven en este cuadro (el último, encima)
        key = at[-1][0] if at else self.doc.key_at_frame(frame)
        cur = at[-1][1] if at else None
        below = [d for _k, d in at[:-1]]
        if self.layer.editor is not None and key != getattr(self.layer, "text_key", None):
            self.layer._cancel_text()            # el texto a medio escribir era de otro cuadro
        show = cur if (paused or self.draw_mode) else None
        show_below = below if (paused or self.draw_mode) else []
        if show is not self.layer.drawing or show_below != self.layer.below or self.draw_mode:
            self.layer.drawing = show
            self.layer.below = show_below
            self.layer.update()
        spans = self._spans()
        marks = [self.doc.time_of_global_frame(a) for a, _b, _key, _d, _iv in spans]
        bars = [(self.doc.time_of_global_frame(a), self.doc.time_of_global_frame(b) if b < self.doc.total_frames()
                 else self.doc.duration) for a0, _b0, _key, _d, iv in spans if _b0 - a0 > 1 for a, b in iv]
        if marks != self.timeline.marks or bars != self.timeline.spans:
            self.timeline.marks = marks
            self.timeline.spans = bars
            self.timeline.update()
        if self.draw_mode:
            self.palette.set_opacity(cur.opacidad if cur else self.draw_opacity)
        if self.notes_open and (paused or self.draw_mode):
            info_cur = None
            if cur is not None:
                sp = next(x for x in spans if x[2] == key)
                seen = sum(b - a for a, b in sp[4])
                ends = [sg.first_frame() + sg.frame_count() for sg in self.doc.segments if sg.uid == key[0]]
                info_cur = {"seen": seen, "clip": cur.hasta_fin_clip,
                            "to_end": max(1, max(ends, default=key[1] + 1) - key[1]),
                            "short": (not cur.hasta_fin_clip and self.doc.long_mode == "imagen"
                                      and seen < cur.cuadros)}
            self.notes.refresh([(a, d, b) for a, b, _key, d, _iv in spans], frame, cur, self._fmt_frame, key,
                               info_cur)

    def _spans(self):
        """drawing_spans() con caché (se recalcula sólo si cambió la película, algún dibujo o la preferencia)."""
        ck = (id(self.doc.segments), len(self.doc.segments), id(self.doc.drawings), self.doc.long_mode)
        if getattr(self, "_vis_key", None) != ck:
            self._vis_key, self._vis = ck, self.doc.drawing_spans()
        return self._vis

    def _visible(self):
        """visible_drawings() con caché."""
        return [(a, key, d) for a, _b, key, d, _iv in self._spans()]

    # --- recuperación si el programa se cuelga (REQ-B4-09) ---
    def _recovery_dir(self) -> Path:
        from edicion import temp_dir
        d = (STORE.path.parent if STORE else Path(temp_dir())) / "recuperar"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _write_recovery(self):
        try:
            if not self.doc.drawings_dirty or not self.doc.visible_drawings():
                self._drop_recovery()
                return
            if self.rec_path is None:
                self.rec_path = str(self._recovery_dir() / f"{os.getpid()}-{id(self)}.json")
            DB.guardar_recuperacion(self.rec_path, self.doc.segments, self.doc.drawings,
                                    {"file": self.doc.file, "edit_path": self.doc.edit_path,
                                     "fit": self.doc.fit, "no_ask": self.doc.no_ask,
                                     "canvas": list(self.doc.canvas) if self.doc.canvas else None,
                                     "corners": self.doc.corners, "modified": self.doc.modified,
                                     "firu_mkv": self.doc.firu_mkv,
                                     "crop": list(self.doc.crop) if self.doc.crop else None,       # 3.6
                                     "audio_delay": self.doc.audio_delay})
        except OSError as e:
            print("[recuperación]", e, file=sys.stderr)

    def _drop_recovery(self):
        self.rec_timer.stop()
        if self.rec_path:
            try:
                os.remove(self.rec_path)
            except OSError:
                pass
            self.rec_path = None

    # --- exportar / importar sólo los dibujos (REQ-B4-11) ---
    def export_drawings_file(self) -> bool:
        self._prepare_export("sólo los dibujos")
        vis = self.doc.visible_drawings() if not self.doc.empty else []
        if not vis:
            info(self, _("Esta película no tiene dibujos."))
            return False
        base = Path(self.doc.edit_path or self.doc.file or str(Path.home() / _("Sin título")))
        out = ask_save_file(self, _("Exportar sólo los dibujos"),
                                                 str(base.with_suffix(DB.EXT)),
                                                 _("Dibujos de FiruPlayer") + f" (*{DB.EXT})")
        if not out:
            return False
        if not out.lower().endswith(DB.EXT):
            out += DB.EXT
        W, H = self.doc.frame_size()
        origen = {"nombre": base.name, "ancho": W, "alto": H, "cps": self._fps(),
                  "cuadros": self.doc.total_frames()}
        try:
            total = self.doc.total_frames()
            items = saved_items(self.doc.drawing_spans(), total)     # 3.5: con su largo, uno por pedazo visible
            DB.exportar(out, items, origen)
        except OSError as e:
            QMessageBox.warning(self, APP_NAME, tr("No pude guardar:\n\n{a0}", a0=e))
            return False
        # 3.2: exportar los dibujos a otro archivo no es guardar el trabajo (al cerrar igual pregunta)
        info(self, tr("Listo: {n} dibujos en\n{path}", n=len(items), path=out))
        return True

    def import_drawings_file(self):
        if self.doc.empty:
            return
        start = str(Path(self.doc.file or self.doc.edit_path or Path.home()).parent)
        path = ask_open_file(self, _("Importar dibujos"), start,
                                                  _("Dibujos de FiruPlayer") + f" (*{DB.EXT})")
        if path:
            self.import_drawings(path)

    def import_drawings(self, path: str) -> int:
        try:
            meta, items = DB.importar(path)
        except DB.FormatoError as e:
            QMessageBox.warning(self, APP_NAME, tr("No pude importar los dibujos:\n\n{a0}", a0=e))
            return 0
        W, H = self.doc.frame_size()
        dy = 0.0
        try:
            if meta.get("ancho") and meta.get("alto") and W:
                dy = (H / W - float(meta["alto"]) / float(meta["ancho"])) / 2   # otra proporción: centrado
        except (TypeError, ValueError, ZeroDivisionError):
            dy = 0.0
        total = self.doc.total_frames()
        inside = [(k, d.corrido(dy)) for k, d in items if 0 <= k < total]
        dropped = len(items) - len(inside)
        clash = [k for k, _d in inside if self.doc.key_at_frame(k) in self.doc.drawings]
        mode = "reemplazar"
        if clash:
            mode = pref("import_conflict", "preguntar")
            if mode == "preguntar":
                dlg = ask(self, tr("{n} cuadros ya tienen un dibujo. ¿Qué hago?", n=len(clash)),
                          [("reemplazar", _("Reemplazar")), ("juntar", _("Juntar los dos")),
                           ("dejar", _("Dejar el que estaba"))], pref_tab=_("Edición"))
                if dlg is None:
                    return 0
                mode = dlg.choice
                if dlg.remember_pref and STORE:
                    STORE.data["import_conflict"] = mode
                    STORE.save()
        drw = dict(self.doc.drawings)
        n = 0
        for k, d in inside:
            key = self.doc.key_at_frame(k)
            old = drw.get(key)
            if old is not None and mode == "dejar":
                continue
            drw[key] = old.junto_con(d) if (old is not None and mode == "juntar") else d
            n += 1
        if n:
            self.doc.change_drawings(drw)
            self._after_drawing_change()
        else:
            self.draw_warning("pegar: los dibujos caen después del final")
        msg = tr("Importé {n} dibujos.", n=n)
        if dropped:
            msg += "\n" + tr("{n} quedaban después del final de este video y no se importaron.", n=dropped)
        info(self, msg)
        return n

    # --- exportar el video con los dibujos (REQ-B4-10) ---
    def _prepare_export(self, what: str):
        """3.1: antes de abrir cualquier ventana de exportar: el texto a medio escribir queda como dibujo, se sale
        del modo dibujo y se pausa. (Las veces que exportar se trabó, el usuario estaba en modo dibujo.)"""
        trace("exportar:", what, "| modo dibujo" if self.draw_mode else "| modo video", self._where())
        try:
            ed = getattr(self.layer, "editor", None)
            if ed is not None:
                ed.returnPressed.emit()          # confirma el texto (si está vacío, se descarta)
            self.notes.flush()
            if self.draw_mode:
                self.set_draw_mode(False)
            if not self.doc.empty:
                self.player.pause = True
        except Exception as e:
            trace("exportar: error al preparar", repr(e))

    def _export_drawing_choice(self) -> tuple[bool, str] | None:
        """¿Con los dibujos? y ¿qué hago con las notas? None = se canceló."""
        if self.doc.empty:
            return False, "no"
        self._prepare_export("preparar")
        vis = self.doc.visible_drawings()
        if not vis:
            return False, "no"
        mode = pref("export_drawings", "preguntar")
        if mode == "preguntar":
            dlg = ask(self, _("Este video tiene dibujos. ¿Cómo lo exporto?"),
                      [("con", _("Con los dibujos")), ("sin", _("Sin los dibujos"))],
                      detail=_("Cada dibujo se ve en su lugar, todos los cuadros que dura."), pref_tab=_("Edición"))
            if dlg is None:
                return None
            mode = dlg.choice
            if dlg.remember_pref and STORE:
                STORE.data["export_drawings"] = mode
                STORE.save()
        if mode != "con":
            return False, "no"
        if not any(d.nota.strip() for _k, _key, d in vis):
            return True, "no"
        notes = notes_pref()
        if notes == "preguntar":
            dlg = ask(self, _("¿Qué hago con las notas de los dibujos?"), NOTES_CHOICES(), pref_tab=_("Edición"),
                      detail=_("El .txt es para leer; el .srt se carga como subtítulo en VLC u otro reproductor."))
            if dlg is None:
                return None
            notes = dlg.choice
            if dlg.remember_pref and STORE:
                STORE.data["export_notes"] = notes
                STORE.save()
        return True, notes

    def _build_overlay(self, notes_mode: str, container: str) -> dict:
        from edicion import temp_dir
        W, H = self.doc.frame_size()
        tmp = temp_dir()
        from edicion import movie_fps, output_frame_map
        kmap = output_frame_map(self.doc, movie_fps(self.doc))
        total_out = (max(kmap.values()) + 1) if kmap else 0
        # 3.5: todo en cuadros del video exportado (con otros cps, dos dibujos pueden caer en el mismo: se componen)
        pieces, notes, note_lens, starts = overlay_pieces(out_spans(self.doc.drawing_spans(), kmap, total_out))
        pngs, lens = {}, {}
        from edicion import uniq
        tag = uniq()                           # 3.6: cada exportación con sus propios PNG (la fila no los pisa)
        for a, b, ds in pieces:
            p = os.path.join(tmp, f"dibujo_{tag}_{a}.png")
            render_stack(ds, W, H).save(p)
            pngs[a] = p
            lens[a] = b - a
        blank = os.path.join(tmp, f"vacio_{W}x{H}.png")
        if not os.path.exists(blank):
            img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
            img.fill(Qt.transparent)
            img.save(blank)
        if notes_mode == "subtitulos" and container not in ("mp4", "mov", "mkv"):
            notes_mode = "txt_srt"             # GIF, imágenes, WebM…: las notas van en archivos al lado
        return {"pngs": pngs, "lens": lens, "starts": starts, "note_lens": note_lens, "out": True,
                "total_out": total_out, "blank": blank, "notes": notes, "notes_mode": notes_mode, "kmap": kmap,
                "fps": movie_fps(self.doc)}

    def _write_notes_file(self, out: str, overlay: dict | None):
        """Notas al lado del video exportado (3.2): .txt para leer (cuadro, tiempo y nota; con BOM para que el Bloc de
        notas muestre bien las tildes y la raya) y/o .srt para cargar como subtítulo (cada nota dura un cuadro)."""
        apply_note_frames()
        mode = (overlay or {}).get("notes_mode")
        if mode == "archivo":
            mode = "txt_srt"
        if not overlay or mode not in ("txt", "srt", "txt_srt") or not overlay.get("notes"):
            return
        from edicion import srt_text, movie_fps, out_lens
        fps = overlay.get("fps") or movie_fps(self.doc)
        kmap = overlay.get("kmap") or {}
        if overlay.get("out"):               # 3.5: las notas ya están en cuadros del video exportado
            notes = dict(overlay["notes"])
            nlens = dict(overlay.get("note_lens") or {})
        else:
            notes = {kmap.get(k, k): t for k, t in overlay["notes"].items()}
            nlens = out_lens(overlay.get("note_lens") or {}, kmap) if kmap else dict(overlay.get("note_lens") or {})
        total = max(kmap.values(), default=self.doc.total_frames() - 1) + 1
        p = Path(out)
        try:
            if mode in ("txt", "txt_srt"):
                lines = [f"{tr('Cuadro {frame}', frame=K + 1)}  —  {fmt_time(K, float(fps), total, 'tc')}  —  "
                         + t.replace("\n", " / ") for K, t in sorted(notes.items())]
                p.with_name(f"{p.stem}_notas.txt").write_text("\r\n".join(lines) + "\r\n", "utf-8-sig")
            if mode in ("srt", "txt_srt"):
                p.with_name(f"{p.stem}.srt").write_text(srt_text(notes, fps, total=total, lens=nlens), "utf-8-sig")
        except (OSError, ValueError, KeyError, IndexError) as e:
            QMessageBox.warning(self, APP_NAME, tr("No pude guardar:\n\n{a0}", a0=e))

    # ===================================================== originales que cambian
    def _watch_sources(self):
        cur = set(self.watcher.files())
        want = set(self.doc.sources())
        if cur - want:
            self.watcher.removePaths(list(cur - want))
        add = [p for p in want - cur if os.path.exists(p)]
        if add:
            self.watcher.addPaths(add)

    def _source_changed(self, path: str):
        self._watch_pending.add(path)
        self.watch_timer.start()          # esperar a que el render termine de escribir

    def _reload_changed_sources(self):
        paths, self._watch_pending = self._watch_pending, set()
        any_ok = False
        for p in paths:
            uids = {sg.uid for sg in self.doc.segments if sg.path == p}
            mine = [k for k in self.doc.drawings if k[0] in uids]
            if mine and os.path.exists(p):         # REQ-B4-12: los dibujos son del render anterior
                dlg = ask(self, tr("«{name}» cambió (¿lo volviste a renderizar?).", name=Path(p).name),
                          [("mantener", _("Mantener los dibujos")), ("borrar", _("Borrar los dibujos de ese video"))],
                          detail=tr("Tiene {n} dibujos, hechos sobre el video anterior.", n=len(mine)),
                          cancel=False)
                if dlg is not None and dlg.choice == "borrar":
                    self.doc.change_drawings({k: d for k, d in self.doc.drawings.items() if k not in mine})
                    self._after_drawing_change()
            if os.path.exists(p):
                if p not in self.watcher.files():
                    self.watcher.addPath(p)
                self.doc.refresh_source(p)
                any_ok = True
        if any_ok and not self.doc.empty:
            try:
                t = min(self.position(), max(0.0, self.doc.duration - 1e-3))
                self.reload(t, play=not self.player.pause)
            except mpv.ShutdownError:
                pass

    # ================================================================ guardar
    def _unsaved(self) -> bool:
        """¿Hay cambios sin guardar (cortes o dibujos/notas)?"""
        if self.doc.empty:
            return False
        self.notes.flush()
        saved_before = bool(self.doc.edit_path or self.doc.firu_mkv)   # borrar todos los dibujos de algo guardado cuenta
        return bool(self.doc.modified or (self.doc.drawings_dirty and (self.doc.drawings or saved_before)))

    def _confirm_discard(self, after=None) -> bool:
        """3.2: una sola pregunta para cortes y dibujos. True = se puede seguir (cerrar, abrir otro…). Si guardar un .mkv
        queda en segundo plano, devuelve False y, cuando termina bien, hace `after` (lo que se había pedido)."""
        if not self._unsaved():
            return True
        dlg = ask(self, _("Hiciste cambios. ¿Querés guardarlos?"),
                  [("guardar", _("Guardar")), ("descartar", _("No guardar"))],
                  detail=_("Si no los guardás, se pierden."))
        if dlg is None:
            return False
        if dlg.choice == "descartar":
            self.doc.drawings_dirty = False
            self.doc.modified = False
            self._drop_recovery()
            return True
        r = self.save_default()
        if r == "async":                 # el .mkv se guarda en segundo plano: lo pedido se hace cuando termine
            self._after_save = after
            return False
        return bool(r) and not self._unsaved()

    def close_video(self):
        """Cerrar el video y dejar la ventana vacía (pantalla de inicio)."""
        if self.doc.empty or not self._confirm_discard(after=self.close_video):
            return
        self.set_draw_mode(False)              # 3.4: antes de vaciar, así la ventana devuelve el ancho de la paleta
        self._set_notes_open(False)
        self.doc = Doc()
        self.sel = None
        self.loop_on = False
        self._apply_loop()
        self._drop_recovery()
        self.video.reset_zoom()
        self._thumb_hide()
        if self.watcher.files():
            self.watcher.removePaths(self.watcher.files())
        self.reload(0.0)

    # ================================================================ guardar (3.2)
    def save_default(self):
        """Guardar (Ctrl+S): si ya se guardó, en el mismo archivo; si no, como «Guardar como…».
        Devuelve True / False, o "async" si quedó guardando un .mkv en segundo plano."""
        if self.doc.empty:
            return False
        self._prepare_export("guardar")
        if self.doc.edit_path:
            return self._save_edit_to(self.doc.edit_path)
        if self.doc.firu_mkv and self.doc.file:
            if plain_movie(self.doc):
                return self._save_mkv(self.doc.file)
            return self.save_as()            # le hiciste cortes a un .mkv: preguntar cómo guardar
        return self.save_as()

    def _ask_save_kind(self) -> str | None:
        """Con cortes, uniones o imágenes: ¿edición (.firuedit) o video con los dibujos (.mkv)?"""
        mode = pref("save_kind", "preguntar")
        if mode in ("edicion", "mkv"):
            return mode
        dlg = ask(self, _("Este video tiene cortes o uniones. ¿Cómo lo guardo?"),
                  [("edicion", _("Edición (.firuedit)")), ("mkv", _("Video con dibujos (.mkv)"))],
                  detail=_("Edición: al instante y todo sigue editable, pero necesita los videos originales.\n"
                           "Video con dibujos: un solo archivo; el video se vuelve a comprimir y los cortes "
                           "quedan fijos."), pref_tab=_("General"))
        if dlg is None:
            return None
        if dlg.remember_pref and STORE:
            STORE.data["save_kind"] = dlg.choice
            STORE.save()
        return dlg.choice

    def save_as(self):
        """Guardar como…: siempre pregunta dónde y con qué nombre (nunca usa sólo el nombre del original)."""
        if self.doc.empty:
            return False
        self._prepare_export("guardar como")
        kind = "mkv" if plain_movie(self.doc) else self._ask_save_kind()
        if kind is None:
            return False
        base = Path(self.doc.edit_path or self.doc.file or str(Path.home() / _("Sin título")))
        if kind == "edicion":
            default = base.with_suffix(EDIT_EXT)
            out = ask_save_file(self, _("Guardar como edición"), str(default),
                                                     tr('Edición de FiruPlayer (*{a0})', a0=EDIT_EXT))
            if not out:
                return False
            if not out.lower().endswith(EDIT_EXT):
                out += EDIT_EXT
            return self._save_edit_to(out)
        stem = base.stem if (self.doc.firu_mkv or base.stem.endswith(_(" (dibujos)"))) else base.stem + _(" (dibujos)")
        default = base.with_name(stem + ".mkv")
        out = ask_save_file(self, _("Guardar video con dibujos"), str(default),
                                                 _("Video con dibujos (*.mkv)"))
        if not out:
            return False
        if not out.lower().endswith(".mkv"):
            out += ".mkv"
        same = os.path.normcase(os.path.abspath(out))
        mine = self.doc.firu_mkv and self.doc.file and same == os.path.normcase(os.path.abspath(self.doc.file))
        if not mine and same in {os.path.normcase(os.path.abspath(x)) for x in self.doc.sources()}:
            QMessageBox.warning(self, APP_NAME, _("Elegí otro nombre: ese es el video original."))
            return False
        return self._save_mkv(out)

    def _save_mkv(self, out: str):
        """Guardar un .mkv con todo: video (copiado si no hay edición; si no, comprimido de nuevo con calidad
        alta), notas como subtítulo, un capítulo por dibujo y los dibujos y notas adjuntos (editables)."""
        ffmpeg = find_tool("ffmpeg")
        if not ffmpeg:
            QMessageBox.warning(self, APP_NAME, _("No encontré ffmpeg. Tiene que estar en la misma carpeta que el "
                                                "programa."))
            return False
        from edicion import movie_fps, output_frame_map, temp_dir, MKV_EDIT_OPTS, mkv_copy_args, uniq
        apply_note_frames()
        plain = plain_movie(self.doc)
        spans = self.doc.drawing_spans()
        fps = movie_fps(self.doc)
        total = self.doc.total_frames()
        kmap = {k: k for k in range(total)} if plain else output_frame_map(self.doc, fps)
        # 3.5: un dibujo por pedazo visible, con su largo en cuadros del video guardado (ahí ya no hay tramos)
        total_out = (max(kmap.values()) + 1) if kmap else total
        ospans = out_spans(spans, kmap, total_out)          # en cuadros del video guardado
        items = saved_items(ospans, total_out)
        notes = {K: d.nota.strip() for K, d in items if d.nota.strip()}
        nlens = {K: d.cuadros for K, d in items if d.nota.strip()}
        p = Path(out)
        tmp = str(p.with_name(f".{p.stem}.firutmp.mkv"))
        try:
            W, H = self.doc.frame_size()
            attach = os.path.join(temp_dir(), f"guardar_{uniq()}.firudibujos")   # siempre (aunque no haya dibujos)
            base = Path(self.doc.file or out)
            DB.exportar(attach, items, {"nombre": base.name, "ancho": W, "alto": H, "cps": float(fps),
                                        "cuadros": self.doc.total_frames()})
            if plain:
                args = ["-nostdin"] + mkv_copy_args(self.doc, tmp, notes, attach, nlens)
            else:
                _pieces, gnotes, gnlens, starts = overlay_pieces(ospans)
                ov = {"pngs": {a: None for a in starts}, "starts": starts, "burn": False, "out": True,
                      "notes": gnotes, "note_lens": gnlens, "notes_mode": "subtitulos", "attach": attach}
                args = ["-nostdin"] + export_args_opts(self.doc, dict(MKV_EDIT_OPTS), tmp, self.fit_mode(), ov,
                                                       {"delay": self.doc.audio_delay})   # 3.6: queda aplicado
        except (OSError, ProbeError, ValueError) as e:
            QMessageBox.warning(self, APP_NAME, tr('No pude guardar:\n\n{a0}', a0=e))
            return False
        trace("guardar mkv:", out, "copia" if plain else "comprimido", f"{len(items)} dibujos")

        def done():
            # soltar el archivo: esta ventana y cualquier otra que tenga abierto ese mismo .mkv (en Windows no se puede
            # reemplazar un archivo abierto)
            target = os.path.normcase(os.path.abspath(out))
            others = [x for x in WINDOWS if x is not self and not x.doc.empty
                      and target in {os.path.normcase(os.path.abspath(q)) for q in x.doc.sources()}]
            t = self.position() if not self.doc.empty else 0.0
            for x in [self] + others:
                x._release_files()
            self._replace_when_free(tmp, out, lambda: finish(others, t), lambda e: failed_replace(e, others))

        def finish(others, t):
            keep_loop = self.loop_on
            geom = self.geometry()
            self.doc.modified = False
            self.doc.drawings_dirty = False
            ok = self.load_path(out)         # desde ahora la ventana trabaja sobre el .mkv guardado
            if ok and not (self.isMaximized() or self.isFullScreen()):
                self.sized = True            # 3.3: misma ventana, mismo lugar y tamaño (antes se centraba)
                self.setGeometry(geom)
            for x in others:
                try:
                    x.reload(min(x.position(), max(0.0, x.doc.duration - 1e-3)), play=False)
                except Exception:
                    pass
            if not ok:
                self._after_save = None
                return
            self.loop_on = keep_loop
            self._apply_loop()
            try:
                self.player.seek(min(t, max(0.0, self.doc.duration - 1e-3)), "absolute+exact")
            except Exception:
                pass
            self.player.pause = True
            after, self._after_save = getattr(self, "_after_save", None), None
            if after:
                QTimer.singleShot(0, after)

        def failed_replace(e, others):
            self._after_save = None
            QMessageBox.warning(self, APP_NAME, tr('No pude reemplazar el archivo (¿está abierto en otro programa?):\n\n{a0}\n\nEl resultado quedó en:\n{a1}', a0=e, a1=tmp))
            for x in [self] + others:
                try:
                    x.reload(0.0, play=False)
                except Exception:
                    pass

        def failed():
            self._after_save = None

        run_export(self, ffmpeg, args, self.doc.duration, tmp, done, success_message=False, on_fail=failed,
                   modal=True)                  # 3.6: guardar bloquea la ventana (al terminar se recarga el archivo)
        return "async"

    def _release_files(self):
        """Que mpv suelte los archivos de esta ventana (antes de reemplazar uno)."""
        self.cmd("stop")
        try:
            self.scrub_player.command("stop")
        except SystemError:
            pass
        self.scrub_url = None
        if self.watcher.files():
            self.watcher.removePaths(self.watcher.files())

    def _replace_when_free(self, tmp: str, out: str, on_ok, on_fail, tries: int = 25):
        """os.replace con reintentos: mpv suelta el archivo en su propio hilo, un instante después de «stop»."""
        try:
            os.replace(tmp, out)
        except OSError as e:
            if tries > 0:
                QTimer.singleShot(200, lambda: self._replace_when_free(tmp, out, on_ok, on_fail, tries - 1))
            else:
                on_fail(e)
            return
        on_ok()

    def _save_edit_to(self, path: str) -> bool:
        old_key = self.doc_key()
        try:
            self.doc.save_edit(path)
        except OSError as e:
            QMessageBox.warning(self, APP_NAME, tr('No pude guardar:\n\n{a0}', a0=e))
            return False
        self._drop_recovery()
        if STORE:
            if self.loop_on and old_key != self.doc_key():
                STORE.set_loop(self.doc_key(), True)
            STORE.add_recent(path)
        self._update_title()
        return True

    def overwrite(self):
        target = self.doc.file
        preset = preset_for_overwrite(target) if target else None
        if not preset:
            QMessageBox.information(self, APP_NAME, _("No puedo sobrescribir este tipo de archivo. "
                                                    "Usá Archivo → Exportar o Guardar como edición."))
            return
        p = Path(target)
        tmp = str(p.with_name(f".{p.stem}.firutmp{p.suffix}"))

        def done():
            self.cmd("stop")
            try:
                self.scrub_player.command("stop")
            except SystemError:
                pass
            self.scrub_url = None
            if self.watcher.files():
                self.watcher.removePaths(self.watcher.files())
            try:
                os.replace(tmp, target)
            except OSError as e:
                QMessageBox.warning(self, APP_NAME, tr('No pude reemplazar el archivo (¿está abierto en otro programa?):\n\n{a0}\n\nEl resultado quedó en:\n{a1}', a0=e, a1=tmp))
                self.reload(0.0, play=False)
                return
            keep_loop = self.loop_on
            self.load_path(target)
            self.loop_on = keep_loop
            self._apply_loop()
            self.player.pause = True

        self._run_export(preset, tmp, on_success=done, success_message=False,
                         sound={"delay": self.doc.audio_delay}, modal=True)   # 3.6: el desfase queda aplicado

    # ================================================================ exportar
    def _export_sound_choice(self, opts: dict) -> dict | None:
        """3.6: si el video exportado lleva audio y hay volumen arriba de 100 %, ecualizador o desfase de este
        archivo, preguntar cuáles van (casillas). {} si no hay nada; None si se canceló."""
        if opts.get("container") in ("gif", "seq") or (opts.get("container") != "audio"
                                                          and opts.get("acodec", "none") == "none"):
            return {}
        try:
            if not any(probe(sg.path).has_audio for sg in self.doc.segments):
                return {}
        except (OSError, ProbeError):
            return {}
        vol = int(self.vol.value())
        eq = eq_clean(pref("eq"))
        eqf = eq_filter(eq)
        delay = int(self.doc.audio_delay or 0)
        r = sonido.ask_export_sound(self, vol, bool(eqf), delay, pref("export_sound") or {})
        if r is None:
            trace("exportar: sonido (cancelado)")
            return None
        if r and STORE:
            STORE.data["export_sound"] = {**(pref("export_sound") or {}), **r}
            STORE.save()
        sound = {"volume": vol if r.get("volume") else 100, "eq": eqf if r.get("eq") else "",
                 "delay": delay if r.get("delay") else 0}
        if r:
            trace("exportar: sonido", sound)
        return sound
    def export(self, preset: str):
        if self.doc.empty:
            return
        choice = self._export_drawing_choice()
        if choice is None:
            return
        self._ov_choice = choice
        if preset == "custom":
            opts = pref("custom_export") or None
            if not opts:
                self.export_custom()
            else:
                self._export_opts_ask_file(opts, F.describe(opts), choice)
            return
        if preset == "whatsapp":
            self.send_whatsapp(choice)
            return
        from formatos import PRESET_OPTS
        sound = self._export_sound_choice(PRESET_OPTS[preset])
        if sound is None:
            return
        label, ext = PRESETS[preset]
        base = Path(self.doc.edit_path or self.doc.file or str(Path.home() / _("Sin título")))
        default = base.with_name(f"{base.stem}_{preset}{ext}")
        trace("exportar:", preset, "dibujos" if choice[0] else "sin dibujos", "| abro la ventana del nombre en", default.parent)
        out = ask_save_file(self, tr('Exportar — {a0}', a0=label), str(default), tr('Video (*{a0})', a0=ext))
        trace("exportar: ventana del nombre cerrada", "(cancelado)" if not out else out)
        if not out:
            return
        if not out.lower().endswith(ext):
            out += ext
        if os.path.normcase(os.path.abspath(out)) in {os.path.normcase(s) for s in self.doc.sources()}:
            QMessageBox.warning(self, APP_NAME, _("Elegí otro nombre: ese archivo se usa en esta película."))
            return
        self._run_export(preset, out, overlay_choice=choice, sound=sound)

    def send_whatsapp(self, choice=None):
        """Exportar para WhatsApp a una carpeta temporal y dejarlo listo para mandar (sin preguntar dónde guardar)."""
        if self.doc.empty:
            return
        if choice is None:
            choice = self._export_drawing_choice()
            if choice is None:
                return
        from formatos import PRESET_OPTS
        sound = self._export_sound_choice(PRESET_OPTS["whatsapp"])
        if sound is None:
            return
        base = Path(self.doc.edit_path or self.doc.file or "video")
        out = WA.temp_path_for(base.stem)
        self.player.pause = True

        def done():
            WA.copy_to_clipboard(out)
            mode = pref("whatsapp_open", "auto")
            opened = WA.open_whatsapp(mode) if mode != "no" else None
            pm = None
            if THUMBS is not None and not self.doc.empty:
                path, src, _ = self._slot_source(0.0)
                img = THUMBS.get(path, src)
                if img is not None:
                    pm = QPixmap.fromImage(img)
            if pm is None:
                pm = QPixmap(str(icon_path()))
            dlg = WA.SendDialog(self, out, pm, opened, mode if mode != "no" else "auto")
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()

        self._run_export("whatsapp", out, on_success=done, success_message=False, overlay_choice=choice, sound=sound)

    def export_custom(self):
        """Archivo → Exportar → Más formatos…: elegir formato, códec, calidad, tamaño, cps y audio."""
        if self.doc.empty:
            return
        choice = self._export_drawing_choice()
        if choice is None:
            return
        # con dibujos no se cambian los cuadros por segundo (un dibujo de un cuadro se perdería o se repetiría)
        dlg = ExportDialog(self, pref("custom_export") or dict(F.DEFAULT_CUSTOM), lock_fps=choice[0])
        if dlg.exec() != QDialog.Accepted:
            return
        opts = dlg.options()
        if STORE:
            STORE.data["custom_export"] = opts
            STORE.save()
        self._export_opts_ask_file(opts, F.describe(opts), choice)

    def _export_opts_ask_file(self, opts: dict, label: str, choice=None):
        if choice is None:
            choice = self._export_drawing_choice()
            if choice is None:
                return
        if choice[0]:
            opts = dict(opts, fps="orig")
        sound = self._export_sound_choice(opts)
        if sound is None:
            return
        ext = F.extension(opts)
        base = Path(self.doc.edit_path or self.doc.file or str(Path.home() / _("Sin título")))
        seq = opts["container"] == "seq"
        title = (_("Exportar — elegí carpeta y nombre (se numeran: nombre_00001…)") if seq else
                 tr("Exportar — {a0}", a0=label))
        default = base.with_name(f"{base.stem}{ext}") if seq else base.with_name(f"{base.stem}_export{ext}")
        trace("exportar:", label, "dibujos" if choice[0] else "sin dibujos", "| abro la ventana del nombre en", default.parent)
        out = ask_save_file(self, title, str(default), f"{ext[1:].upper()} (*{ext})")
        trace("exportar: ventana del nombre cerrada", "(cancelado)" if not out else out)
        if not out:
            return
        if not out.lower().endswith(ext):
            out += ext
        if os.path.normcase(os.path.abspath(out)) in {os.path.normcase(s) for s in self.doc.sources()}:
            QMessageBox.warning(self, APP_NAME, _("Elegí otro nombre: ese archivo se usa en esta película."))
            return
        ffmpeg = find_tool("ffmpeg")
        if not ffmpeg:
            QMessageBox.warning(self, APP_NAME, _("No encontré ffmpeg. Tiene que estar en la misma carpeta que el "
                                                "programa."))
            return
        overlay = self._build_overlay(choice[1], opts["container"]) if choice[0] and opts["container"] != "audio" \
            else None
        try:
            apply_note_frames()
            args = ["-nostdin"] + export_args_opts(self.doc, opts, out, self.fit_mode(), overlay, sound)
        except (OSError, ProbeError, ValueError) as e:
            QMessageBox.warning(self, APP_NAME, tr('No puedo exportar:\n\n{a0}', a0=e))
            return

        def done():
            self._write_notes_file(out, overlay)
            if seq:
                pat = sequence_pattern(out).replace("%05d", "[0-9]" * 5)
                n = len(glob.glob(glob.escape(str(Path(pat).parent)) + os.sep + Path(pat).name))
                info(self, tr('Listo: {a0} imágenes en\n{a1}', a0=n, a1=Path(out).parent))
            else:
                mb = os.path.getsize(out) / 1e6 if os.path.exists(out) else 0
                info(self, tr('Listo: {a0}  ({a1:.1f} MB)', a0=Path(out).name, a1=mb))

        run_export(self, ffmpeg, args, self.doc.duration, out, done, success_message=False)

    def _run_export(self, preset: str, out: str, on_success=None, success_message=True, overlay_choice=None,
                    sound: dict | None = None, modal: bool = False):
        apply_note_frames()
        ffmpeg = find_tool("ffmpeg")
        if not ffmpeg:
            QMessageBox.warning(self, APP_NAME, _("No encontré ffmpeg. Tiene que estar en la misma carpeta que el "
                                                "programa."))
            return
        overlay = None
        if overlay_choice and overlay_choice[0]:
            from formatos import PRESET_OPTS
            trace("exportar: armo las imágenes de los dibujos | notas:", overlay_choice[1])
            overlay = self._build_overlay(overlay_choice[1], PRESET_OPTS[preset]["container"])
            trace("exportar: imágenes listas", len(overlay.get("pngs", {})) if isinstance(overlay, dict) else "")
        try:
            args = ["-nostdin"] + export_args(self.doc, preset, out, self.fit_mode(), overlay, sound)
        except (OSError, ProbeError) as e:
            QMessageBox.warning(self, APP_NAME, tr('No puedo exportar:\n\n{a0}', a0=e))
            return

        def ok():
            self._write_notes_file(out, overlay)
            if on_success:
                on_success()
        run_export(self, ffmpeg, args, self.doc.duration, out, ok, success_message, modal=modal)

    # ===================================================================== UI
    # --- 3.6: exportar en segundo plano ---
    def _exporting_here(self) -> bool:
        return EXPORTS.active_of(self) is not None

    def _export_changed(self):
        try:
            here = self._exporting_here()
        except RuntimeError:
            return
        j = EXPORTS.active_of(self)
        if here:
            self.export_strip.setValue(int(j.fraction * 1000))
            self.export_strip.setToolTip(EXPORTS.status(self))
        shown = not self.export_strip.isHidden()
        if here != shown:
            self._layout_stage()             # (pone o saca la franja; en una ventana escondida no se ve igual)
        self.export_strip.set_running(here and self.isVisible())
        self._update_title()

    def _export_finished(self, job, ok):
        """Si la ventana se escondió para terminar de exportar, se cierra cuando terminan las suyas. Si no queda
        ninguna ventana a la vista ni nada por exportar, el programa se cierra."""
        try:
            if not self._close_after_export or EXPORTS.jobs_of(self):
                return
        except RuntimeError:
            return
        trace("exportar: terminó; cierro la ventana que estaba escondida", self._where() if not self.doc.empty else "")
        self.close()

    def _update_title(self):
        if self.doc.edit_path:
            name = Path(self.doc.edit_path).name
        elif self.doc.file:
            name = Path(self.doc.file).name
        elif not self.doc.empty:
            name = _("Sin título")
        else:
            name = APP_NAME
        exp = EXPORTS.status(self)            # 3.6: «Exportando 42 % · nombre»
        title = name if name == APP_NAME else f"{name}[*] — {APP_NAME}"
        self.setWindowTitle(f"{exp}  ·  {title}" if exp else title)
        self.setWindowModified(self.doc.modified and not self.doc.empty)
        self.lbl_title.setText((f"{exp}  ·  " if exp else "") + name
                               + (" •" if self.doc.modified and not self.doc.empty else ""))
        if self.doc.drawings and self.doc.drawings_dirty and hasattr(self, "rec_timer") \
                and not self.rec_timer.isActive():
            self.rec_timer.start()          # también los cortes hechos después del último dibujo (3.6: sin reiniciarlo:
                                            # el avance de una exportación llama acá cada medio segundo)
        self.a_undo.setEnabled(bool(self.doc.undo_stack))
        self.a_redo.setEnabled(bool(self.doc.redo_stack))

    def _update_welcome(self):
        show = self.doc.empty
        if show:
            self.welcome.refresh()
            self.welcome.setGeometry(self.video.rect())
        self.welcome.setVisible(show)
        self.welcome.raise_()

    def _fps(self) -> float:
        return (self.doc.segments[0].fps or 24) if not self.doc.empty else 24

    def _time_text(self, t: float) -> str:
        return fmt_time(self.doc.global_frame(t), self._fps(), self.doc.total_frames(), pref("time_mode", "tc"))

    def toggle_time_mode(self):
        mode = "tc" if pref("time_mode", "tc") == "cuadros" else "cuadros"
        if STORE:
            STORE.data["time_mode"] = mode
            STORE.save()
        for w in WINDOWS:
            w._size_time_button()
            w._refresh_ui()

    def _size_time_button(self):
        """Ancho fijo para el reloj, así no salta mientras reproduce."""
        n = max(1, self.doc.total_frames()) if not self.doc.empty else 1
        sample = fmt_time(n - 1, self._fps(), n, pref("time_mode", "tc"))
        sample = "".join("8" if ch.isdigit() else ch for ch in sample)
        fm = self.b_time.fontMetrics()
        self.b_time.setFixedWidth(fm.horizontalAdvance(sample) + 18)
        tip = (_("Número de cuadro (desde 1). Clic: ver timecode") if pref("time_mode", "tc") == "cuadros"
               else _("Timecode (el último número son los cuadros). Clic: ver número de cuadro"))
        self.b_time.setToolTip(tip)

    SUB_HOLD = 0.8          # segundos que queda una nota al reproducir, aunque dure un cuadro

    def _update_subtitle(self):
        """3.2: el subtítulo del archivo lo muestra Firu (mpv tiene sub-visibility=no). En un .mkv guardado por Firu no:
        ahí las notas ya están como dibujos editables. 3.7: en pausa, exacto en sus cuadros; al reproducir, cada nota
        queda por lo menos SUB_HOLD segundos (o hasta la que sigue): una de 1 cuadro pasaba entre dos miradas de este
        reloj (cada 40 ms) y casi nunca se veía."""
        txt = ""
        if not self.doc.empty and not self.doc.firu_mkv:
            try:
                playing = not self.player.pause and not self.scrubbing
                txt = (self.player.sub_text or "").strip()
                now = time.monotonic()
                if playing:
                    seen, at = self._sub_seen
                    if not txt and seen and now - at < 0.2:
                        txt = seen                    # pasó entre dos miradas
                    if txt and txt != self._sub_txt:
                        self._sub_until = now + self.SUB_HOLD
                    elif not txt and now < self._sub_until:
                        return                        # sigue la que está
                if txt:
                    seg = self.doc.segments[self.doc.locate(self.player.time_pos or 0.0)[0]]
                    if is_firu_mkv(seg.path):     # un .mkv de Firu dentro de una edición: sus notas ya son dibujos
                        txt = ""
            except Exception:
                txt = ""
        if txt == self._sub_txt:
            return
        self._sub_txt = txt
        self.sub_lbl.setText(txt)
        self.sub_lbl.setVisible(bool(txt))
        self._place_subtitle()

    def _place_subtitle(self):
        if not hasattr(self, "sub_lbl") or not self._sub_txt:
            return
        vw, vh = self.video.width(), self.video.height()
        self.sub_lbl.setMaximumWidth(max(120, int(vw * 0.9)))
        self.sub_lbl.adjustSize()
        bottom = (self.bar.height() + 10) if (self._floating() and self._overlay_on) else 12
        self.sub_lbl.move(max(0, (vw - self.sub_lbl.width()) // 2), max(0, vh - self.sub_lbl.height() - bottom))
        self.sub_lbl.raise_()

    def _refresh_ui(self):
        self._edge_n += 1
        if self._edge_n % 4 == 0:              # 3.4: flechitas de los bordes, cada ~160 ms
            self._edge_hover()
        self._update_subtitle()
        if self.doc.empty:
            self.timeline.set_state(0, 0, None, [])
            self.b_time.setText("0:00" if pref("time_mode", "tc") == "tc" else "1")
            self._set_play_icon(False)
            self.lbl_sel.setText("")
            return
        try:
            pos = self.player.time_pos
            paused = self.player.pause
        except Exception:
            return
        dur = self.doc.duration
        self.timeline.set_state(pos, dur, self.sel, self.doc.boundaries())
        t = self.timeline.position if self.scrubbing else (pos or 0.0)
        txt = self._time_text(t)
        if self.b_time.text() != txt:
            self.b_time.setText(txt)
        if self.sel:
            n = sum(x.frame_count() for x in self.doc.slice(*self.sel))
            sel_txt = tr("{a0} cuadros", a0=n)
        else:
            sel_txt = ""
        if self.lbl_sel.text() != sel_txt:
            self.lbl_sel.setText(sel_txt)
            self.lbl_sel.setToolTip(_("Largo del tramo marcado (I / O)") if sel_txt else "")
            self._layout_stage()
        playing = (not paused and not self.scrubbing) or (self.scrubbing and self.was_playing)
        self._set_play_icon(playing)
        still = bool(paused) or self.scrubbing or self.draw_mode
        # reproduciendo no se muestran dibujos: no hace falta mirar cada cuadro (la reproducción no hace trabajo de más)
        state = (still, self.doc.global_frame(t) if still else None, id(self.doc.drawings), id(self.doc.segments),
                 self.draw_mode, self.notes_open)
        if state != self._draw_state:
            self._draw_state = state
            self._refresh_draw_ui()

    def _set_play_icon(self, playing: bool):
        if self._play_state is playing:
            return
        self._play_state = playing
        self.b_play.setIcon(self.ic_pause if playing else self.ic_play)
        self.ov_play.setIcon(self.ic_pause_ov if playing else self.ic_play_ov)

    def _on_zoom(self, z: float):
        zoomed = z > 0
        self.ov_play.setVisible(zoomed)
        self.ov_zoom.setVisible(zoomed)
        self.ov_zoom.setText(tr('{a0:.1f}x  ·  quitar zoom', a0=2 ** z))
        self._place_overlay()

    def _place_overlay(self):
        if not hasattr(self, "welcome") or not hasattr(self, "bar"):
            return
        m = 14
        self.ov_play.adjustSize()
        self.ov_zoom.adjustSize()
        bottom = self.video.height() - m
        if self._floating() and self.bar.isVisible():      # que no quede tapado por la barra flotante
            bottom -= self.bar.height() + 10
        self.ov_play.move(m, bottom - self.ov_play.height())
        self.ov_zoom.move(m + self.ov_play.width() + 10, bottom - (self.ov_play.height() + self.ov_zoom.height()) // 2)
        r = self.video.rect()
        if self._floating():      # la pantalla de inicio no queda debajo de las barras
            r = r.adjusted(0, self.top.sizeHint().height(), 0, -(self.bar.sizeHint().height() + 20))
        self.welcome.setGeometry(r)

    def _refit(self):
        if self.isMaximized():
            self.showNormal()
        self.sized = False
        self._fit_window_to_video()

    def _fit_window_to_video(self):
        if self.sized or self.doc.empty:
            return
        if self.isMaximized() or self.isFullScreen():
            self.sized = True          # respetar la ventana maximizada / pantalla completa
            return
        try:
            vw, vh = self.player.dwidth, self.player.dheight
        except Exception:
            return
        if not vw or not vh:
            return
        self.sized = True
        scr = self.screen() or QApplication.primaryScreen()
        avail = scr.availableGeometry()
        dpr = scr.devicePixelRatio() or 1.0
        w, h = vw / dpr, vh / dpr
        extra_h = self._bars_extra()      # con las barras flotando, la ventana es del tamaño del video
        frame_extra = max(0, self.frameGeometry().height() - self.geometry().height())
        max_w = avail.width() * 0.95
        max_h = avail.height() * 0.95 - extra_h - frame_extra      # que la barra de abajo no quede tapada
        k = min(1.0, max_w / w, max_h / h)
        w, h = w * k, h * k
        min_w = MIN_W                    # para que entren los controles en un renglón
        if w < min_w:
            nw = min(float(min_w), max_w)
            h, w = min(max_h, h * nw / w), nw
        self.resize(int(w) + self._panel_extra(), int(h) + extra_h)
        g = self.frameGeometry()
        if self._cascaded:                 # 3.4: queda en cascada donde se abrió; sólo se mete en la pantalla
            x = max(avail.left(), min(g.x(), avail.right() + 1 - g.width()))
            y = max(avail.top(), min(g.y(), avail.bottom() + 1 - g.height()))
            self.move(QPoint(x, y))
            return
        g.moveCenter(avail.center())
        self.move(self._free_spot(g.topLeft(), avail))

    def _fit_window_to_change(self, before: tuple[int, int], after: tuple[int, int]):
        """3.7: la película cambió de tamaño (giro, recorte, deshacer): la ventana se ajusta y la imagen queda a la misma
        escala, sin saltar al centro de la pantalla. Usa los tamaños que ya sabe la edición: mpv tarda en informar el
        nuevo y a veces se medía el viejo. Maximizada o en pantalla completa no se toca."""
        if before == after or not (all(before) and all(after)) or self.isMaximized() or self.isFullScreen():
            return
        v = self.video.size()
        extra_w, extra_h = self.width() - v.width(), self.height() - v.height()      # paneles, barras fijas, franja
        want = min(v.width() / before[0], v.height() / before[1])
        memo = self._fit_memo
        if memo and memo[0] == self.size() and memo[1] == tuple(before):
            want = memo[2]                   # la vez pasada no entraba en la pantalla: al volver, la escala de antes
        avail = (self.screen() or QApplication.primaryScreen()).availableGeometry()
        frame = self.frameGeometry().size() - self.size()
        max_w = avail.width() * 0.95 - extra_w - frame.width()
        max_h = avail.height() * 0.95 - extra_h - frame.height()
        k = min(want, max_w / after[0], max_h / after[1])
        center = self.frameGeometry().center()
        self.resize(max(MIN_W, round(after[0] * k) + extra_w), max(1, round(after[1] * k) + extra_h))
        self._fit_memo = (self.size(), tuple(after), want)
        self.sized = True
        g = self.frameGeometry()
        g.moveCenter(center)
        self.move(max(avail.left(), min(g.x(), avail.right() + 1 - g.width())),
                  max(avail.top(), min(g.y(), avail.bottom() + 1 - g.height())))
        trace("ventana: se ajusta a", f"{after[0]}x{after[1]}", "escala", f"{k:.2f}", self.size().toTuple())

    def _free_spot(self, pos: QPoint, avail) -> QPoint:
        """Que una ventana que se abre no caiga exactamente arriba de otra (se centra igual que ella y no se nota
        que se abrió): se la corre en diagonal hasta un lugar libre."""
        others = [w.frameGeometry().topLeft() for w in WINDOWS if w is not self and w.isVisible()
                  and not w.isMinimized()]
        tries = 0
        while any(abs(o.x() - pos.x()) < CASCADE // 2 and abs(o.y() - pos.y()) < CASCADE // 2 for o in others) \
                and tries < 12:
            pos = pos + QPoint(CASCADE, CASCADE)
            if pos.x() + 200 > avail.right() or pos.y() + 150 > avail.bottom():
                pos = QPoint(avail.left() + CASCADE, avail.top() + CASCADE)
            tries += 1
        return pos

    # ================================================================== ayuda
    def show_help(self):
        """Botón Atajos / F1: Preferencias → Atajos (de fábrica), o la ventana de lectura con «Modificar…»."""
        if pref("atajos_btn", "prefs") == "prefs":
            self.show_prefs(tab="atajos")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(_("Atajos de teclado"))
        dlg.resize(560, 600)
        tb = QTextBrowser(dlg)
        c = tema.help_colors(tema.T)
        tb.setHtml(help_html().replace("#b9a8ff", c["h"]).replace("color: white", f"color: {c['k']}"))
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(0, 0, 0, 8)
        lay.addWidget(tb)
        row = QHBoxLayout()
        row.addStretch()
        bm = QPushButton(_("Modificar…"))
        bm.clicked.connect(lambda: (dlg.accept(), self.show_prefs(tab="atajos")))
        bc = QPushButton(_("Cerrar"))
        bc.setDefault(True)
        bc.clicked.connect(dlg.accept)
        row.addWidget(bm)
        row.addWidget(bc)
        row.addSpacing(8)
        lay.addLayout(row)
        dlg.exec()

    def show_prefs(self, tab: str | None = None):
        dlg = PrefsDialog(self)
        if tab == "atajos":
            dlg.tabs.setCurrentWidget(dlg.keys)
        if dlg.exec() == QDialog.Accepted:
            for w in WINDOWS:
                w.apply_prefs()

    def show_about(self):
        AboutDialog(self).exec()

    def show_tutorial(self):
        """Ayuda → Tutorial y configuración inicial → Asistente: se puede repetir cuando se quiera."""
        import bienvenida
        res = bienvenida.run_wizard(sys.modules[__name__], repeat=True)
        if res.open_prefs:
            self.show_prefs(tab="atajos")

    def show_lesson(self, steps: list[str]):
        import bienvenida
        if bienvenida.run_lesson(sys.modules[__name__], steps) is None:
            info(self, _("No pude preparar el video de práctica."))

    # ================================================================== cierre
    def focusNextPrevChild(self, next_: bool) -> bool:
        return False            # Tab es el atajo del modo dibujo, no «pasar al botón siguiente»

    def closeEvent(self, e):
        mine = EXPORTS.jobs_of(self)               # 3.6: todavía exporta algo de esta ventana
        if mine and self._close_after_export:
            self.hide()
            e.ignore()
            return
        choice = None
        if mine:                                   # primero qué hacer con la exportación; después, lo sin guardar
            choice = ask_keep_or_cancel(self, EXPORTS.running if EXPORTS.running in mine else mine[0])
            trace("cerrar mientras exporta:", choice or "volver", self._where() if not self.doc.empty else "")
            if choice is None:
                e.ignore()
                return
        if not self._close_after_export and not self._confirm_discard(after=self.close):
            e.ignore()
            return
        mine = EXPORTS.jobs_of(self)               # (pudo terminar mientras se preguntaba)
        if mine and choice == "seguir":
            self._close_after_export = True
            if EXPORTS.running in mine:
                EXPORTS.send_to_background()
            try:
                self.player.pause = True           # escondida no tiene que sonar
            except Exception:
                pass
            self.hide()
            EXPORTS._refresh()                     # (el ícono junto al reloj si no queda ninguna a la vista)
            e.ignore()
            return
        for j in list(mine):
            EXPORTS.cancel(j)
        QApplication.instance().removeEventFilter(self)
        for sig, slot in ((EXPORTS.changed, self._export_changed), (EXPORTS.finished, self._export_finished)):
            try:
                sig.disconnect(slot)
            except (RuntimeError, TypeError):
                pass
        sync_forget(self, "(se cerró)")
        self._set_edge_cursor(Qt.Edges())
        if self.vol_save_timer.isActive() and STORE:
            STORE.save()
        for tm in (self.ui_timer, self.watch_timer, self.audio_timer, self.seek_guard, self.prefetch_timer,
                   self.hide_timer, self.vol_save_timer, self.draw_timer, self.rec_timer):
            tm.stop()
        self._drop_recovery()
        if THUMBS is not None:
            try:
                THUMBS.ready.disconnect(self._thumb_ready)
            except (RuntimeError, TypeError):
                pass
        self.video.shutdown()
        for p in (self.player, self.scrub_player):
            try:
                p.terminate()
            except Exception:
                pass
        if self in WINDOWS:
            WINDOWS.remove(self)
        refresh_audio_focus()
        super().closeEvent(e)
        QTimer.singleShot(0, maybe_quit)


LICENSES = [   # (nombre, para qué, licencia, sitio)
    ("mpv", "Reproducción", "GPL v2+ o LGPL v2.1+, según la compilación", "https://mpv.io"),
    ("python-mpv", "Conexión con mpv", "GPL v2+ / LGPL v2.1+", "https://github.com/jaseg/python-mpv"),
    ("FFmpeg", "Exportación y miniaturas", "LGPL v2.1+ o GPL, según la compilación", "https://ffmpeg.org"),
    ("Qt y PySide6", "Ventanas y botones", "LGPL v3", "https://www.qt.io/qt-for-python"),
    ("Python", "Lenguaje del programa", "Python Software Foundation License", "https://www.python.org"),
]


def licenses_html() -> str:
    rows = "".join(f'<p><b>{n}</b> — {_(what)}<br>{_("Licencia")}: {_(lic)}<br><a href="{url}">{url}</a></p>'
                   for n, what, lic, url in LICENSES)
    return (f"<p>{_('FiruPlayer usa estos programas libres. El instalador no los incluye: los baja de sus sitios oficiales.')}</p>"
            + rows)


class AboutDialog(QDialog):
    """Ayuda → Acerca de: versión, fecha y hora de compilación, autoría, y cuatro botones (copiar la información para
    pedir ayuda, abrir el tutorial, licencias y la carpeta de preferencias, donde está errores.log)."""

    def __init__(self, win: "PlayerWindow"):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(tr("Acerca de {a0}", a0=APP_NAME))
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        pic = QLabel()
        pic.setPixmap(QPixmap(str(icon_path())).scaledToWidth(72, Qt.SmoothTransformation))
        pic.setAlignment(Qt.AlignTop)
        top.addWidget(pic)
        self.text = QLabel(self.info_html())
        self.text.setTextFormat(Qt.RichText)
        self.text.setWordWrap(True)
        self.text.setMinimumWidth(380)
        self.text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        top.addWidget(self.text, 1)
        lay.addLayout(top)
        row = QHBoxLayout()
        self.b_copy = QPushButton(_("Copiar información"))
        self.b_copy.setToolTip(_("Copia la versión y los datos de tu equipo, para pegarlos cuando pidas ayuda."))
        self.b_copy.clicked.connect(self.copy_info)
        self.b_tut = QPushButton(_("Tutorial"))
        self.b_tut.clicked.connect(self.open_tutorial)
        self.b_lic = QPushButton(_("Licencias y créditos…"))
        self.b_lic.clicked.connect(self.show_licenses)
        self.b_dir = QPushButton(_("Carpeta de preferencias"))
        self.b_dir.setToolTip(_("Ahí está «errores.log», por si hay que mandarlo."))
        self.b_dir.clicked.connect(self.open_folder)
        for b in (self.b_copy, self.b_tut, self.b_lic, self.b_dir):
            row.addWidget(b)
        lay.addLayout(row)
        close = QPushButton(_("Cerrar"))
        close.setDefault(True)
        close.clicked.connect(self.accept)
        end = QHBoxLayout()
        end.addStretch(1)
        end.addWidget(close)
        lay.addLayout(end)

    def info_html(self) -> str:
        return (f"<b>{APP_NAME} {APP_VERSION}</b><br>{_('Reproductor y editor liviano para revisar y editar video.')}"
                f"<br><br>{_('Creado por Juan Manuel Alderete Núñez con colaboración de Gabriel Elías Sabsay.')}"
                f"<br><br>{_('Usa mpv (reproducción) y FFmpeg (exportación).')}<br><br>{build_when()}")

    def info_text(self) -> str:
        """Lo que se copia: versión, compilación y el entorno, en texto plano."""
        import platform
        try:
            import PySide6
            from PySide6.QtCore import qVersion
            qt = f"PySide6 {PySide6.__version__} / Qt {qVersion()}"
        except Exception:
            qt = "?"
        try:
            mv = str(self.win.player.mpv_version)
        except Exception:
            mv = "?"
        ff = "?"
        exe = find_tool("ffmpeg")
        if exe:
            try:
                r = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW)
                ff = (r.stdout or "").splitlines()[0].strip() or "?"
            except Exception:
                pass
        return "\n".join([
            f"{APP_NAME} {APP_VERSION}",
            re.sub(r"<[^>]+>", "", build_when()),
            f"{_('Idioma')}: {idioma.LANG}",
            f"{_('Sistema')}: {platform.platform()}",
            f"Python {platform.python_version()}",
            qt, mv, f"FFmpeg: {ff}",
            f"{_('Preferencias')}: {STORE.path.parent}",
        ])

    def copy_info(self):
        QApplication.clipboard().setText(self.info_text())
        self.b_copy.setText(_("¡Copiado!"))
        QTimer.singleShot(1800, lambda: self.b_copy.setText(_("Copiar información")))

    def open_tutorial(self):
        self.accept()
        self.win.show_tutorial()

    def show_licenses(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(_("Licencias y créditos"))
        dlg.resize(520, 440)
        tb = QTextBrowser(dlg)
        tb.setOpenExternalLinks(True)
        tb.setHtml(licenses_html())
        lay = QVBoxLayout(dlg)
        lay.addWidget(tb)
        ok = QPushButton(_("Cerrar"))
        ok.clicked.connect(dlg.accept)
        lay.addWidget(ok, 0, Qt.AlignRight)
        dlg.exec()

    def open_folder(self):
        folder = STORE.path.parent
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))


class AngleDialog(QDialog):
    """Ángulo…: grados a girar de más (positivo = sentido horario). La pantalla muestra la vista previa mientras se escribe."""

    def __init__(self, win: "PlayerWindow", from_playhead: bool = False):
        super().__init__(win)
        self.win, self.from_playhead = win, from_playhead
        self.setWindowTitle(_("Girar un ángulo"))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(_("Grados a girar de más (positivo = sentido de las agujas del reloj):")))
        self.spin = QDoubleSpinBox()
        self.spin.setDecimals(2)
        self.spin.setRange(-360.0, 360.0)
        self.spin.setSingleStep(0.5)
        self.spin.setSuffix(" °")
        self.spin.setValue(0.0)
        lay.addWidget(self.spin)
        row = QHBoxLayout()
        row.addStretch(1)
        ok = QPushButton(_("Aceptar"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        no = QPushButton(_("Cancelar"))
        no.clicked.connect(self.reject)
        row.addWidget(ok)
        row.addWidget(no)
        lay.addLayout(row)
        self.spin.valueChanged.connect(lambda v: win.preview_angle(v, from_playhead))

    def value(self) -> float:
        return float(self.spin.value())


class ExportDialog(QDialog):
    """Exportar a cualquier formato: contenedor, códec, calidad, tamaño, cuadros por segundo y audio."""

    def __init__(self, parent, opts: dict, lock_fps: bool = False):
        super().__init__(parent)
        self.lock_fps = lock_fps
        self.setWindowTitle(_("Exportar — más formatos"))
        self.setMinimumWidth(540)
        self._loading = True
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)
        self.c_cont, self.c_v, self.c_q = QComboBox(), QComboBox(), QComboBox()
        self.c_size, self.c_fps, self.c_a = QComboBox(), QComboBox(), QComboBox()
        for k, d in F.CONTAINERS.items():
            self.c_cont.addItem(_(d["label"]), k)
        for k, lab in F.SIZES:
            self.c_size.addItem(_(lab), k)
        for k, lab in F.FPS:
            self.c_fps.addItem(_(lab), k)
        self.l_v, self.l_q = QLabel(_("Códec de video")), QLabel(_("Calidad"))
        self.l_size, self.l_fps, self.l_a = QLabel(_("Tamaño")), QLabel(_("Cuadros por segundo")), QLabel(_("Audio"))
        form.addRow(_("Formato"), self.c_cont)
        form.addRow(self.l_v, self.c_v)
        form.addRow(self.l_q, self.c_q)
        form.addRow(self.l_size, self.c_size)
        form.addRow(self.l_fps, self.c_fps)
        form.addRow(self.l_a, self.c_a)
        lay.addLayout(form)
        self.summary = QLabel()
        self.summary.setObjectName("hint")
        self.summary.setWordWrap(True)
        lay.addSpacing(4)
        lay.addWidget(self.summary)
        row = QHBoxLayout()
        row.addStretch()
        cancel, ok = QPushButton(_("Cancelar")), QPushButton(_("Exportar…"))
        ok.setDefault(True)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)
        self.c_cont.currentIndexChanged.connect(self._fill)
        for cb in (self.c_v, self.c_q, self.c_size, self.c_fps, self.c_a):
            cb.currentIndexChanged.connect(self._changed)
        self._want = dict(opts)
        self._select(self.c_cont, opts.get("container", "mov"))
        self._fill()
        self._loading = False
        self._changed()

    @staticmethod
    def _select(cb: QComboBox, value) -> bool:
        i = cb.findData(value)
        if i >= 0 and cb.model().item(i).isEnabled():
            cb.setCurrentIndex(i)
            return True
        return False

    @staticmethod
    def _add(cb: QComboBox, label: str, data, enabled: bool):
        cb.addItem(label if enabled else tr('{a0}  (no disponible)', a0=label), data)
        if not enabled:
            cb.model().item(cb.count() - 1).setEnabled(False)

    @staticmethod
    def _first_enabled(cb: QComboBox):
        for i in range(cb.count()):
            if cb.model().item(i).isEnabled():
                cb.setCurrentIndex(i)
                return

    def _fill(self, *_a):
        c = self.c_cont.currentData()
        cd = F.CONTAINERS[c]
        loading, self._loading = self._loading, True
        self.c_v.clear()
        for v in cd["v"]:
            self._add(self.c_v, F.vcodec_label(c, v), v, F.vcodec_ok(c, v))
        self.c_a.clear()
        for a in cd["a"]:
            self._add(self.c_a, F.acodec_label(c, a), a, F.acodec_ok(a))
        if not self._select(self.c_v, self._want.get("vcodec")):
            self._first_enabled(self.c_v)
        if not self._select(self.c_a, self._want.get("acodec")):
            self._first_enabled(self.c_a)
        self._select(self.c_size, self._want.get("size", "orig"))
        self._select(self.c_fps, "orig" if self.lock_fps else self._want.get("fps", "orig"))
        self.c_fps.setEnabled(not self.lock_fps)
        if self.lock_fps:
            self.c_fps.setToolTip(_("Con dibujos no se pueden cambiar: cada dibujo dura un cuadro."))
        is_video = c != "audio"
        show_v = is_video and c != "gif"
        for w in (self.l_v, self.c_v):
            w.setVisible(show_v)
        for w in (self.l_size, self.c_size, self.l_fps, self.c_fps):
            w.setVisible(is_video)
        has_a = bool(cd["a"])
        self.l_a.setVisible(has_a)
        self.c_a.setVisible(has_a)
        self.l_a.setText(_("Formato de audio") if c == "audio" else _("Audio"))
        self.l_v.setText(_("Imagen") if c == "seq" else _("Códec de video"))
        self._loading = loading
        self._changed()

    def options(self) -> dict:
        c = self.c_cont.currentData()
        v = "gif" if c == "gif" else (None if c == "audio" else self.c_v.currentData())
        return dict(container=c, vcodec=v, quality=self.c_q.currentData() or self._want.get("quality", "high"),
                    size=self.c_size.currentData() if self.c_size.currentData() is not None else "orig",
                    fps=self.c_fps.currentData() or "orig", acodec=self.c_a.currentData() or "none")

    def _changed(self, *_a):
        if self._loading:
            return
        o = self.options()
        self._want.update({k: v for k, v in o.items() if v is not None})
        cur_q = self._want.get("quality", "high")
        self.c_q.blockSignals(True)
        self.c_q.clear()
        for (k, _lab), text in zip(F.QUALITIES, F.quality_labels(o)):
            self.c_q.addItem(text, k)
        self._select(self.c_q, cur_q)
        self.c_q.blockSignals(False)
        hq = F.has_quality(o)
        self.l_q.setVisible(hq)
        self.c_q.setVisible(hq)
        o = self.options()
        extra = ""
        if o["container"] == "seq":
            extra = "\n" + _("Se guarda una imagen por cuadro, numeradas: nombre_00001, nombre_00002…")
        elif o["container"] == "gif":
            extra = "\n" + _("Los GIF no tienen sonido y pesan mucho: conviene bajar el tamaño y los cuadros por "
                              "segundo.")
        self.summary.setText(_("Va a quedar: ") + F.describe(o) + extra)


class KeyCaptureDialog(QDialog):
    """"Apretá la combinación de teclas": captura un atajo (Esc cancela)."""

    def __init__(self, parent, action_name: str):
        super().__init__(parent)
        self.setWindowTitle(_("Nuevo atajo"))
        self.seq: str | None = None
        lay = QVBoxLayout(self)
        t = QLabel(tr('Apretá la combinación de teclas para:\n«{a0}»', a0=action_name))
        t.setObjectName("dlgTitle")
        t.setAlignment(Qt.AlignCenter)
        self.show_lbl = QLabel("…")
        self.show_lbl.setAlignment(Qt.AlignCenter)
        self.show_lbl.setStyleSheet("font-size: 20px; padding: 14px;")
        hint = QLabel(_("Por ejemplo Ctrl+Shift+Z, o una sola tecla como A.   Esc: cancelar"))
        hint.setObjectName("hint")
        hint.setAlignment(Qt.AlignCenter)
        for w in (t, self.show_lbl, hint):
            lay.addWidget(w)
        self.setMinimumWidth(380)

    def event(self, e):
        # tomar también Tab, flechas, etc. antes de que el diálogo las use para moverse
        if e.type() == QEvent.ShortcutOverride:
            e.accept()
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        k = e.key()
        if k == Qt.Key_Escape and e.modifiers() == Qt.NoModifier:
            self.reject()
            return
        if k in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr, Qt.Key_unknown):
            mods = QKeySequence(e.modifiers().value).toString(QKeySequence.NativeText)
            self.show_lbl.setText(mods + "…" if mods else "…")
            return
        mods = e.modifiers() & (Qt.ControlModifier | Qt.ShiftModifier | Qt.AltModifier | Qt.MetaModifier)
        if mods == Qt.AltModifier and k == Qt.Key_F4:
            return                                   # Alt+F4 es de Windows
        self.seq = QKeySequence(QKeyCombination(mods, Qt.Key(k))).toString(QKeySequence.PortableText)
        self.show_lbl.setText(key_text(self.seq))
        QTimer.singleShot(350, self.accept)


class ShortcutsPage(QWidget):
    """Preferencias → Atajos: ver y cambiar los atajos de teclado."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.work: dict[str, list[str]] = {sid: shortcut_keys(sid) for sid in SHORTCUT_DEFAULTS}
        lay = QVBoxLayout(self)
        hint = QLabel(_("Elegí una acción y tocá «Modificar…»: después apretá la combinación de teclas nueva.\n"
                      "«Alt» sola (fijar las barras) y Alt+F4 (cerrar) no se pueden cambiar."))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([_("Menú"), _("Acción"), _("Atajo")])
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.doubleClicked.connect(lambda *_: self.modify())
        self.table.currentCellChanged.connect(lambda *_a: self._show_detail())
        self.table.setMouseTracking(True)
        self.table.cellEntered.connect(lambda r, _c: self._show_detail(r))
        lay.addWidget(self.table, 1)
        self.detail = QLabel(" ")
        self.detail.setObjectName("hint")
        self.detail.setWordWrap(True)
        self.detail.setMinimumHeight(40)
        self.detail.setTextFormat(Qt.RichText)
        lay.addWidget(self.detail)
        row = QHBoxLayout()
        self.b_mod = QPushButton(_("Modificar…"))
        self.b_add = QPushButton(_("Agregar otro…"))
        self.b_del = QPushButton(_("Quitar"))
        self.b_def = QPushButton(_("De fábrica"))
        self.b_all = QPushButton(_("Todos de fábrica"))
        self.b_mod.clicked.connect(self.modify)
        self.b_add.clicked.connect(lambda: self.modify(add=True))
        self.b_del.clicked.connect(self.remove)
        self.b_def.clicked.connect(self.reset_one)
        self.b_all.clicked.connect(self.reset_all)
        for b in (self.b_mod, self.b_add, self.b_del, self.b_def):
            row.addWidget(b)
        row.addStretch()
        row.addWidget(self.b_all)
        lay.addLayout(row)
        self.order = sorted(SHORTCUT_DEFAULTS, key=lambda k: (MENU_ORDER.get(SHORTCUT_LABELS[k][0], 99),
                                                              list(SHORTCUT_DEFAULTS).index(k)))
        self._fill()

    def _fill(self, keep: str | None = None):
        self.table.setRowCount(0)
        fixed = [("Ver", "Fijar / soltar las barras", _("Alt (sola)")), ("Archivo", "Cerrar la ventana", "Alt+F4")]
        for sid in self.order:
            grp, name = SHORTCUT_LABELS[sid]
            self._row(_(grp) if grp else "—", _(name), ", ".join(key_text(k) for k in self.work[sid])
                      or _("(sin atajo)"), sid, name)
        for grp, name, k in fixed:
            self._row(_(grp), _(name), k, None, name)
        if keep:
            for r in range(self.table.rowCount()):
                if self.table.item(r, 0).data(Qt.UserRole) == keep:
                    self.table.selectRow(r)
                    self.table.scrollToItem(self.table.item(r, 0))

    def _row(self, grp, name, keys, sid, name_es=""):
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, txt in enumerate((grp, name, keys)):
            it = QTableWidgetItem(txt)
            it.setData(Qt.UserRole, sid)
            it.setData(Qt.UserRole + 1, name_es)
            det = SHORTCUT_DETAILS.get(name_es)
            if det:
                it.setToolTip(_(det))
            if sid is None:
                it.setForeground(QColor(tema.T["text2"]))
            self.table.setItem(r, c, it)

    def _show_detail(self, r: int | None = None):
        """El detalle del atajo del renglón elegido (o del que tiene el mouse encima)."""
        r = self.table.currentRow() if r is None else r
        if r < 0 or self.table.item(r, 0) is None:
            self.detail.setText(" ")
            return
        name_es = self.table.item(r, 0).data(Qt.UserRole + 1) or ""
        keys = self.table.item(r, 2).text()
        det = SHORTCUT_DETAILS.get(name_es, "")
        self.detail.setText(tr('<b>{a0}</b> — {a1}', a0=self.table.item(r, 1).text(), a1=keys) + (tr('<br>{a0}', a0=_(det)) if det else ""))

    def _current(self) -> str | None:
        r = self.table.currentRow()
        if r < 0:
            return None
        return self.table.item(r, 0).data(Qt.UserRole)

    def modify(self, add: bool = False):
        sid = self._current()
        if sid is None:
            return
        dlg = KeyCaptureDialog(self, _(SHORTCUT_LABELS[sid][1]))
        if dlg.exec() != QDialog.Accepted or not dlg.seq:
            return
        seq = dlg.seq
        if seq in ("Alt+F4",):
            return
        norm = QKeySequence(seq)
        for other, keys in self.work.items():
            if other != sid and any(QKeySequence(k) == norm for k in keys):
                r = QMessageBox.question(self, _("Atajo en uso"),
                                         tr("{keys} ya lo usa «{action}».\n\n¿Se lo saco a esa acción y se lo "
                                            "pongo a esta?", keys=key_text(seq), action=_(SHORTCUT_LABELS[other][1])),
                                         QMessageBox.Yes | QMessageBox.No)
                if r != QMessageBox.Yes:
                    return
                self.work[other] = [k for k in keys if QKeySequence(k) != norm]
        cur = [k for k in self.work[sid] if QKeySequence(k) != norm]
        self.work[sid] = (cur + [seq]) if add else [seq]
        self._fill(sid)

    def remove(self):
        sid = self._current()
        if sid is not None:
            self.work[sid] = []
            self._fill(sid)

    def reset_one(self):
        sid = self._current()
        if sid is not None:
            self.work[sid] = list(SHORTCUT_DEFAULTS[sid])
            self._fill(sid)

    def reset_all(self):
        self.work = {sid: list(v) for sid, v in SHORTCUT_DEFAULTS.items()}
        self._fill()

    def result(self) -> dict[str, list[str]]:
        """Sólo lo que difiere de fábrica."""
        out = {}
        for sid, keys in self.work.items():
            if [QKeySequence(k) for k in keys] != [QKeySequence(k) for k in SHORTCUT_DEFAULTS[sid]]:
                out[sid] = keys
        return out


# detalle de cada atajo (Preferencias → Atajos: al elegir el renglón o pasar el mouse)
SHORTCUT_DETAILS = {
    "Nuevo": "Abre una ventana vacía, para pegar tramos o soltar videos.",
    "Abrir": "Abre videos, imágenes o ediciones (.firuedit). Cada uno en su ventana.",
    "Guardar (como diga Preferencias)": "De fábrica guarda como edición: apunta a los originales y recuerda los "
                                        "cortes. Se cambia en Preferencias → General.",
    "Guardar sobrescribiendo el video": "Genera el video de nuevo con los cambios y reemplaza el archivo.",
    "Elegir el formato": "Despliega la lista de formatos para exportar, igual que el botón Exportar de arriba.",
    "Más formatos": "Exportar eligiendo formato, códec, calidad, tamaño, cuadros por segundo y audio.",
    "Deshacer": "Vuelve atrás el último cambio de la edición.",
    "Rehacer": "Vuelve a hacer lo que se deshizo.",
    "Borrar (tramo marcado o cuadro actual)": "Borra el tramo marcado con I / O y une lo que queda. Sin tramo "
                                              "marcado, borra el cuadro actual.",
    "Recortar a la selección": "Se queda sólo con el tramo marcado.",
    "Girar a la derecha": "Gira 90° hacia la derecha el tramo marcado con I / O o, si no hay, toda la película.",
    "Girar a la izquierda": "Gira 90° hacia la izquierda el tramo marcado o toda la película.",
    "Espejo horizontal": "Invierte izquierda y derecha del tramo marcado o de toda la película.",
    "Espejo vertical": "Invierte arriba y abajo del tramo marcado o de toda la película.",
    "Ángulo": "Gira los grados que escribas (sentido horario), con vista previa. Suma al giro que ya tenga.",
    "Restablecer el giro": "Vuelve a la orientación original el tramo marcado o toda la película.",
    "Marcar entrada": "El cuadro actual es el primero del tramo marcado.",
    "Marcar salida": "El cuadro actual es el último del tramo marcado.",
    "Pegar": "Pega antes del cuadro actual. Sirve entre ventanas.",
    "Loop": "Repite el video (se recuerda por archivo). Con un tramo marcado, repite sólo el tramo.",
    "Reproducir todas las ventanas a la vez": "Super play: todas las ventanas se paran en el cuadro de la ventana "
                                              "activa y arrancan juntas.",
    "Play / pausa": "También con un clic en el video (sin zoom).",
    "Cuadro siguiente": "Avanza un cuadro. En Preferencias → Sonido se puede pedir que suene.",
    "Cuadro anterior": "Retrocede un cuadro.",
    "Más lento": "25 % · 50 % · 100 % · 200 %, con audio.",
    "Más rápido": "25 % · 50 % · 100 % · 200 %, con audio.",
    "Acercar": "Zoom. También con la rueda del mouse, hacia donde apunta.",
    "Alejar": "Menos zoom.",
    "Sin zoom": "Quita el zoom y recentra. También con el botón del medio del mouse.",
    "Pantalla completa": "También con doble clic en el video (con zoom, lo mantiene). Esc para salir.",
    "Mostrar los íconos de arriba": "Muestra o esconde la barra de íconos. También con la flechita de arriba.",
    "Fijar / soltar las barras": "Las barras quedan fijas por fuera del video (otra vez: vuelven a flotar). "
                                 "No se puede cambiar.",
    "Cerrar la ventana": "Como en cualquier programa de Windows. No se puede cambiar.",
    "Silenciar": "También con un clic en el parlante.",
    "Subir volumen": "También con la rueda del mouse sobre el parlante.",
    "Bajar volumen": "También con la rueda del mouse sobre el parlante.",
    "Atajos de teclado": "Abre esta lista (Preferencias → Atajos de teclado).",
    "Modo dibujo": "Tab prende y apaga el modo dibujo: el video se pausa y arrastrar dibuja en el cuadro actual.",
    "Panel de notas": "Abre o cierra el panel de notas, a la derecha. Elegir una nota va a su cuadro.",
    "Herramientas de dibujo": "Abre o cierra la paleta de dibujo, a la izquierda del video (igual que la flechita "
                              "del borde izquierdo). En modo video, entra al modo dibujo con la paleta abierta.",
    "Dibujo siguiente": "Va al cuadro del dibujo siguiente.",
    "Dibujo anterior": "Va al cuadro del dibujo anterior.",
    "Exportar sólo los dibujos": "Guarda los dibujos y sus notas en un archivo que se puede abrir sobre otro video "
                                 "(por ejemplo el render nuevo).",
    "Importar dibujos": "Pone los dibujos de un archivo sobre esta película, en los mismos números de cuadro.",
}


MENU_ORDER = {"Archivo": 0, "Edición": 1, "Reproducción": 2, "Ver": 3, "Dibujos": 4, "Sonido": 5, "Ayuda": 6, "": 7}


class PrefsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Preferencias"))
        self.setMinimumWidth(560)
        outer = QVBoxLayout(self)
        tabs = QTabWidget()
        outer.addWidget(tabs)

        # --- General ---
        gen = QWidget()
        lay = QVBoxLayout(gen)
        lay.setSpacing(8)
        g1 = QGroupBox(_("Guardar (Ctrl+S)"))
        v1 = QVBoxLayout(g1)
        self.c_savekind = QComboBox()
        for key, label in (("preguntar", _("Preguntar")), ("edicion", _("Edición (.firuedit)")),
                           ("mkv", _("Video con dibujos (.mkv)"))):
            self.c_savekind.addItem(label, key)
        self.c_savekind.setCurrentIndex(max(0, self.c_savekind.findData(pref("save_kind", "preguntar"))))
        h1 = QHBoxLayout()
        h1.addWidget(QLabel(_("Con cortes o uniones, guardar como:")))
        h1.addWidget(self.c_savekind, 1)
        hint = QLabel(_("Edición: al instante y todo editable, necesita los videos originales. Video con dibujos: un "
                        "solo archivo con todo adentro. Un video sin cortes se guarda siempre como .mkv, sin "
                        "volver a comprimir."))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        v1.addLayout(h1)
        v1.addWidget(hint)
        self.c_native = QCheckBox(_("Usar la ventana de archivos de Windows (a veces se traba)"))
        self.c_native.setChecked(bool(pref("native_dialogs", False)))
        self.c_native.setToolTip(_("De fábrica Firu usa su propia ventana para abrir, guardar y exportar: no depende "
                                   "del Explorador de Windows y no se cuelga."))
        v1.addWidget(self.c_native)

        g4 = QGroupBox(_("Exportar para WhatsApp"))
        v4 = QVBoxLayout(g4)
        v4.addWidget(QLabel(_("Cuando termina de exportar (el video queda copiado para pegarlo con Ctrl+V):")))
        self.r_wa = {}
        cur_wa = pref("whatsapp_open", "no")
        for key, label in (("no", "No abrir nada (recomendado)"),
                           ("auto", "Abrir WhatsApp (la app de escritorio si está instalada; si no, WhatsApp Web)"),
                           ("web", "Abrir siempre WhatsApp Web en el navegador")):
            r = QRadioButton(label)
            r.setChecked(key == cur_wa)
            self.r_wa[key] = r
            v4.addWidget(r)
        g0 = QGroupBox(_("Idioma"))
        v0 = QVBoxLayout(g0)
        self.c_lang = QComboBox()
        for key, label in (("sistema", _("El de Windows")), ("es", "Español"), ("en", "English")):
            self.c_lang.addItem(label, key)
        self.c_lang.setCurrentIndex(max(0, self.c_lang.findData(pref("language", "sistema"))))
        h0 = QLabel(_("Se aplica al volver a abrir FiruPlayer. Si Windows no está en español ni en inglés, "
                      "«El de Windows» usa inglés."))
        h0.setObjectName("hint")
        h0.setWordWrap(True)
        v0.addWidget(self.c_lang)
        v0.addWidget(h0)
        for g in (g0, g1, g4):
            lay.addWidget(g)
        lay.addStretch()
        tabs.addTab(self._scroll(gen), _("General"))

        # --- Edición: imágenes, tamaño distinto, preguntas ---
        ed = QWidget()
        lay = QVBoxLayout(ed)
        lay.setSpacing(8)
        gi = QGroupBox(_("Al soltar una imagen"))
        vi = QFormLayout(gi)
        self.c_img_one = QComboBox()
        self.c_img_one.addItem(_("Preguntar siempre cuánto dura"), "preguntar")
        self.c_img_one.addItem(_("Duración fija"), "fijo")
        one = pref("img_one", "preguntar")
        self.c_img_one.setCurrentIndex(0 if one == "preguntar" else 1)
        self.s_img_one = QDoubleSpinBox()
        self.s_img_one.setRange(0.01, 100000)
        self.s_img_one.setValue(float(one) if one != "preguntar" else 1.0)
        self.c_img_unit = QComboBox()
        self.c_img_unit.addItem(_("cuadros"), "cuadros")
        self.c_img_unit.addItem(_("segundos"), "segundos")
        self.c_img_unit.setCurrentIndex(0 if pref("img_unit", "cuadros") == "cuadros" else 1)
        self.c_img_unit.currentIndexChanged.connect(self._img_unit_changed)
        self._img_unit_changed()
        self.c_img_one.currentIndexChanged.connect(lambda *_a: self.s_img_one.setEnabled(
            self.c_img_one.currentData() == "fijo"))
        self.s_img_one.setEnabled(self.c_img_one.currentData() == "fijo")
        rowd = QHBoxLayout()
        rowd.addWidget(self.s_img_one)
        rowd.addWidget(self.c_img_unit)
        rowd.addStretch()
        vi.addRow(_("Duración"), self.c_img_one)
        vi.addRow("", rowd)
        self.c_img_many = QComboBox()
        for key, label in (("uno", _("1 cuadro cada una")), ("una_vez", _("Preguntar una vez para todas")),
                           ("una_por_una", _("Preguntar una por una"))):
            self.c_img_many.addItem(label, key)
        self.c_img_many.setCurrentIndex(max(0, self.c_img_many.findData(pref("img_many", "uno"))))
        vi.addRow(_("Varias imágenes juntas"), self.c_img_many)
        self.c_img_fps = QComboBox()
        self.c_img_fps.addItem(_("Preguntar"), "preguntar")
        self.c_img_fps.addItem(_("Número fijo"), "fijo")
        fps_v = pref("img_fps", "preguntar")
        self.c_img_fps.setCurrentIndex(0 if fps_v == "preguntar" else 1)
        self.s_img_fps = QDoubleSpinBox()
        self.s_img_fps.setDecimals(3)
        self.s_img_fps.setRange(1, 240)
        self.s_img_fps.setValue(float(fps_v) if fps_v != "preguntar" else 24.0)
        self.s_img_fps.setEnabled(fps_v != "preguntar")
        self.c_img_fps.currentIndexChanged.connect(lambda *_a: self.s_img_fps.setEnabled(
            self.c_img_fps.currentData() == "fijo"))
        rowf = QHBoxLayout()
        rowf.addWidget(self.c_img_fps)
        rowf.addWidget(self.s_img_fps)
        rowf.addStretch()
        vi.addRow(_("Cuadros por segundo\n(en una ventana vacía)"), rowf)
        hi = QLabel(_("Entra exactamente lo que soltás: una imagen sola entra sola aunque el nombre parezca de una "
                      "serie. Varias imágenes van en orden de nombre (2 antes que 10)."))
        hi.setObjectName("hint")
        hi.setWordWrap(True)
        vi.addRow(hi)
        gs = QGroupBox(_("Videos o imágenes de otro tamaño que la película"))
        vs = QVBoxLayout(gs)
        self.c_fit = QComboBox()
        for key, label in (("encajar", _("Encajar sin agrandar (bordes negros; recomendado)")),
                           ("encajar_agrandando", _("Encajar agrandando (bordes negros)")),
                           ("estirar", _("Estirar (deforma)")), ("llenar", _("Llenar recortando")),
                           ("preguntar", _("Preguntar"))):
            self.c_fit.addItem(label, key)
        self.c_fit.setCurrentIndex(max(0, self.c_fit.findData(pref("fit", "encajar"))))
        hs = QLabel(_("Vale en la pantalla y al exportar. El tamaño de la película es el del primer video o "
                      "imagen."))
        hs.setObjectName("hint")
        hs.setWordWrap(True)
        vs.addWidget(self.c_fit)
        vs.addWidget(hs)
        gq = QGroupBox(_("Preguntas"))
        vq = QVBoxLayout(gq)
        hq = QLabel(_("Si marcaste «No volver a preguntar» en alguna pregunta, con este botón vuelven a aparecer. "
                      "Lo marcado «en esta edición» se guarda dentro de cada archivo .firuedit."))
        hq.setObjectName("hint")
        hq.setWordWrap(True)
        b_reask = QPushButton(_("Volver a preguntar todo"))
        b_reask.clicked.connect(self._reask)
        vq.addWidget(hq)
        vq.addWidget(b_reask, 0, Qt.AlignLeft)
        gd = QGroupBox(_("Dibujos y deshacer"))
        vd = QFormLayout(gd)
        self.s_undo = QDoubleSpinBox()
        self.s_undo.setDecimals(0)
        self.s_undo.setRange(1, 1000)
        self.s_undo.setValue(float(pref("undo_levels", 200)))
        vd.addRow(_("Pasos para deshacer"), self.s_undo)
        hu = QLabel(_("Valen para cortes y dibujos. Ocupan muy poca memoria (no guardan video); si igual llegaran a "
                      "ocupar mucho, se descartan los más viejos solos.")
                    + ("\n" + _("Ya pasó: se guardan menos pasos para no llenar la memoria.")
                       if Doc.trimmed_for_memory else ""))
        hu.setObjectName("hint")
        hu.setWordWrap(True)
        vd.addRow(hu)

        def combo2(items, cur):
            c = QComboBox()
            for key, label in items:
                c.addItem(label, key)
            c.setCurrentIndex(max(0, c.findData(cur)))
            return c

        self.c_expdraw = combo2((("preguntar", _("Preguntar")), ("con", _("Con los dibujos")),
                                 ("sin", _("Sin los dibujos"))), pref("export_drawings", "preguntar"))
        self.c_expnotes = combo2([("preguntar", _("Preguntar"))] + NOTES_CHOICES(), notes_pref())
        self.c_impconf = combo2((("preguntar", _("Preguntar")), ("reemplazar", _("Reemplazar")),
                                 ("juntar", _("Juntar los dos")), ("dejar", _("Dejar el que estaba"))),
                                pref("import_conflict", "preguntar"))
        vd.addRow(_("Exportar un video con dibujos"), self.c_expdraw)
        vd.addRow(_("Notas al exportar"), self.c_expnotes)
        self.c_notefr = QSpinBox()
        self.c_notefr.setRange(1, 300)
        self.c_notefr.setSuffix(" " + _("cuadros"))
        try:
            self.c_notefr.setValue(int(pref("note_frames", 1) or 1))
        except (TypeError, ValueError):
            self.c_notefr.setValue(1)
        vd.addRow(_("Duración mínima de cada\nnota como subtítulo"), self.c_notefr)
        nhint = QLabel(_("(Nota: en algunos reproductores, como VLC, hace falta que dure más cuadros para que se vea "
                         "al avanzar cuadro a cuadro.)"))
        nhint.setObjectName("hint")
        nhint.setWordWrap(True)
        vd.addRow("", nhint)
        vd.addRow(_("Importar sobre un cuadro\ncon dibujo"), self.c_impconf)
        self.c_longcuts = combo2((("imagen", _("Siguen pegados a la imagen")),
                                  ("cuadros", _("Mantienen su cantidad de cuadros"))), pref("long_cuts", "imagen"))
        self.c_longcuts.setToolTip(_("Si se borran cuadros donde se ve un dibujo largo: pegado a la imagen, el dibujo "
                                     "dura menos (10 cuadros menos 2 borrados quedan en 8); si no, sigue durando 10."))
        vd.addRow(_("Los dibujos largos,\nal cortar cuadros"), self.c_longcuts)
        gm = QGroupBox(_("Modo dibujo"))          # 3.6
        vm = QFormLayout(gm)
        self.c_drawmark = combo2((("borde", _("Borde rojo")), ("punto", _("Punto rojo en una esquina")),
                                  ("nada", _("Nada"))), pref("draw_mark", "borde"))
        self.c_drawmark.setToolTip(_("Sólo se ve en la pantalla: no sale en lo exportado."))
        self.c_drawwarn = combo2((("todo", _("Sonido y barrita")), ("sonido", _("Sólo sonido")), ("nada", _("Nada"))),
                                 pref("draw_warn", "todo"))
        self.c_drawwarn.setToolTip(_("Por ejemplo, Supr sin dibujo en el cuadro: en modo dibujo borra dibujos, no "
                                     "cuadros."))
        vm.addRow(_("Marca en el video"), self.c_drawmark)
        vm.addRow(_("Cuando algo no se puede\nen modo dibujo"), self.c_drawwarn)
        gr = QGroupBox(_("Girar y espejar"))
        vr = QFormLayout(gr)
        self.c_rotsize = combo2((("preguntar", _("Preguntar")), ("seguir", _("Seguir al primer tramo")),
                                 ("mantener", _("Mantener el tamaño actual"))), pref("rot_size", "preguntar"))
        self.c_rotcorn = combo2((("negro", _("Bordes negros (no se recorta)")), ("llenar", _("Agrandar para llenar el marco")),
                                 ("preguntar", _("Preguntar"))), pref("rot_corners", "negro"))
        vr.addRow(_("Si girar cambia el tamaño\nde la película"), self.c_rotsize)
        vr.addRow(_("Esquinas con un ángulo\nque no es de 90°"), self.c_rotcorn)
        for g in (gi, gs, gd, gm, gq, gr):
            lay.addWidget(g)
        lay.addStretch()
        tabs.addTab(self._scroll(ed), _("Edición"))

        # --- Sonido ---
        snd = QWidget()
        lay = QVBoxLayout(snd)
        g2 = QGroupBox(_("Sonido en la línea de tiempo"))
        v2 = QVBoxLayout(g2)
        self.c_drag = QCheckBox(_("Escuchar el audio al arrastrar"))
        self.c_drag.setChecked(bool(pref("scrub_audio", True)))
        self.c_hover = QCheckBox(_("Escuchar el audio al pasar el mouse sin hacer clic (con el video en pausa)"))
        self.c_hover.setChecked(bool(pref("hover_audio", False)))
        self.c_arrows = QCheckBox(_("Escuchar el audio al avanzar cuadro por cuadro con las flechas ← →"))
        self.c_arrows.setChecked(bool(pref("arrow_audio", False)))
        rowc = QHBoxLayout()
        rowc.addWidget(QLabel(_("En cada cuadro suena:")))
        self.s_chunk = QDoubleSpinBox()
        self.s_chunk.setDecimals(2)
        self.s_chunk.setRange(0.04, 600)
        self.c_unit = QComboBox()
        self.c_unit.setMinimumWidth(110)
        self.c_unit.addItem(_("cuadros"), "cuadros")
        self.c_unit.addItem(_("segundos"), "segundos")
        unit = pref("scrub_chunk_unit", "cuadros")
        self.c_unit.setCurrentIndex(0 if unit == "cuadros" else 1)
        self._set_chunk_range(unit)
        self.s_chunk.setValue(float(pref("scrub_chunk", 3.0)))
        self.c_unit.currentIndexChanged.connect(self._unit_changed)
        rowc.addWidget(self.s_chunk)
        rowc.addWidget(self.c_unit)
        rowc.addStretch()
        h2 = QLabel(_("De fábrica: 3 cuadros (el cuadro y los de los costados): alcanza para escuchar una sílaba. "
                    "Si arrastrás rápido, suena de corrido."))
        h2.setObjectName("hint")
        h2.setWordWrap(True)
        for w in (self.c_drag, self.c_hover, self.c_arrows):
            v2.addWidget(w)
        v2.addLayout(rowc)
        v2.addWidget(h2)
        lay.addWidget(g2)
        g3 = QGroupBox(_("Volumen"))                 # 3.6
        v3 = QFormLayout(g3)
        self.c_volmax = QComboBox()
        for v in sonido.VOL_MAX_CHOICES:
            self.c_volmax.addItem(f"{v} %", v)
        self.c_volmax.setCurrentIndex(max(0, self.c_volmax.findData(int(pref("vol_max", 150) or 150))))
        v3.addRow(_("Volumen máximo"), self.c_volmax)
        h3 = QLabel(_("Arriba de 100 % la barrita se pinta de naranja: el sonido puede saturar. El ecualizador y el "
                      "desfase están en el menú Sonido."))
        h3.setObjectName("hint")
        h3.setWordWrap(True)
        v3.addRow(h3)
        lay.addWidget(g3)
        lay.addStretch()
        tabs.addTab(self._scroll(snd), _("Sonido"))

        # --- Ventana ---
        win = QWidget()
        lay = QVBoxLayout(win)
        g5 = QGroupBox(_("Ventana"))
        v5 = QVBoxLayout(g5)
        self.c_frame = QCheckBox(_("Usar el marco normal de Windows (barra de título arriba)"))
        self.c_frame.setChecked(bool(pref("window_frame", False)))
        h5 = QLabel(_("De fábrica la ventana no tiene marco: sólo el video. Para moverla, arrastrá el video; para "
                    "agrandarla, los bordes. Si algo de eso no anda bien en tu PC, prendé esta opción."))
        h5.setObjectName("hint")
        h5.setWordWrap(True)
        self.c_pin = QCheckBox(_("Barras siempre fijas (por fuera del video) — también con Alt"))
        self.c_pin.setChecked(bool(pref("bars_pinned", False)))
        self.c_icons = QCheckBox(_("Mostrar los íconos de arriba — también con la flechita o la tecla A"))
        self.c_icons.setChecked(bool(pref("show_icons", False)))
        for w in (self.c_frame, h5, self.c_pin, self.c_icons):
            v5.addWidget(w)
        g7 = QGroupBox(_("Reproducción"))
        v7 = QVBoxLayout(g7)
        self.c_openplay = QCheckBox(_("Reproducir el video al abrirlo"))
        self.c_openplay.setChecked(bool(pref("play_on_open", False)))
        self.c_clickplay = QCheckBox(_("El clic que activa la ventana también hace play / pausa"))
        self.c_clickplay.setChecked(bool(pref("click_activates_play", False)))
        self.c_audioactive = QCheckBox(_("Con varias ventanas, sólo suena la ventana activa"))
        self.c_audioactive.setChecked(bool(pref("audio_active_only", True)))
        h7 = QLabel(_("De fábrica el video se abre en pausa, y el clic que trae una ventana al frente no hace play: "
                      "los clics siguientes sí."))
        h7.setObjectName("hint")
        h7.setWordWrap(True)
        for w in (self.c_openplay, self.c_clickplay, h7, self.c_audioactive):
            v7.addWidget(w)
        g6 = QGroupBox(_("Barras y botones"))
        v6 = QFormLayout(g6)

        def combo(items, current):
            c = QComboBox()
            for key, label in items:
                c.addItem(label, key)
            c.setCurrentIndex(max(0, c.findData(current)))
            return c

        self.c_pinstyle = combo((("gris", _("Gris oscuro, como cuando flotan")), ("windows", _("Colores de Windows"))),
                                pref("pinned_style", "gris"))
        self.c_speed = combo((("boton", _("Un botón con la lista")), ("barrita", _("Barrita con todas"))),
                             pref("speed_ui", "boton"))
        self.c_volwheel = QCheckBox(_("La rueda del mouse sobre el parlante cambia el volumen"))
        self.c_volwheel.setChecked(bool(pref("vol_wheel", True)))
        self.c_zoomfs = combo((("mantener", _("Mantener el zoom")), ("sin_zoom", _("Sacar el zoom"))),
                              pref("zoom_fs", "mantener"))
        self.c_atajos = combo((("prefs", _("Preferencias → Atajos de teclado")),
                               ("lectura", _("Ventana de lectura (con «Modificar…»)"))), pref("atajos_btn", "prefs"))
        v6.addRow(_("Barras fijas"), self.c_pinstyle)
        v6.addRow(_("Velocidades"), self.c_speed)
        v6.addRow("", self.c_volwheel)
        v6.addRow(_("Doble clic con zoom\n(pantalla completa)"), self.c_zoomfs)
        v6.addRow(_("Botón Atajos y F1"), self.c_atajos)
        lay.addWidget(g5)
        lay.addWidget(g7)
        lay.addWidget(g6)
        lay.addStretch()
        tabs.addTab(self._scroll(win), _("Ventana"))

        # --- Atajos ---
        self.keys = ShortcutsPage()
        tabs.addTab(self.keys, _("Atajos de teclado"))
        self.tabs = tabs

        row = QHBoxLayout()
        row.addStretch()
        ok = QPushButton(_("Aceptar"))
        ok.setDefault(True)
        cancel = QPushButton(_("Cancelar"))
        ok.clicked.connect(self._save)
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        row.addWidget(ok)
        outer.addLayout(row)
        # 3.7: nunca más alta que la pantalla (los botones de abajo quedaban afuera)
        scr = (parent.screen() if parent is not None else None) or QApplication.primaryScreen()
        area = scr.availableGeometry()
        self.setMaximumHeight(max(300, area.height() - 40))        # 40: la barra de título
        self.resize(660, min(640, max(300, int(area.height() * 0.85))))
        trace("preferencias: ventana", self.size().toTuple(), "pantalla", area.size().toTuple())

    def _scroll(self, page: QWidget) -> QScrollArea:
        """3.7: cada pestaña con su barra de desplazamiento."""
        s = QScrollArea()
        s.setFrameShape(QFrame.NoFrame)
        s.setWidgetResizable(True)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        s.setWidget(page)
        s.setMinimumWidth(page.minimumSizeHint().width() + s.verticalScrollBar().sizeHint().width() + 4)
        for w in page.findChildren(QComboBox) + page.findChildren(QAbstractSpinBox):
            w.setFocusPolicy(Qt.StrongFocus)
            w.installEventFilter(self)
        return s

    def eventFilter(self, obj, ev):
        """La rueda baja por la pestaña: no cambia el valor de la casilla que quede abajo del mouse (salvo que se la
        esté usando)."""
        if ev.type() == QEvent.Wheel and isinstance(obj, (QComboBox, QAbstractSpinBox)) and not obj.hasFocus():
            area = self.tabs.currentWidget()
            if isinstance(area, QScrollArea):
                QApplication.sendEvent(area.verticalScrollBar(), ev)
            return True
        return super().eventFilter(obj, ev)

    def _img_unit_changed(self, *_a):
        if self.c_img_unit.currentData() == "segundos":
            self.s_img_one.setDecimals(2)
            self.s_img_one.setSingleStep(0.5)
        else:
            self.s_img_one.setDecimals(0)
            self.s_img_one.setSingleStep(1)

    def _reask(self):
        for c in (self.c_expdraw, self.c_expnotes, self.c_impconf):
            c.setCurrentIndex(0)
        self.c_img_one.setCurrentIndex(0)
        self.c_img_fps.setCurrentIndex(0)
        self.c_savekind.setCurrentIndex(0)
        if self.c_fit.currentData() != "encajar":
            self.c_fit.setCurrentIndex(self.c_fit.findData("preguntar"))

    def _unit_changed(self, *_):
        """Pasar el número a la otra unidad (con 24 cuadros por segundo de referencia)."""
        unit = self.c_unit.currentData()
        v = self.s_chunk.value()
        self._set_chunk_range(unit)
        self.s_chunk.setValue(max(1, round(v * 24)) if unit == "cuadros" else max(0.04, v / 24))

    def _set_chunk_range(self, unit: str):
        if unit == "cuadros":
            self.s_chunk.setDecimals(0)
            self.s_chunk.setRange(1, 240)
            self.s_chunk.setSingleStep(1)
        else:
            self.s_chunk.setDecimals(2)
            self.s_chunk.setRange(0.04, 10)
            self.s_chunk.setSingleStep(0.05)

    def _save(self):
        if STORE and self.c_lang.currentData() != pref("language", "sistema"):
            new = idioma.resolve(self.c_lang.currentData())
            if new != idioma.LANG:
                QMessageBox.information(self, APP_NAME, _("El idioma nuevo se ve al volver a abrir FiruPlayer.")
                                        if new == "es" else _("The new language shows the next time you open "
                                                            "FiruPlayer."))
        if STORE:
            d = STORE.data
            d["save_kind"] = self.c_savekind.currentData()
            d["native_dialogs"] = self.c_native.isChecked()
            d["scrub_audio"] = self.c_drag.isChecked()
            d["hover_audio"] = self.c_hover.isChecked()
            d["arrow_audio"] = self.c_arrows.isChecked()
            d["scrub_chunk"] = float(self.s_chunk.value())
            d["scrub_chunk_unit"] = self.c_unit.currentData()
            d["whatsapp_open"] = next(k for k, r in self.r_wa.items() if r.isChecked())
            d["window_frame"] = self.c_frame.isChecked()
            d["play_on_open"] = self.c_openplay.isChecked()
            d["click_activates_play"] = self.c_clickplay.isChecked()
            d["audio_active_only"] = self.c_audioactive.isChecked()
            d["language"] = self.c_lang.currentData()
            d["img_one"] = "preguntar" if self.c_img_one.currentData() == "preguntar" else self.s_img_one.value()
            d["img_unit"] = self.c_img_unit.currentData()
            d["img_many"] = self.c_img_many.currentData()
            d["img_fps"] = "preguntar" if self.c_img_fps.currentData() == "preguntar" else self.s_img_fps.value()
            d["fit"] = self.c_fit.currentData()
            d["pinned_style"] = self.c_pinstyle.currentData()
            d["speed_ui"] = self.c_speed.currentData()
            d["vol_wheel"] = self.c_volwheel.isChecked()
            d["zoom_fs"] = self.c_zoomfs.currentData()
            d["atajos_btn"] = self.c_atajos.currentData()
            d["undo_levels"] = int(self.s_undo.value())
            Doc.max_undo = d["undo_levels"]
            d["export_drawings"] = self.c_expdraw.currentData()
            d["export_notes"] = self.c_expnotes.currentData()
            d["note_frames"] = self.c_notefr.value()
            apply_note_frames()
            for w in WINDOWS:
                w.notes.set_frames(d["note_frames"])
            d["import_conflict"] = self.c_impconf.currentData()
            d["long_cuts"] = self.c_longcuts.currentData()
            apply_note_frames()
            for w in WINDOWS:                   # 3.5: los dibujos largos pueden cambiar de largo
                w._vis_key = None
                w._draw_state = None
                if not w.doc.empty:
                    w._refresh_draw_ui()
            d["vol_max"] = int(self.c_volmax.currentData())
            for w in WINDOWS:
                w._apply_vol_max()
            d["draw_mark"] = self.c_drawmark.currentData()
            d["draw_warn"] = self.c_drawwarn.currentData()
            d["rot_size"] = self.c_rotsize.currentData()
            d["rot_corners"] = self.c_rotcorn.currentData()
            d["shortcuts"] = self.keys.result()
            pin, icons = self.c_pin.isChecked(), self.c_icons.isChecked()
            STORE.save()
            refresh_audio_focus()
            for w in WINDOWS:
                w._set_pinned(pin)
                w.layer.mark = d["draw_mark"]
                w.layer.update()
                if w._icons_on != icons:
                    w.set_icons_visible(icons)
        self.accept()


def help_html() -> str:
    if idioma.LANG == "en":
        from textos_en import HELP_HTML_EN
        return HELP_HTML_EN
    return HELP_HTML


HELP_HTML = """
<style> td { padding: 3px 14px 3px 0; } h3 { color: #b9a8ff; margin-top: 14px; } kbd { color: white; } </style>
<h3>Reproducir</h3><table>
<tr><td><kbd>Espacio</kbd> o clic en el video</td><td>Play / pausa</td></tr>
<tr><td>Arrastrar el video</td><td>Mover la ventana (con zoom puesto, mueve la imagen)</td></tr>
<tr><td>Clic en el tiempo</td><td>Cambia entre timecode (4:05) y número de cuadro (105, contando desde 1)</td></tr>
<tr><td><kbd>←</kbd> <kbd>→</kbd></td><td>Cuadro anterior / siguiente</td></tr>
<tr><td><kbd>Shift</kbd>+<kbd>←</kbd> <kbd>→</kbd></td><td>1 segundo atrás / adelante</td></tr>
<tr><td><kbd>Inicio</kbd> / <kbd>Fin</kbd></td><td>Ir al principio / al final</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>L</kbd></td><td>Loop (se recuerda por archivo). Con un tramo marcado, repite sólo el tramo</td></tr>
<tr><td><kbd>[</kbd> <kbd>]</kbd> o el botón de velocidad</td><td>Más lento / más rápido (25 % · 50 % · 100 % · 200 %, con audio)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Enter</kbd></td><td>Super play: todas las ventanas se paran en el cuadro de la ventana activa y arrancan juntas (también los videos abiertos uno por uno desde Windows)</td></tr>
<tr><td>Arrastrar en la barra</td><td>Recorrer el video viendo la imagen y escuchando un pedacito de audio por cuadro</td></tr>
<tr><td><kbd>↑</kbd> <kbd>↓</kbd> / <kbd>M</kbd> / rueda sobre el parlante</td><td>Subir / bajar el volumen / silenciar</td></tr>
</table>
<h3>Zoom</h3><table>
<tr><td>Rueda del mouse</td><td>Zoom hacia donde apunta el mouse (se mantiene en loop)</td></tr>
<tr><td>Clic y arrastrar</td><td>Moverse con zoom puesto (el play pasa al botón de la esquina)</td></tr>
<tr><td><kbd>0</kbd> o botón del medio</td><td>Quitar zoom (se recentra)</td></tr>
<tr><td><kbd>F</kbd>, <kbd>Ctrl</kbd>+<kbd>F</kbd> o doble clic</td><td>Pantalla completa, con el zoom que tenga (<kbd>Esc</kbd> para salir)</td></tr>
</table>
<h3>Ventana</h3><table>
<tr><td>Pasar el mouse por el video</td><td>Aparecen las barras de arriba y de abajo</td></tr>
<tr><td><kbd>Alt</kbd> (sola) o la chinche</td><td>Barras fijas, por fuera del video (otra vez: vuelven a flotar)</td></tr>
<tr><td><kbd>A</kbd> o la flechita de arriba</td><td>Mostrar / esconder los íconos</td></tr>
<tr><td>Bordes de la ventana</td><td>Agrandar / achicar · doble clic en el nombre: maximizar</td></tr>
</table>
<h3>Editar</h3><table>
<tr><td><kbd>I</kbd> / <kbd>O</kbd></td><td>Marcar entrada / salida (el cuadro actual queda incluido)</td></tr>
<tr><td><kbd>Shift</kbd> + arrastrar en la barra</td><td>Marcar un tramo con el mouse</td></tr>
<tr><td><kbd>Shift</kbd>+<kbd>I</kbd> / <kbd>Shift</kbd>+<kbd>O</kbd></td><td>Ir a la entrada / salida</td></tr>
<tr><td><kbd>Supr</kbd></td><td>Borrar el tramo marcado y unir lo que queda. Sin tramo: borra el cuadro actual</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>T</kbd></td><td>Recortar a la selección (quedarse sólo con el tramo)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>X</kbd> <kbd>C</kbd> <kbd>V</kbd></td><td>Cortar / copiar / pegar (se pega antes del cuadro actual; sirve entre ventanas)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>N</kbd></td><td>Ventana nueva vacía, para pegar cosas</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd> o <kbd>Ctrl</kbd>+<kbd>Y</kbd></td><td>Deshacer / rehacer</td></tr>
<tr><td>Soltar videos o imágenes sobre la ventana</td><td>En el primer cuadro van adelante de todo; en el último, al final; si no, justo después del cuadro actual. Una imagen: pregunta cuántos cuadros. Varias: 1 cuadro cada una, en orden de nombre. Las uniones se ven en celeste</td></tr>
<tr><td>Tamaño distinto</td><td>Nunca se recorta ni se estira: encaja con bordes negros, sin agrandar (Preferencias → Edición)</td></tr>
<tr><td><kbd>Ctrl</kbd> + soltar</td><td>Abrir cada video en su propia ventana</td></tr>
<tr><td><kbd>Esc</kbd></td><td>Quitar la selección</td></tr>
</table>
<h3>Dibujos y notas</h3><table>
<tr><td><kbd>Tab</kbd> o el botón Dibujar</td><td>Modo dibujo: el video se pausa y arrastrar dibuja en el cuadro actual (lápiz, goma, flecha, texto con reborde, colores, grosor y transparencia). <kbd>Tab</kbd> otra vez, <kbd>Esc</kbd> o play: vuelve al video</td></tr>
<tr><td>Rueda / botón del medio o derecho</td><td>En modo dibujo: zoom y mover la imagen</td></tr>
<tr><td><kbd>N</kbd></td><td>Panel de notas a la derecha: una nota por dibujo; tocás una y va a su cuadro</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>→</kbd> / <kbd>Ctrl</kbd>+<kbd>←</kbd></td><td>Dibujo siguiente / anterior (las marcas rojas en la línea de tiempo)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>C</kbd> <kbd>V</kbd> <kbd>X</kbd> / <kbd>Supr</kbd></td><td>En modo dibujo: copiar, pegar, cortar o borrar el dibujo del cuadro. En modo video: sólo el video</td></tr>
<tr><td>Un dibujo dura un cuadro</td><td>Queda pegado a la imagen aunque cortes. Se guarda con Ctrl+S junto con las notas (al cerrar pregunta si guardar). Menú Dibujos → Exportar sólo los dibujos / Importar dibujos (sirve para pasarlos a otro render)</td></tr>
<tr><td>Exportar con dibujos</td><td>Pregunta si van con los dibujos y qué hacer con las notas (subtítulo, .txt y/o .srt). Agrega una marca de capítulo por dibujo</td></tr>
</table>
<h3>Guardar y exportar</h3><table>
<tr><td><kbd>Ctrl</kbd>+<kbd>S</kbd> / botón Guardar</td><td>Guarda cortes, dibujos y notas sin tocar los originales. Un video sin cortes va a un .mkv con todo adentro (se abre con los dibujos editables); con cortes pregunta: edición .firuedit (liviana, necesita los originales) o video con dibujos .mkv. La primera vez pregunta el nombre</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd></td><td>Guardar como… (con otro nombre o en otro lugar)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>E</kbd> / botón Exportar (arriba)</td><td>Despliega la lista de formatos: WhatsApp · Instagram · H.264 alta calidad · ProRes 422 HQ · Más formatos</td></tr>
<tr><td>Exportar → WhatsApp</td><td>No pregunta dónde guardar: lo prepara en una carpeta temporal y lo copia (Ctrl+V en el chat). También se puede arrastrar al chat desde la ventanita. En Preferencias se puede pedir que abra WhatsApp</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>W</kbd></td><td>Cerrar el video (la ventana queda abierta)</td></tr>
</table>
<p>Estos son los atajos de fábrica: se pueden cambiar en <b>Archivo → Preferencias → Atajos de teclado</b>.</p>
"""


# ---------------------------------------------------------------------------
# Exportación con barra de progreso
# ---------------------------------------------------------------------------
# 3.6: exportar en segundo plano, en fila, con el perrito (ver exportar.py)
from exportar import EXPORTS, DogRunner, ask_keep_or_cancel, run_export  # noqa: E402
import exportar as _exportar  # noqa: E402


def _ask_choice(parent, text, options, **kw):
    d = ask(parent, text, options, **kw)
    return d.choice if d is not None else None


_exportar.ASK = _ask_choice


# ---------------------------------------------------------------------------
# Ventanas
# ---------------------------------------------------------------------------
CASCADE = 40          # cuánto se corre una ventana nueva respecto de la anterior (que se note que se abrió otra)


def new_window(near: QWidget | None = None) -> PlayerWindow:
    """Ventana nueva. Si ya hay otra, se abre corrida en diagonal para que no tape a la anterior sin que se note."""
    if near is None and WINDOWS:
        near = WINDOWS[-1]
    w = PlayerWindow()
    WINDOWS.append(w)
    if near is not None:
        pos = near.pos() + QPoint(CASCADE, CASCADE)
        scr = near.screen() or QApplication.primaryScreen()
        if scr is not None:                  # si se sale de la pantalla, vuelve arriba a la izquierda
            area = scr.availableGeometry()
            if pos.x() + 200 > area.right() or pos.y() + 150 > area.bottom():
                pos = QPoint(area.left() + CASCADE, area.top() + CASCADE)
        w.move(pos)
        w._cascaded = True
    w.show()
    return w


def apply_theme():
    """Elegir tema claro u oscuro según Windows y aplicarlo a todo."""
    app = QApplication.instance()
    t = tema.set_theme(tema.system_is_dark(app))
    app.setPalette(tema.palette(t))
    app.setStyleSheet(tema.stylesheet(t))
    for w in WINDOWS:
        w.refresh_theme()


LAST_ACTIVE: "PlayerWindow | None" = None     # la ventana donde se estaba trabajando (referencia del super play)


def quit_all():
    """Archivo → Salir: cerrar todas las ventanas (3.6: aunque una se quede escondida terminando de exportar; con
    closeAllWindows Qt cortaba ahí)."""
    for w in list(WINDOWS):
        if w.isVisible():
            w.close()
    maybe_quit()


def maybe_quit():
    """3.6: el programa se cierra cuando no queda ninguna ventana a la vista ni nada exportándose (Qt ya no se cierra
    solo con la última ventana: una puede estar escondida terminando de exportar)."""
    app = QApplication.instance()
    if app is None or app.quitOnLastWindowClosed():
        return
    if not EXPORTS.busy_all() and not any(w.isVisible() for w in WINDOWS):
        trace("no queda ninguna ventana ni exportación: salgo")
        for w in list(WINDOWS):                    # las escondidas que quedaran
            w.close()
        app.quit()


EQ_DLG: "sonido.EqDialog | None" = None


def _eq_window():
    w = LAST_ACTIVE if LAST_ACTIVE in WINDOWS else (WINDOWS[-1] if WINDOWS else None)
    return w


def _eq_refresh_file():
    """La ventanita del ecualizador muestra el desfase del archivo de la ventana activa."""
    if EQ_DLG is None:
        return
    w = _eq_window()
    if w is None or w.doc.empty:
        EQ_DLG.set_file(None, 0)
        return
    name = Path(w.doc.edit_path or w.doc.file or w.doc.segments[0].path).name
    EQ_DLG.set_file(name, w.doc.audio_delay)


def show_eq_dialog():
    """3.6: Sonido → Ecualizador y desfase… (una sola ventanita para todas las ventanas, queda abierta)."""
    global EQ_DLG
    if EQ_DLG is None:
        EQ_DLG = sonido.EqDialog(eq_clean(pref("eq")), int(pref("audio_delay", 0) or 0), None)   # (sin padre: no
        EQ_DLG.setWindowIcon(QIcon(str(window_icon_path())))                    # muere con la ventana que la abrió)
        EQ_DLG.eq_changed.connect(_eq_set)
        EQ_DLG.general_delay_changed.connect(_eq_general_delay)
        EQ_DLG.file_delay_changed.connect(_eq_file_delay)
    _eq_refresh_file()
    EQ_DLG.show()
    EQ_DLG.raise_()
    EQ_DLG.activateWindow()
    trace("sonido: abro el ecualizador")
    return EQ_DLG


def _eq_set(eq: dict):
    if STORE:
        STORE.data["eq"] = eq
        STORE.save()
    trace("sonido: ecualizador", "prendido" if eq.get("on") else "apagado", eq_filter(eq) or "(plano)")
    for w in WINDOWS:
        w._apply_audio()


def _eq_general_delay(ms: int):
    if STORE:
        STORE.data["audio_delay"] = sonido.clamp_delay(ms)
        STORE.save()
    trace("sonido: desfase general", ms, "ms")
    for w in WINDOWS:
        w._apply_audio()


def _eq_file_delay(ms: int):
    w = _eq_window()
    if w is None or w.doc.empty:
        return
    ms = sonido.clamp_delay(ms)
    if ms != w.doc.audio_delay:
        w.doc.audio_delay = ms
        w.doc.modified = True             # se guarda con el archivo (.firuedit; en el .mkv queda aplicado)
        trace("sonido: desfase del archivo", ms, "ms", w._where())
        w._update_title()
        w._apply_audio()


def refresh_audio_focus():
    """3.1: el audio sigue a la ventana activa (o vuelven a sonar todas, según Preferencias → Ventana)."""
    global LAST_ACTIVE
    if LAST_ACTIVE not in WINDOWS:
        LAST_ACTIVE = WINDOWS[-1] if WINDOWS else None
    on = bool(pref("mute", False))
    for w in list(WINDOWS):
        try:
            w._apply_mute(on)
        except Exception as e:
            trace("audio: error al cambiar de ventana", repr(e))
    _eq_refresh_file()


def play_all_windows():
    """Super play (Ctrl+Enter): todas las ventanas se paran en el MISMO cuadro que la ventana activa y arrancan
    juntas. Las que ya reproducían también se alinean (así las copias en loop no se van desfasando). Si la activa
    está en el último cuadro, todas arrancan del principio. En las más cortas se usa su último cuadro.
    Sólo se hace saltar a las ventanas que no están ya en ese cuadro (cada salto vacía el audio: menos saltos,
    menos riesgo). Con la instancia única anda también con videos abiertos uno por uno desde Windows."""
    sync_stop("(Ctrl+Enter)")
    wins = [w for w in WINDOWS if not w.doc.empty and w.isVisible()]   # (3.6: no las escondidas exportando)
    if not wins:
        return
    act = QApplication.activeWindow()
    ref = act if act in wins else (LAST_ACTIVE if LAST_ACTIVE in wins else wins[0])
    try:
        k = ref.doc.global_frame(ref.position())
        if ref.at_end() or k >= ref.doc.total_frames() - 1:
            k = 0
    except Exception:
        k = 0
    trace("Ctrl+Enter: ref", ref._where(), "cuadro", k, "ventanas", len(wins))
    for w in wins:                            # 1) todas quietas y en el mismo cuadro
        try:
            if w.draw_mode:
                w.set_draw_mode(False)
            target = min(k, max(0, w.doc.total_frames() - 1))
            near = abs(w.doc.global_frame(w.position()) - target) <= 1
            w.player.pause = True
            if not near:
                w.go_to_frame(target)
        except Exception as e:
            trace("Ctrl+Enter: error en una ventana", repr(e))
    _start_together(wins, time.monotonic(), ref)


def _start_together(wins: list, t0: float, ref=None):
    """2) cuando todas terminaron de saltar, se les da play una atrás de la otra, sin nada en el medio."""
    def seeking(w):
        try:
            return bool(w.player.seeking)
        except Exception:
            return False
    if any(seeking(w) for w in wins) and time.monotonic() - t0 < 2.0:
        QTimer.singleShot(15, lambda: _start_together(wins, t0, ref))
        return
    for w in wins:
        try:
            w.player.pause = False
        except Exception as e:
            trace("Ctrl+Enter: error al dar play", repr(e))
    trace("Ctrl+Enter: play a las", len(wins), "ventanas tras", f"{time.monotonic() - t0:.2f}", "s")
    if ref is not None and len(wins) > 1:
        sync_start(wins, ref)


# ---------------------------------------------------------------- 3.4: grupo de sincronía (Ctrl+Enter + loop)
# Cada ventana loopea sola, y el salto del loop tarda distinto en cada una (en la PC del usuario 8 a 10 cuadros, ±1 por
# vuelta): sin corregir, el desfase se suma vuelta tras vuelta. Mientras dure el grupo, cada 200 ms se compara cada
# ventana con la de referencia y se corrige la que se corrió: un poco de velocidad si es poco, un salto si es mucho.
def overlay_pieces(spans: list) -> tuple[list, dict, dict, list]:
    """3.5: para exportar con los dibujos. spans = Doc.drawing_spans(). Devuelve:
    - pedazos [(desde, hasta, [dibujos])]: tramos de cuadros donde se ven siempre los mismos dibujos (el último arriba);
    - notas {cuadro donde empieza el dibujo: nota} y su largo {cuadro: cuadros};
    - el cuadro donde empieza cada dibujo (para los capítulos)."""
    cuts = sorted({x for sp in spans for a, b in sp[4] for x in (a, b)})
    pieces = []
    for a, b in zip(cuts, cuts[1:]):
        ds = [sp[3] for sp in spans if any(x <= a < y for x, y in sp[4])]
        if ds:
            pieces.append((a, b, ds))
    notes, lens, starts = {}, {}, []
    for a, b, _key, d, _iv in spans:
        starts.append(a)
        if d.nota.strip():
            if a in notes:                   # dos dibujos que empiezan en el mismo cuadro: una sola nota
                notes[a] += "\n" + d.nota.strip()
                lens[a] = max(lens[a], b - a)
            else:
                notes[a], lens[a] = d.nota.strip(), b - a
    return pieces, notes, lens, sorted(set(starts))


def out_spans(spans: list, kmap: dict, total_out: int) -> list:
    """3.5: drawing_spans() llevados a cuadros del video exportado (otros cps): cada intervalo [a, b) pasa a
    [kmap[a], kmap[b]) (o hasta el final). Así un dibujo largo no pierde su último cuadro al subir los cps."""
    out = []
    for _a, _b, key, d, iv in spans:
        niv = []
        for a, b in iv:
            if a not in kmap:
                continue
            A, B = kmap[a], kmap[b] if b in kmap else total_out
            if B <= A:
                B = A + 1
            if niv and niv[-1][1] >= A:
                niv[-1] = (niv[-1][0], max(niv[-1][1], B))
            else:
                niv.append((A, B))
        if niv:
            out.append((niv[0][0], niv[-1][1], key, d, niv))
    return sorted(out, key=lambda x: (x[0], x[2]))


def saved_items(spans: list, total: int) -> list:
    """3.5: los dibujos como van en un .firudibujos o adentro de un .mkv: [(cuadro del video guardado, Dibujo)], uno
    por pedazo visible, con la duración que se ve (spans ya en cuadros del video guardado). «Todo el clip» sólo si
    llega al final del video. Dos que empiezan en el mismo cuadro se juntan (el archivo tiene uno por cuadro)."""
    groups: dict = {}
    for _a, _b, _key, d, iv in spans:
        for x, y in iv:
            nd = d.con_duracion(max(1, y - x), d.hasta_fin_clip and y >= total)
            if x in groups:
                g = groups[x].junto_con(nd)
                groups[x] = g.con_duracion(max(g.cuadros, nd.cuadros), g.hasta_fin_clip or nd.hasta_fin_clip)
            else:
                groups[x] = nd
    return sorted(groups.items(), key=lambda x: x[0])


def moved_drawings(drawings: dict, old_uid: int, sg) -> dict:
    """3.5: los dibujos que viajan con un tramo cortado y pegado (sg, con su uid nuevo): cada dibujo del uid viejo que
    se cruza con los cuadros de sg, recortado a esos cuadros (un dibujo largo cortado por la mitad se lleva su parte)."""
    out = {}
    f0, c = sg.first_frame(), sg.frame_count()
    for (u, n), d in drawings.items():
        if u != old_uid:
            continue
        end = f0 + c if d.hasta_fin_clip else min(n + max(1, d.cuadros), f0 + c)
        a = max(n, f0)
        if a < end:
            out[(sg.uid, a)] = d.con_duracion(end - a) if a != n or end - a != d.cuadros else d
    return out


SYNC: dict = {"wins": [], "ref": None, "timer": None}
SYNC_NUDGE_FROM = 1.5      # cuadros: desde acá se ajusta la velocidad
SYNC_NUDGE_UNTIL = 0.5     # cuadros: por debajo vuelve a la velocidad elegida
SYNC_JUMP_FROM = 8.0       # cuadros: desde acá salta
SYNC_JUMP_START = 3.0      # cuadros: en los primeros segundos después de Ctrl+Enter (cada mpv arranca con su demora)
SYNC_START_SECS = 2.0
SYNC_MAX_NUDGE = 0.08      # ±8 % de velocidad como mucho
SYNC_EDGE_START = 0.35     # s después del inicio del loop en que no se mide (lo que tarda el salto del loop)
SYNC_EDGE_END = 0.15       # s antes del final del loop en que no se mide


def sync_loop_range(w) -> tuple[float, float] | None:
    """Tramo que repite la ventana (selección o película entera), o None si no loopea."""
    if not w.loop_on or w.doc.empty:
        return None
    if w.sel:
        return float(w.sel[0]), float(w.sel[1])
    return 0.0, float(w.doc.duration)


def sync_diff(t_w: float, rng_w, t_ref: float, rng_ref, fps: float) -> float | None:
    """Diferencia en cuadros (+ = la ventana va adelantada) entre la ventana y la referencia, o None si en este momento
    no se puede medir (cerca del punto de loop). Si las dos loopean un tramo del mismo largo, se compara la fase y la
    diferencia se lleva a ±medio loop (la ventana en el cuadro 2 y la referencia en el 158 de 160 = +4, no −156)."""
    fps = fps or 30.0
    if rng_w and rng_ref and abs((rng_w[1] - rng_w[0]) - (rng_ref[1] - rng_ref[0])) <= 1.5 / fps:
        L = rng_ref[1] - rng_ref[0]
        if L <= SYNC_EDGE_START + SYNC_EDGE_END + 0.2:
            return None
        pw, pr = t_w - rng_w[0], t_ref - rng_ref[0]
        for ph in (pw, pr):
            if ph < SYNC_EDGE_START or ph > L - SYNC_EDGE_END:
                return None
        d = pw - pr
        d = (d + L / 2) % L - L / 2
        return d * fps
    return (t_w - t_ref) * fps


def sync_speed_factor(d: float, nudging: bool) -> float | None:
    """Factor de velocidad para una ventana corrida `d` cuadros: < 1 si va adelantada, > 1 si atrasada. None = sin
    ajuste (vuelve a la velocidad elegida). Con histéresis: empieza en SYNC_NUDGE_FROM y termina en SYNC_NUDGE_UNTIL."""
    if abs(d) < SYNC_NUDGE_UNTIL or (not nudging and abs(d) < SYNC_NUDGE_FROM):
        return None
    return 1.0 - max(-SYNC_MAX_NUDGE, min(SYNC_MAX_NUDGE, 0.03 * d))


SYNC_LEAD = 0.1            # s: cuánto más adelante de la referencia apunta el primer salto
SYNC_LEAD_MIN, SYNC_LEAD_MAX = 0.1, 1.0
SYNC_NO_JUMP_SECS = 6.0    # s: después de un salto que no ayudó, sólo velocidad (como mucho este tiempo)


def sync_learn_lead(lead: float, d_after: float, fps: float) -> float:
    """3.5: lo que tarda el salto en esta PC. d_after = diferencia (cuadros) medida después del salto: si sigue atrás
    (d < 0), la próxima vez apunta más adelante; si quedó adelantada, menos. Entre 0,1 s y 1 s."""
    return max(SYNC_LEAD_MIN, min(SYNC_LEAD_MAX, lead - d_after / (fps or 30.0)))


def sync_jump_helped(d_before: float, d_after: float) -> bool:
    """¿El salto mejoró la diferencia? (al menos un cuadro)"""
    return abs(d_after) < abs(d_before) - 1.0


def sync_action(d: float, jump_from: float, no_jump: bool) -> str:
    """«salto», «velocidad» o «nada». Con no_jump (el último salto no ayudó) corrige con la velocidad aunque la
    diferencia sea grande."""
    if abs(d) >= jump_from and not no_jump:
        return "salto"
    return "velocidad"


def _sync_base_speed(w) -> float:
    return float(getattr(w, "speed_base", 1.0) or 1.0)


def _sync_release(w):
    """La ventana vuelve a su velocidad elegida."""
    try:
        if getattr(w, "_sync_nudge", None) is not None:
            w._sync_nudge = None
            w.player.speed = _sync_base_speed(w)
    except Exception:
        pass


def sync_start(wins: list, ref):
    sync_stop("Ctrl+Enter de nuevo") if SYNC["wins"] else None
    SYNC["wins"] = list(wins)
    SYNC["ref"] = ref
    for w in wins:
        w._sync_nudge = None
        w._sync_hold = time.monotonic() + 0.45       # que todas terminen de arrancar
        w._sync_start_until = time.monotonic() + SYNC_START_SECS
        w._sync_logged = 0.0
        w._sync_jumped = None                       # 3.5: diferencia antes del último salto (para aprender)
        w._sync_no_jump = 0.0                       # 3.5: hasta cuándo corrige sólo con la velocidad
        if not hasattr(w, "_sync_lead"):
            w._sync_lead = SYNC_LEAD                # se conserva entre grupos: es de esta ventana en esta PC
    if SYNC["timer"] is None:
        SYNC["timer"] = QTimer(interval=200, timeout=_sync_tick)
    SYNC["timer"].start()
    trace("sincro: grupo de", len(wins), "ventanas, referencia", ref._where())


def sync_stop(why: str = ""):
    for w in SYNC["wins"]:
        _sync_release(w)
    if SYNC["wins"]:
        trace("sincro: se deshace el grupo", why)
    SYNC["wins"] = []
    SYNC["ref"] = None
    if SYNC["timer"] is not None:
        SYNC["timer"].stop()


def sync_forget(w, why: str = ""):
    """La ventana sale del grupo (la tocaron sola). Si era la referencia, o queda una sola, se deshace."""
    if w not in SYNC["wins"]:
        return
    if w is SYNC["ref"] or len(SYNC["wins"]) <= 2:
        sync_stop(f"({why})" if why else "")
        return
    _sync_release(w)
    SYNC["wins"].remove(w)
    trace("sincro: sale", w._where(), why)


def _sync_tick():
    ref = SYNC["ref"]
    wins = [w for w in SYNC["wins"] if w in WINDOWS and not w.doc.empty]
    if ref not in wins or len(wins) < 2:
        sync_stop("(no queda con quién)")
        return
    try:
        if ref.player.pause:
            sync_stop("(se pausó la referencia)")
            return
        if bool(ref.player.seeking):
            return
        t_ref = ref.position()
        fps = float(ref.doc.fps_at(t_ref) or 30.0)
        rng_ref = sync_loop_range(ref)
    except Exception as e:
        trace("sincro: error con la referencia", repr(e))
        return
    now = time.monotonic()
    for w in wins:
        if w is ref:
            continue
        try:
            if w.player.pause:
                sync_forget(w, "(pausa)")
                if not SYNC["wins"]:
                    return
                continue
            if now < getattr(w, "_sync_hold", 0.0) or bool(w.player.seeking):
                continue
            if abs(_sync_base_speed(w) - _sync_base_speed(ref)) > 1e-6:
                _sync_release(w)
                continue                                     # otra velocidad: no se puede sincronizar
            rng_w = sync_loop_range(w)
            if (rng_w is None) != (rng_ref is None) or (
                    rng_w and rng_ref and abs((rng_w[1] - rng_w[0]) - (rng_ref[1] - rng_ref[0])) > 1.5 / fps):
                _sync_release(w)
                continue                                     # una loopea y la otra no, u otro tramo: no se compara
            d = sync_diff(w.position(), rng_w, t_ref, rng_ref, fps)
            if d is None:
                continue
            lead = float(getattr(w, "_sync_lead", SYNC_LEAD))
            before = getattr(w, "_sync_jumped", None)
            if before is not None:                          # 3.5: primera medición después de un salto
                w._sync_jumped = None
                w._sync_lead = lead = sync_learn_lead(lead, d, fps)
                trace("sincro: aprende", w._where(), f"el salto apunta {lead:.2f} s adelante",
                      f"(quedó a {d:+.1f} cuadros)")
                if not sync_jump_helped(before, d):
                    w._sync_no_jump = now + SYNC_NO_JUMP_SECS
                    trace("sincro: el salto no ayudó, sigue con la velocidad", w._where())
            if now < getattr(w, "_sync_no_jump", 0.0) and abs(d) < SYNC_NUDGE_FROM:
                w._sync_no_jump = 0.0
            jump_from = SYNC_JUMP_START if now < getattr(w, "_sync_start_until", 0.0) else SYNC_JUMP_FROM
            if sync_action(d, jump_from, now < getattr(w, "_sync_no_jump", 0.0)) == "salto":
                _sync_release(w)
                target = min(t_ref + lead, max(0.0, w.doc.duration - 1.0 / fps))
                if rng_w and rng_ref:
                    target = rng_w[0] + ((t_ref - rng_ref[0]) + lead) % max(1e-3, rng_w[1] - rng_w[0])
                w.cmd("seek", target, "absolute+exact")
                w._sync_hold = now + 1.0
                w._sync_jumped = d
                trace("sincro: salto", w._where(), f"estaba a {d:+.1f} cuadros", f"(apunta {lead:.2f} s adelante)")
                continue
            f = sync_speed_factor(d, w._sync_nudge is not None)
            if f is None:
                _sync_release(w)
                continue
            if w._sync_nudge is None or abs(f - w._sync_nudge) > 0.004:
                w._sync_nudge = f
                w.player.speed = _sync_base_speed(w) * f
                if now - getattr(w, "_sync_logged", 0.0) > 1.0:
                    w._sync_logged = now
                    trace("sincro: ajuste de velocidad", f"x{f:.3f}", w._where(), f"a {d:+.1f} cuadros")
        except Exception as e:
            trace("sincro: error en una ventana", repr(e))


# ---------------------------------------------------------------------------
# Instancia única: abrir un video con doble clic desde Windows abre una ventana más del mismo programa (así el
# super play las ve a todas). El segundo proceso le pasa los archivos al primero y se cierra.
# ---------------------------------------------------------------------------
def instance_name() -> str:
    import getpass
    try:
        user = getpass.getuser()
    except Exception:
        user = "usuario"
    return "FiruPlayer-" + "".join(ch if ch.isalnum() else "_" for ch in user)


def send_to_running_instance(files: list[str], tries: int = 50) -> bool:
    """Si ya hay un FiruPlayer abierto, pasarle los archivos. True = se los pasó (este proceso se cierra)."""
    from PySide6.QtNetwork import QLocalSocket
    if sys.platform == "win32":
        try:      # que el otro proceso pueda traer su ventana al frente
            import ctypes
            ctypes.windll.user32.AllowSetForegroundWindow(-1)
        except Exception:
            pass
    msg = (json.dumps({"files": [os.path.abspath(f) for f in files]}) + "\n").encode("utf-8")
    for _i in range(tries):             # se reintenta sólo mientras no se puede conectar (el otro está arrancando)
        sock = QLocalSocket()
        sock.connectToServer(instance_name())
        if not sock.waitForConnected(200):
            time.sleep(0.1)
            continue
        # conectado: se manda UNA sola vez (si se reintentara, el otro abriría los archivos dos veces)
        sock.write(msg)
        sock.flush()
        while sock.bytesToWrite() > 0:      # (si flush() ya mandó todo, no hay nada que esperar)
            if not sock.waitForBytesWritten(3000):
                sock.abort()
                return False
        sock.waitForReadyRead(15000)    # el otro puede estar ocupado abriendo videos: se espera, pero ya llegó
        sock.disconnectFromServer()
        return True
    return False


class InstanceServer(QObject):
    """Escucha a los FiruPlayer que se abren después y abre sus archivos acá, en ventanas nuevas."""

    def __init__(self, parent=None):
        super().__init__(parent)
        from PySide6.QtNetwork import QLocalServer
        QLocalServer.removeServer(instance_name())        # si quedó uno viejo de un cierre forzado
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        self.ok = self.server.listen(instance_name())
        self.server.newConnection.connect(self._new)
        self._buf: dict = {}

    def _new(self):
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            self._buf[sock] = b""
            sock.readyRead.connect(lambda s=sock: self._read(s))
            sock.disconnected.connect(sock.deleteLater)

    def _read(self, sock):
        self._buf[sock] = self._buf.get(sock, b"") + bytes(sock.readAll())
        if b"\n" not in self._buf[sock]:
            return
        line = self._buf.pop(sock).split(b"\n", 1)[0]
        try:
            files = [f for f in json.loads(line.decode("utf-8")).get("files", []) if os.path.isfile(f)]
        except (ValueError, AttributeError):
            files = []
        sock.write(b"ok\n")
        sock.flush()
        QTimer.singleShot(0, lambda: open_from_outside(files))


def check_recovery():
    """Al arrancar: si quedaron dibujos de un cierre forzado (cuelgue, PC apagada), ofrecer recuperarlos."""
    if not STORE:
        return
    d = STORE.path.parent / "recuperar"
    old_dir = d / "descartados"           # 3.2: lo descartado se guarda 7 días por si fue un error
    if old_dir.is_dir():
        for f in old_dir.glob("*.json"):
            try:
                if time.time() - f.stat().st_mtime > 7 * 86400:
                    f.unlink()
            except OSError:
                pass
    live = {os.path.normcase(w.rec_path) for w in WINDOWS if w.rec_path}   # (no por pid: tras reiniciar la PC se repite)
    files = sorted(d.glob("*.json")) if d.is_dir() else []
    files = [f for f in files if os.path.normcase(str(f)) not in live]
    if not files:
        return
    parent = WINDOWS[0] if WINDOWS else None
    dlg = ask(parent, _("FiruPlayer se cerró sin que guardaras unos cambios."),
              [("recuperar", _("Recuperar dibujos")), ("descartar", _("Descartarlos"))],
              detail=tr("Quedaron {n} ventanas con dibujos.", n=len(files)), cancel=False)
    if dlg is None:
        return                      # se cerró la pregunta: quedan para la próxima vez
    failed = []
    for f in files:
        if dlg.choice == "recuperar" and restore_recovery(str(f)) is None:
            failed.append(f.name)
        try:
            if dlg.choice == "descartar":
                old_dir.mkdir(parents=True, exist_ok=True)
                os.replace(f, old_dir / f.name)
                os.utime(old_dir / f.name)        # los 7 días cuentan desde que se descartó
            else:
                f.unlink()
        except OSError:
            pass
    if failed:
        QMessageBox.warning(parent, APP_NAME, _("No pude recuperar algunos dibujos: no encontré los videos."))


def _same_movie(a: Doc, b: Doc) -> bool:
    """¿Las dos películas son los mismos tramos (mismo archivo, mismo inicio y fin)?"""
    def sig(d):
        return [(os.path.normcase(os.path.abspath(s.path)), round(s.start, 3), round(s.end, 3)) for s in d.segments]
    return sig(a) == sig(b)


def restore_recovery(path: str) -> "PlayerWindow | None":
    try:
        data = DB.leer_recuperacion(path)
    except (OSError, ValueError, DB.FormatoError) as e:
        print("[recuperación]", e, file=sys.stderr)
        return None
    import edicion
    doc = Doc()
    for t in data.get("tramos", []):
        if os.path.isfile(t.get("path", "")):
            doc.segments.append(Segment(**{k: t[k] for k in ("path", "start", "end", "whole", "fps", "image", "uid", "rot", "flip")
                                           if k in t}))
    if not doc.segments:
        return None
    edicion.reserve_uids(max(sg.uid for sg in doc.segments))
    doc.drawings = dict(data["dibujos"])
    doc.drawings_dirty = True
    doc.file, doc.edit_path = data.get("file"), data.get("edit_path")
    doc.firu_mkv = bool(data.get("firu_mkv"))
    doc.fit = data.get("fit")
    doc.no_ask = dict(data.get("no_ask") or {})
    cv = data.get("canvas")
    doc.canvas = (int(cv[0]), int(cv[1])) if cv and len(cv) == 2 else None
    doc.corners = data.get("corners") if data.get("corners") in ("negro", "llenar") else None
    cr = data.get("crop")                              # 3.6
    doc.crop = tuple(int(v) for v in cr) if cr and len(cr) == 4 else None
    try:
        doc.audio_delay = sonido.clamp_delay(int(data.get("audio_delay") or 0))
    except (TypeError, ValueError):
        doc.audio_delay = 0
    doc.modified = bool(data.get("modified", doc.file is None and doc.edit_path is None))
    same = next((x for x in WINDOWS if not x.doc.empty and not x.doc.drawings and _same_movie(x.doc, doc)
                 and not x.doc.has_transforms() and not doc.has_transforms()
                 and not x.doc.crop and not doc.crop), None)
    if same is not None:                # el mismo video ya está abierto: los dibujos van ahí, sin ventana nueva
        umap = {a.uid: b.uid for a, b in zip(doc.segments, same.doc.segments)}
        same.doc.change_drawings({(umap.get(u, u), n): d for (u, n), d in doc.drawings.items()})
        same._after_drawing_change()
        same.show()
        same.raise_()
        return same
    w = next((x for x in WINDOWS if x.doc.empty), None) or new_window()
    w.doc = doc
    w.sized = False
    w._watch_sources()
    w.reload(0.0, play=False)
    w._after_drawing_change()
    w.show()
    return w


WIZARD_ACTIVE = False                  # mientras el asistente está abierto, los archivos que llegan esperan
PENDING_FILES: list[str] = []


def open_from_outside(files: list[str]):
    """Archivos que llegan de otro proceso (doble clic en el Explorador): cada uno en su ventana (si hay una
    ventana vacía, se usa ésa). Sin archivos: una ventana nueva vacía."""
    if WIZARD_ACTIVE:                  # el asistente va primero: se abren al terminar
        PENDING_FILES.extend(files)
        return
    targets = []
    if not files:
        targets.append(new_window(near=WINDOWS[-1] if WINDOWS else None))
    for f in files:
        empty = next((w for w in WINDOWS if w.doc.empty and w.isVisible()), None)
        w = empty or new_window(near=WINDOWS[-1] if WINDOWS else None)
        w.load_path(f)
        targets.append(w)
    for w in targets[-1:]:
        w.show()
        if w.isMinimized():
            w.showNormal()
        w.raise_()
        w.activateWindow()


def open_prefs_folder(folder: Path | None = None):
    """Abre la carpeta de preferencias y registros (está en AppData, que Windows esconde)."""
    folder = folder or STORE.path.parent
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))


def warn_abnormal_exit(folder: Path):
    r = ask(QApplication.activeWindow(), tr("La última vez FiruPlayer se cerró de golpe.\n\nQuedó anotado lo que "
                                            "estaba haciendo. Si querés ayudar a arreglarlo, mandame los archivos "
                                            "«cierre-anormal.log» y «errores.log» de la carpeta que se abre."),
            [("abrir", tr("Abrir la carpeta")), ("nada", tr("Ahora no"))])
    if r is not None and r.choice == "abrir":
        open_prefs_folder(folder)


HANG_SECONDS = 20
_HANG_WATCH = None


def start_hang_watch(log, seconds: int = HANG_SECONDS):
    """3.1: vigilante de cuelgues. Un temporizador de Qt (que sigue andando dentro de los diálogos, también los de
    Windows) rearma cada segundo una alarma de faulthandler. Si el programa se traba y no vuelve al bucle de Qt
    durante `seconds`, la alarma (un hilo en C, no necesita al intérprete) escribe en «errores.log» la pila de
    todos los hilos: dice exactamente dónde quedó trabado. Además un hilo de Python lo anota en la bitácora."""
    global _HANG_WATCH
    import faulthandler
    import threading
    state = {"beat": time.monotonic(), "noted": False, "stop": False}

    def arm():
        state["beat"] = time.monotonic()
        if state["noted"]:
            state["noted"] = False
            trace(f"CUELGUE terminado: volvió a responder")
        try:
            faulthandler.dump_traceback_later(seconds, repeat=False, file=log, exit=False)
        except (RuntimeError, ValueError, OSError):
            pass

    def watch():
        while not state["stop"]:
            time.sleep(1.0)
            stale = time.monotonic() - state["beat"]
            if stale >= seconds and not state["noted"]:
                state["noted"] = True
                trace(f"CUELGUE: el programa no responde hace {stale:.0f} s (la pila de cada hilo queda en errores.log)")
                try:
                    log.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} ({APP_VERSION}) CUELGUE: más de "
                              f"{seconds} s sin responder; abajo, dónde estaba cada hilo\n")
                except (OSError, ValueError):
                    pass

    def stop():
        state["stop"] = True
        try:
            faulthandler.cancel_dump_traceback_later()
        except Exception:
            pass

    timer = QTimer()
    timer.setInterval(1000)
    timer.timeout.connect(arm)
    timer.start()
    arm()
    threading.Thread(target=watch, name="vigilante", daemon=True).start()
    app = QApplication.instance()
    if app is not None:
        app.aboutToQuit.connect(stop)
    _HANG_WATCH = (timer, state, stop)


def install_crash_log(folder: Path):
    """Beta 2: los errores (y los cuelgues del código nativo) quedan escritos en «errores.log» de la carpeta de
    preferencias, y un error de un botón no cierra el programa. Sin consola (versión instalada) no hay donde
    escribirlos, y PySide puede cerrarse solo al querer imprimir un error."""
    import faulthandler
    import traceback
    try:
        folder.mkdir(parents=True, exist_ok=True)
        diagnostico.trim_errors_log(folder / "errores.log")
        log = open(folder / "errores.log", "a", encoding="utf-8", buffering=1)
    except OSError:
        log = None
    if log is not None:
        try:                                          # 3.4: se sabe de qué sesión y versión es cada error
            log.write(f"\n===== INICIO {time.strftime('%Y-%m-%d %H:%M:%S')} ({APP_VERSION}) =====\n")
        except (OSError, ValueError):
            pass
        if sys.stderr is None:
            sys.stderr = log
        if sys.stdout is None:
            sys.stdout = log
        try:
            faulthandler.enable(file=log, all_threads=False)
        except (RuntimeError, ValueError):
            pass
        start_hang_watch(log)
    last = {"t": 0.0}

    def hook(et, ev, tb):
        text = "".join(traceback.format_exception(et, ev, tb))
        if log is not None:
            try:
                log.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} ({APP_VERSION})\n{text}")
            except (OSError, ValueError):
                pass
        trace("ERROR de Python:", repr(ev), "|", text.strip().splitlines()[-3:])
        sys.__excepthook__(et, ev, tb) if sys.__stderr__ is not None else None
        if time.monotonic() - last["t"] > 10:        # un aviso, no una cascada
            last["t"] = time.monotonic()
            try:
                QMessageBox.warning(QApplication.activeWindow(), APP_NAME,
                                    tr("Pasó un error inesperado: {a0}\n\nQuedó anotado en:\n{a1}\n\nPodés seguir "
                                       "trabajando. Si se repite, mandame ese archivo.", a0=ev, a1=folder / "errores.log"))
            except Exception:
                pass
    sys.excepthook = hook


def main():
    global STORE, THUMBS
    if sys.platform == "win32":
        try:   # ícono propio en la barra de tareas
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FiruPlayer.FiruPlayer")
        except Exception:
            pass
    app = QApplication(sys.argv)
    files = [a for a in sys.argv[1:] if os.path.isfile(a)]
    # instancia única: si ya hay un FiruPlayer abierto, le pasamos los archivos y listo
    from PySide6.QtCore import QLockFile
    import tempfile
    lock = QLockFile(os.path.join(tempfile.gettempdir(), instance_name() + ".lock"))
    primary = lock.tryLock(150)
    if not primary and send_to_running_instance(files):
        sys.exit(0)
    app.setApplicationName(APP_ID)              # carpeta de preferencias sin espacios
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(QIcon(str(window_icon_path())))
    _exportar.ICON_PATH = window_icon_path()
    app.setQuitOnLastWindowClosed(False)        # 3.6: ver maybe_quit (una ventana puede seguir exportando escondida)
    _exportar.ON_ALL_DONE = maybe_quit
    app.setStyle(AppStyle("Fusion"))
    WA.cleanup_old()
    app.aboutToQuit.connect(WA.cleanup)       # la carpeta temporal de WhatsApp se borra al cerrar
    apply_theme()
    try:     # si el usuario cambia claro/oscuro en Windows, la app cambia en el momento
        app.styleHints().colorSchemeChanged.connect(lambda *_: apply_theme())
    except AttributeError:
        pass
    locale.setlocale(locale.LC_NUMERIC, "C")    # libmpv lo necesita
    STORE = Store()
    apply_note_frames()
    install_crash_log(STORE.path.parent)
    diagnostico.TRACE = diagnostico.Trace(STORE.path.parent, APP_VERSION)
    app.aboutToQuit.connect(diagnostico.TRACE.close_clean)
    if diagnostico.TRACE.abnormal is not None:       # la vez anterior se cerró de golpe: avisar una sola vez
        QTimer.singleShot(2500, lambda: warn_abnormal_exit(STORE.path.parent))
    Doc.max_undo = int(STORE.data.get("undo_levels", 200) or 200)
    idioma.set_language(idioma.resolve(STORE.data.get("language", "sistema")))
    install_qt_translation()
    app.aboutToQuit.connect(cleanup_temp)     # listas de imágenes para mpv / FFmpeg
    for s in app.screens():                   # 3.7: para entender lo que no entra en la pantalla
        trace("pantalla:", s.size().toTuple(), "disponible", s.availableGeometry().size().toTuple(), "escala",
              s.devicePixelRatio())
    server = InstanceServer(app) if primary else None
    app._firu_lock, app._firu_server = lock, server       # que no se borren mientras corre
    THUMBS = ThumbnailWorker()
    want_prefs = False
    w = None
    if STORE.fresh and not (STORE.data.get("onboarding") or {}).get("hecho"):
        import bienvenida
        w = PlayerWindow()                  # sin mostrar todavía: así ya existen los atajos que el asistente enseña
        WINDOWS.append(w)
        want_prefs = bienvenida.run_wizard(sys.modules[__name__]).open_prefs      # primera vez: el asistente va primero
        files = files + PENDING_FILES
        PENDING_FILES.clear()
        w.show()
    if w is None:
        w = new_window()
    if files:
        w.open_paths(files)
    if want_prefs:
        QTimer.singleShot(300, lambda: w.show_prefs(tab="atajos"))
    if primary:
        QTimer.singleShot(400, check_recovery)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
