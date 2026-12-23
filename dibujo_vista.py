"""Dibujos de FiruPlayer 2.0: cómo se ven (Qt).

- paint_ops(): LA rutina que dibuja los trazos. La usan la pantalla y la exportación (así salen iguales).
- render_image(): un dibujo a QImage transparente de W×H (para exportar con FFmpeg).
- DrawLayer: capa transparente encima del video (hija del VideoWidget, como los botones superpuestos de la 1.1).
  Sólo pinta con el video en pausa. En modo dibujo recibe el mouse; en modo video lo deja pasar.
- ToolPalette: herramientas (izquierda). NotesPanel: panel lateral de notas (derecha).
"""
from __future__ import annotations

import math
import sys

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen,
                           QPainterPathStroker)
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QColorDialog, QComboBox, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QSlider,
                               QSpinBox, QToolButton, QVBoxLayout, QWidget)

from dibujos import MAX_CUADROS, TEXT_SIZES, Dibujo
from idioma import _, tr

COLORS = ("#ff3b30", "#ffcc00", "#34c759", "#00c7ff", "#3478f6", "#ffffff", "#000000")
FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"


def contrast(color: str) -> QColor:
    """Color del reborde: el contrario de la letra (blanco si es oscura, negro si es clara)."""
    c = QColor(color)
    lum = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
    return QColor("#ffffff") if lum < 140 else QColor("#000000")


def text_path(op, scale: float) -> QPainterPath:
    _k, _color, size, _outline, x, y, text = op
    f = QFont(FONT_FAMILY)
    f.setPixelSize(max(4, int(round(size * scale))))
    f.setBold(True)
    path = QPainterPath()
    path.addText(QPointF(x * scale, y * scale + QFontMetricsF(f).ascent()), f, text)
    return path


def arrow_path(p1: QPointF, p2: QPointF, width: float) -> QPainterPath:
    path = QPainterPath(p1)
    path.lineTo(p2)
    ang = math.atan2(p2.y() - p1.y(), p2.x() - p1.x())
    head = max(10.0, width * 4)
    for da in (math.radians(155), math.radians(-155)):
        path.moveTo(p2)
        path.lineTo(p2 + QPointF(math.cos(ang + da) * head, math.sin(ang + da) * head))
    return path


def paint_ops(p: QPainter, ops, scale: float):
    """Dibujar los trazos sobre una imagen transparente. scale = ancho de la película en píxeles (las coordenadas
    están divididas por el ancho). El painter ya tiene puesto el corrimiento al rincón del video."""
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    for op in ops:
        k = op[0]
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        if k in ("lapiz", "goma"):
            if k == "lapiz":
                color, width, pts = QColor(op[1]), op[2], op[3]
            else:
                p.setCompositionMode(QPainter.CompositionMode_Clear)
                color, width, pts = QColor(0, 0, 0), op[1], op[2]
            w = max(1.0, width * scale)
            pen = QPen(color, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            if len(pts) == 1:
                x, y = pts[0]
                p.drawPoint(QPointF(x * scale, y * scale))
            else:
                path = QPainterPath(QPointF(pts[0][0] * scale, pts[0][1] * scale))
                for x, y in pts[1:]:
                    path.lineTo(QPointF(x * scale, y * scale))
                p.drawPath(path)
        elif k == "flecha":
            color, width, (x1, y1, x2, y2) = QColor(op[1]), op[2], op[3]
            w = max(1.0, width * scale)
            p.setPen(QPen(color, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(arrow_path(QPointF(x1 * scale, y1 * scale), QPointF(x2 * scale, y2 * scale), w))
        elif k == "texto":
            path = text_path(op, scale)
            if op[3]:                                   # reborde del color contrario
                ow = max(2.0, op[2] * scale * 0.16)
                p.setPen(QPen(contrast(op[1]), ow, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(op[1])))
            p.drawPath(path)
    p.setCompositionMode(QPainter.CompositionMode_SourceOver)


def render_stack(ds: list, w: int, h: int) -> QImage:
    """3.5: varios dibujos que se ven en el mismo cuadro, uno encima del otro (el último arriba), a una imagen."""
    if len(ds) == 1:
        return render_image(ds[0], w, h)
    out = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    for d in ds:
        p.drawImage(0, 0, render_image(d, w, h))
    p.end()
    return out


def render_image(d: Dibujo, w: int, h: int) -> QImage:
    """El dibujo a una imagen transparente de w×h (con su transparencia aplicada), para exportar."""
    layer = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    layer.fill(Qt.transparent)
    p = QPainter(layer)
    paint_ops(p, d.ops, float(w))
    p.end()
    if d.opacidad >= 0.999:
        return layer
    out = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setOpacity(d.opacidad)
    p.drawImage(0, 0, layer)
    p.end()
    return out


# =========================================================================== capa sobre el video
class DrawLayer(QWidget):
    """Encima del VideoWidget. El dueño (la ventana) le da: el dibujo del cuadro, el rectángulo de la imagen y
    qué hacer con los trazos nuevos."""
    stroke_done = Signal(object)          # un trazo terminado (op)
    pan_by = Signal(QPoint)               # arrastrar con el botón del medio / derecho
    zoom_at = Signal(float, QPoint)       # rueda
    reset_zoom = Signal()

    def __init__(self, parent, win):
        super().__init__(parent)
        self.win = win
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setMouseTracking(True)
        self.drawing: Dibujo | None = None        # el del cuadro actual (None: no se muestra nada)
        self.below: list[Dibujo] = []             # 3.5: otros dibujos largos que se ven en este cuadro (debajo)
        self.preview_opacity: float | None = None
        self.active = False                       # modo dibujo
        self._pts: list[tuple[float, float]] = []
        self._arrow: tuple[float, float, float, float] | None = None
        self._pan_from: QPoint | None = None
        self._pan_moved = False
        self.editor: QLineEdit | None = None
        self.mark = "borde"                       # 3.6: marca de modo dibujo: "borde" | "punto" | "nada"
        # 3.7: mientras se elige el recorte, el video se ve entero y lo que se saca queda oscurecido:
        # (ancho y alto sin recortar, recorte de antes, recorte nuevo); None: no se está recortando
        self.crop_preview: tuple | None = None
        self.mark_painted: tuple | None = None    # 3.7: dónde se pintó la marca la última vez (para la bitácora)

    # --- coordenadas: pantalla <-> imagen (dividido por el ancho de la película) ---
    def video_rect(self) -> QRectF:
        v = self.win.video
        fw, fh = v._fit_size()
        s = 2 ** v.zoom
        vw, vh = fw * s, fh * s
        cx = v.width() / 2 + v.pan_x * vw
        cy = v.height() / 2 + v.pan_y * vh
        return QRectF(cx - vw / 2, cy - vh / 2, vw, vh)

    @staticmethod
    def _cropped(full: QRectF, W: int, H: int, crop) -> QRectF:
        """El pedazo de `full` (la película entera en la pantalla) que deja un recorte (izq., der., arriba, abajo)."""
        l, r, t, b = crop or (0, 0, 0, 0)
        kx, ky = full.width() / W, full.height() / H
        return QRectF(full.left() + l * kx, full.top() + t * ky, (W - l - r) * kx, (H - t - b) * ky)

    def drawing_rect(self) -> QRectF:
        """Dónde van los dibujos: la imagen o, al elegir un recorte, la parte que dejaba el recorte de antes (los
        dibujos están en ese cuadro)."""
        r = self.video_rect()
        if self.crop_preview:
            W, H, old, _new = self.crop_preview
            return self._cropped(r, W, H, old)
        return r

    def to_image(self, p: QPointF) -> tuple[float, float]:
        r = self.video_rect()
        return (p.x() - r.left()) / r.width(), (p.y() - r.top()) / r.width()

    def set_active(self, on: bool):
        self.active = on
        self.setAttribute(Qt.WA_TransparentForMouseEvents, not on)
        self.setCursor(Qt.CrossCursor if on else Qt.ArrowCursor)
        if not on:
            self._cancel_text()
        self.update()

    # --- pintar ---
    def _paint_below(self):
        """3.5: los dibujos de abajo, cada uno con su transparencia (sólo se dibuja sobre el de arriba)."""
        r = self.drawing_rect()
        p = QPainter(self)
        p.setClipRect(r)
        for d in self.below:
            if not d.ops:
                continue
            dpr = self.devicePixelRatioF()
            img = QImage(QSize(int(self.width() * dpr), int(self.height() * dpr)), QImage.Format_ARGB32_Premultiplied)
            img.setDevicePixelRatio(dpr)
            img.fill(Qt.transparent)
            q = QPainter(img)
            q.setClipRect(r)
            q.translate(r.topLeft())
            paint_ops(q, d.ops, r.width())
            q.end()
            p.setOpacity(d.opacidad)
            p.drawImage(0, 0, img)
        p.end()

    MARK_COLOR = QColor("#ff2d2d")

    def _paint_mark(self):
        """3.6: en modo dibujo, un borde rojo finito alrededor de la imagen (o un punto rojo en una esquina). Es sólo
        de la pantalla: no está en los dibujos, así que no sale en lo exportado."""
        if not self.active or self.mark not in ("borde", "punto"):
            return
        r = self.video_rect().intersected(QRectF(self.rect()))
        if r.width() < 4 or r.height() < 4:
            return
        self.mark_painted = r.toRect().getRect()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, self.mark == "punto")
        if self.mark == "borde":
            p.setPen(QPen(self.MARK_COLOR, 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(r.adjusted(1, 1, -1, -1))
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(self.MARK_COLOR)
            p.drawEllipse(QPointF(r.right() - 17, r.top() + 17), 5, 5)
        p.end()

    def _paint_crop(self):
        """3.7: lo que saca el recorte que se está eligiendo, oscurecido, y una línea fina en el borde nuevo."""
        W, H, _old, new = self.crop_preview
        full = self.video_rect()
        keep = self._cropped(full, W, H, new)
        p = QPainter(self)
        shade = QPainterPath()
        shade.addRect(full)
        hole = QPainterPath()
        hole.addRect(keep)
        p.fillPath(shade.subtracted(hole), QColor(0, 0, 0, 175))
        if new:
            p.setPen(QPen(QColor(255, 255, 255, 200), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRect(keep.adjusted(0.5, 0.5, -0.5, -0.5))
        p.end()

    def paintEvent(self, _e):
        if self.below:
            self._paint_below()
        self._paint_ops()
        if self.crop_preview:
            self._paint_crop()
        self._paint_mark()

    def _paint_ops(self):
        ops = list(self.drawing.ops) if self.drawing else []
        tool = self.win.tool
        if self._pts:
            if tool == "goma":
                ops.append(("goma", self.win.stroke_width(), tuple(self._pts)))
            else:
                ops.append(("lapiz", self.win.color, self.win.stroke_width(), tuple(self._pts)))
        if self._arrow:
            ops.append(("flecha", self.win.color, self.win.stroke_width(), self._arrow))
        if not ops:
            return
        r = self.drawing_rect()
        dpr = self.devicePixelRatioF()
        img = QImage(QSize(int(self.width() * dpr), int(self.height() * dpr)), QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setClipRect(r)
        p.translate(r.topLeft())
        paint_ops(p, ops, r.width())
        p.end()
        p = QPainter(self)
        op = self.preview_opacity if self.preview_opacity is not None else (
            self.drawing.opacidad if self.drawing else 1.0)
        p.setOpacity(op)
        p.drawImage(0, 0, img)
        p.end()

    # --- mouse (sólo en modo dibujo) ---
    def mousePressEvent(self, e):
        pos = e.position()
        if e.button() in (Qt.MiddleButton, Qt.RightButton):
            self._pan_from = pos.toPoint()
            self._pan_moved = False
            self.setCursor(Qt.ClosedHandCursor)
            return
        if e.button() != Qt.LeftButton:
            return
        if not self.video_rect().contains(pos) and self.win.tool != "texto":
            return
        tool = self.win.tool
        if tool in ("lapiz", "goma"):
            self._pts = [self.to_image(pos)]
        elif tool == "flecha":
            x, y = self.to_image(pos)
            self._arrow = (x, y, x, y)
        elif tool == "texto":
            self._start_text(pos.toPoint())
        self.update()

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self._pan_from is not None:
            d = pos.toPoint() - self._pan_from
            if d.manhattanLength() > 2:
                self._pan_moved = True
            self._pan_from = pos.toPoint()
            self.pan_by.emit(d)
            return
        if self._pts:
            x, y = self.to_image(pos)
            lx, ly = self._pts[-1]
            if abs(x - lx) + abs(y - ly) > 0.0008:
                self._pts.append((x, y))
                self.update()
        elif self._arrow:
            x1, y1 = self._arrow[:2]
            self._arrow = (x1, y1) + self.to_image(pos)
            self.update()

    def mouseReleaseEvent(self, e):
        if self._pan_from is not None and e.button() in (Qt.MiddleButton, Qt.RightButton):
            if not self._pan_moved and e.button() == Qt.MiddleButton:
                self.reset_zoom.emit()
            self._pan_from = None
            self.setCursor(Qt.CrossCursor)
            return
        if e.button() != Qt.LeftButton:
            return
        if self._pts:
            pts, self._pts = tuple(self._pts), []
            tool = self.win.tool
            self.stroke_done.emit(("goma", self.win.stroke_width(), pts) if tool == "goma" else
                                  ("lapiz", self.win.color, self.win.stroke_width(), pts))
        elif self._arrow:
            a, self._arrow = self._arrow, None
            if abs(a[2] - a[0]) + abs(a[3] - a[1]) > 0.003:
                self.stroke_done.emit(("flecha", self.win.color, self.win.stroke_width(), a))
        self.update()

    def wheelEvent(self, e):
        steps = e.angleDelta().y() / 120.0
        if steps:
            self.zoom_at.emit(steps, e.position().toPoint())
        e.accept()

    # --- texto: un campo en el lugar del clic; Enter lo fija (y ya no se edita), Esc lo cancela ---
    def _start_text(self, at: QPoint):
        self._cancel_text()
        x, y = self.to_image(QPointF(at))
        ed = QLineEdit(self)
        ed.setObjectName("drawText")
        size = TEXT_SIZES[self.win.text_size] * self.video_rect().width()
        f = QFont(FONT_FAMILY)
        f.setPixelSize(max(10, int(size)))
        f.setBold(True)
        ed.setFont(f)
        ed.setStyleSheet(f"QLineEdit#drawText {{ color: {self.win.color}; background: rgba(0,0,0,90); "
                         f"border: 1px dashed #ffffff; padding: 0; }}")
        ed.setPlaceholderText(_("Escribí y apretá Enter"))
        ed.move(at)
        ed.resize(max(220, int(size * 10)), int(size * 1.5) + 6)
        ed.show()
        ed.setFocus()
        ed.returnPressed.connect(lambda: self._commit_text(x, y))
        ed.installEventFilter(self)
        self.editor = ed
        self.text_key = self.win._draw_key()      # si cambia de cuadro antes de Enter, el texto se cancela

    def eventFilter(self, obj, ev):
        from PySide6.QtCore import QEvent
        if obj is self.editor and ev.type() in (QEvent.ShortcutOverride, QEvent.KeyPress) \
                and ev.key() in (Qt.Key_Escape, Qt.Key_Tab):
            if ev.type() == QEvent.ShortcutOverride:
                ev.accept()                  # que Esc / Tab no vayan a los atajos de la ventana
                return True
            if ev.key() == Qt.Key_Escape:
                self._cancel_text()
            else:
                self.editor.returnPressed.emit()
            return True
        return False

    def _commit_text(self, x: float, y: float):
        ed = self.editor
        if ed is None:
            return
        text = ed.text().strip()
        self._cancel_text()
        if text:
            self.stroke_done.emit(("texto", self.win.color, TEXT_SIZES[self.win.text_size],
                                   bool(self.win.text_outline), x, y, text))

    def _cancel_text(self):
        if self.editor is not None:
            self.editor.removeEventFilter(self)
            self.editor.deleteLater()
            self.editor = None
            self.win.setFocus()


# =========================================================================== paleta
class ToolPalette(QFrame):
    """Herramientas del modo dibujo. Le avisa a la ventana con las señales."""
    tool_changed = Signal(str)
    color_changed = Signal(str)
    opacity_preview = Signal(float)
    opacity_set = Signal(float)

    def __init__(self, win, parent=None):
        super().__init__(parent)
        self.win = win
        self.setObjectName("palette")
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        t = QLabel(_("Dibujo"))
        t.setObjectName("palTitle")
        lay.addWidget(t)
        self.group = QButtonGroup(self)
        grid = QGridLayout()
        grid.setSpacing(3)
        for i, (key, label) in enumerate((("lapiz", _("Lápiz")), ("goma", _("Goma")), ("flecha", _("Flecha")),
                                          ("texto", _("Texto")))):
            b = QToolButton(text=label, checkable=True)
            b.setObjectName("palTool")
            b.setFocusPolicy(Qt.NoFocus)
            b.setMinimumWidth(62)
            self.group.addButton(b)
            b.clicked.connect(lambda _=False, k=key: self.tool_changed.emit(k))
            grid.addWidget(b, i // 2, i % 2)
            if key == win.tool:
                b.setChecked(True)
        lay.addLayout(grid)
        cg = QGridLayout()
        cg.setSpacing(3)
        self.swatches = []
        for i, c in enumerate(COLORS):
            b = QToolButton()
            b.setObjectName("swatch")
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.setFixedSize(22, 22)
            b.setStyleSheet(f"QToolButton#swatch {{ background: {c}; border: 2px solid #555; border-radius: 11px; }}"
                            f"QToolButton#swatch:checked {{ border: 2px solid #ffffff; }}")
            b.clicked.connect(lambda _=False, col=c: self.color_changed.emit(col))
            cg.addWidget(b, i // 4, i % 4)
            self.swatches.append((c, b))
        other = QToolButton(text="…", toolTip=_("Otro color"))
        other.setObjectName("palTool")
        other.setFocusPolicy(Qt.NoFocus)
        other.setFixedSize(22, 22)
        other.clicked.connect(self._other_color)
        cg.addWidget(other, 1, 3)
        lay.addLayout(cg)
        lay.addWidget(QLabel(_("Grosor")))
        self.width = QSlider(Qt.Horizontal)
        self.width.setRange(1, 40)
        self.width.setValue(win.width_level)
        self.width.setFocusPolicy(Qt.NoFocus)
        self.width.valueChanged.connect(lambda v: setattr(win, "width_level", v))
        lay.addWidget(self.width)
        lay.addWidget(QLabel(_("Transparencia")))
        self.opacity = QSlider(Qt.Horizontal)
        self.opacity.setRange(10, 100)
        self.opacity.setValue(100)
        self.opacity.setFocusPolicy(Qt.NoFocus)
        self.opacity.setToolTip(_("Del dibujo entero de este cuadro"))
        self.opacity.valueChanged.connect(lambda v: self.opacity_preview.emit(v / 100))
        self.opacity.sliderReleased.connect(lambda: self.opacity_set.emit(self.opacity.value() / 100))
        lay.addWidget(self.opacity)
        lay.addWidget(QLabel(_("Texto")))
        self.size = QComboBox()
        for lab in (_("Chico"), _("Mediano"), _("Grande"), _("Muy grande"), _("Enorme")):
            self.size.addItem(lab)
        self.size.setCurrentIndex(win.text_size)
        self.size.setFocusPolicy(Qt.NoFocus)
        self.size.currentIndexChanged.connect(lambda i: setattr(win, "text_size", i))
        lay.addWidget(self.size)
        self.outline = QCheckBox(_("Reborde"))
        self.outline.setChecked(win.text_outline)
        self.outline.setFocusPolicy(Qt.NoFocus)
        self.outline.setToolTip(_("Borde del color contrario alrededor de las letras, para que se lean sobre "
                                  "cualquier fondo"))
        self.outline.toggled.connect(lambda on: setattr(win, "text_outline", on))
        lay.addWidget(self.outline)
        hint = QLabel(_("Tab: volver al video\nBotón del medio o derecho:\nmover la imagen"))
        hint.setObjectName("palHint")
        lay.addWidget(hint)
        self.set_color(win.color)

    def set_color(self, c: str):
        for col, b in self.swatches:
            b.setChecked(col.lower() == c.lower())

    def set_opacity(self, o: float):
        self.opacity.blockSignals(True)
        self.opacity.setValue(int(round(o * 100)))
        self.opacity.blockSignals(False)

    def _other_color(self):
        c = QColorDialog.getColor(QColor(self.win.color), self, _("Color del dibujo"))
        if c.isValid():
            self.color_changed.emit(c.name())


# =========================================================================== panel de notas
class NotesPanel(QFrame):
    """Panel lateral: una fila por dibujo (cuadro y nota); la nota del cuadro actual se escribe abajo."""
    go_to = Signal(int)                  # cuadro global
    note_edited = Signal(object, str)    # (clave del dibujo: uid del tramo y cuadro en el original, nota)
    delete_drawing = Signal()
    frames_changed = Signal(int)         # 3.4: cuántos cuadros dura (como mínimo, 3.5) cada nota al exportar
    duration_changed = Signal(object, int, bool)   # 3.5: (clave del dibujo, cuadros en el original, todo el clip)
    toggle_draw = Signal()               # 3.6: el atajo del modo dibujo (Tab) apretado mientras se escribe la nota
    WIDTH = 280

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("notes")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(self.WIDTH)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(6)
        t = QLabel(_("Notas y dibujos"))
        t.setObjectName("palTitle")
        lay.addWidget(t)
        self.list = QListWidget()
        self.list.setObjectName("notesList")
        self.list.setWordWrap(True)
        self.list.itemClicked.connect(lambda it: self.go_to.emit(int(it.data(Qt.UserRole))))
        self.list.itemActivated.connect(lambda it: self.go_to.emit(int(it.data(Qt.UserRole))))
        lay.addWidget(self.list, 1)
        self.lbl = QLabel("")
        self.lbl.setObjectName("palHint")
        lay.addWidget(self.lbl)
        self.edit = QPlainTextEdit()
        self.edit.setObjectName("noteEdit")
        self.edit.setPlaceholderText(_("Nota de este cuadro…"))
        self.edit.setFixedHeight(96)
        self.edit.setToolTip(_("Enter: listo. Shift+Enter: otro renglón. Tab: modo dibujo."))
        # 3.6: Tab (o el atajo que tenga «Modo dibujo») guarda la nota y cambia el modo: lo atrapa eventFilter. Ya no se
        # usa setTabChangesFocus: la ventana no deja pasar el foco con Tab, así que el Tab terminaba escrito en la nota.
        self.draw_keys = lambda: ["Tab"]     # la ventana lo cambia por las teclas del atajo (Preferencias → Atajos)
        self.edit.installEventFilter(self)
        self._timer = QTimer(self, interval=600, singleShot=True, timeout=self._emit_note)
        self.edit.textChanged.connect(self._typed)
        lay.addWidget(self.edit)
        # 3.5: cuánto dura el dibujo de este cuadro (y su nota): una fila chica, sin otra lista
        drow = QHBoxLayout()
        drow.setSpacing(4)
        self.dur_lab = QLabel(_("Dura"))
        self.dur_lab.setObjectName("palHint")
        self.dur_frames = QSpinBox()
        self.dur_frames.setObjectName("drawFrames")
        self.dur_frames.setRange(1, MAX_CUADROS)
        self.dur_frames.setSuffix(" " + _("cuadros"))
        self.dur_frames.setFocusPolicy(Qt.ClickFocus)
        self.dur_frames.setKeyboardTracking(False)       # escribir «12» no pasa por «1»
        self.dur_frames.setToolTip(_("Cuántos cuadros se ve este dibujo (con su nota), desde su primer cuadro."))
        self.dur_clip = QCheckBox(_("Hasta el final"))
        self.dur_clip.setObjectName("drawClip")
        self.dur_clip.setFocusPolicy(Qt.ClickFocus)
        self.dur_clip.setToolTip(_("El dibujo dura hasta el final de su clip, aunque después se lo alargue o se lo "
                                   "acorte."))
        self.dur_orig = QLabel("")
        self.dur_orig.setObjectName("palHint")
        self.dur_frames.valueChanged.connect(self._dur_edited)
        self.dur_clip.toggled.connect(self._dur_edited)
        drow.addWidget(self.dur_lab)
        drow.addWidget(self.dur_frames)
        drow.addStretch()
        lay.addLayout(drow)
        lay.addWidget(self.dur_clip)         # 3.7: en su propio renglón (en Windows, al lado del número se cortaba)
        lay.addWidget(self.dur_orig)
        self.dur_orig.hide()
        self._dur_loading = False
        self._dur_key = None                 # el dibujo que muestra la fila
        self._dur_cur = None                 # su duración (cuadros del original) y si es «todo el clip»
        self._dur_shown = 1                  # el número que se le mostró (puede ser lo que se ve, no lo del original)
        self._dur_to_end = 1                 # cuadros del original desde el dibujo hasta el final de su clip
        dur = QHBoxLayout()                  # 3.4: la duración de la nota, a mano (antes sólo en Preferencias)
        dur.setSpacing(4)
        # 3.6: el texto en su propio renglón (en una sola fila con el número se cortaba: «cada nota dura al m…»)
        tip = _("Cuántos cuadros dura, como mínimo, cada nota como subtítulo en el video exportado y en el .srt (si el "
                "dibujo dura más, la nota dura lo mismo que el dibujo). (Nota: en algunos reproductores, como VLC, hace "
                "falta que dure más cuadros para que se vea al avanzar cuadro a cuadro.)")
        lab = QLabel(_("Al exportar, cada nota dura al menos"))
        lab.setObjectName("palHint")
        lab.setWordWrap(True)
        lab.setToolTip(tip)
        self.frames_lab = lab
        lay.addWidget(lab)
        self._loading_frames = False
        self.frames = QSpinBox()
        self.frames.setObjectName("noteFrames")
        self.frames.setRange(1, 300)
        self.frames.setValue(1)
        self.frames.setSuffix(" " + _("cuadros"))
        self.frames.setToolTip(tip)
        self.frames.setFocusPolicy(Qt.ClickFocus)
        self.frames.valueChanged.connect(lambda v: None if self._loading_frames else self.frames_changed.emit(v))
        dur.addWidget(self.frames)
        dur.addStretch()
        lay.addLayout(dur)
        row = QHBoxLayout()
        self.b_del = QPushButton(_("Borrar dibujo"))
        self.b_del.clicked.connect(self.delete_drawing)
        row.addStretch()
        row.addWidget(self.b_del)
        lay.addLayout(row)
        self._loading = False
        self._frame: int | None = None
        self._key = None
        self._sig = None

    def set_frames(self, n: int):
        """Mostrar la duración guardada sin volver a avisar."""
        self._loading_frames = True
        self.frames.setValue(max(1, min(300, int(n or 1))))
        self._loading_frames = False

    def _is_draw_key(self, ev) -> bool:
        """¿La tecla es la del atajo «Modo dibujo» (de fábrica Tab)? Tab y Shift+Tab nunca se escriben en la nota."""
        from PySide6.QtCore import QKeyCombination
        from PySide6.QtGui import QKeySequence
        k = ev.key()
        if k in (Qt.Key_Tab, Qt.Key_Backtab):
            return True
        if k in (Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta):
            return False
        mods = ev.modifiers() & (Qt.ShiftModifier | Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)
        try:
            pressed = QKeySequence(QKeyCombination(mods, Qt.Key(k)))
        except (TypeError, ValueError):
            return False
        try:
            keys = list(self.draw_keys() or [])
        except Exception:
            keys = ["Tab"]
        return any(QKeySequence(x).matches(pressed) == QKeySequence.ExactMatch for x in keys if x)

    def eventFilter(self, obj, ev):
        from PySide6.QtCore import QEvent
        if obj is not self.edit or ev.type() not in (QEvent.ShortcutOverride, QEvent.KeyPress):
            return False
        k = ev.key()
        plain_enter = k in (Qt.Key_Return, Qt.Key_Enter) and not (
            ev.modifiers() & (Qt.ShiftModifier | Qt.ControlModifier | Qt.AltModifier))
        draw = self._is_draw_key(ev)
        if k == Qt.Key_Escape or plain_enter or draw:
            if ev.type() == QEvent.ShortcutOverride:
                ev.accept()                  # la tecla es de la nota (no de un atajo de la ventana)
                return True
            self.flush()                     # Esc / Enter (3.6): listo, deja de escribir
            self.edit.clearFocus()
            if draw:                         # 3.6: Tab guarda la nota y cambia el modo dibujo
                self.toggle_draw.emit()
            return True
        return False

    def _dur_edited(self, *_a):
        if self._dur_loading or self._dur_key is None or self._dur_cur is None:
            return
        cuadros, was_clip = self._dur_cur
        fin = self.dur_clip.isChecked()
        self.dur_frames.setEnabled(not fin)
        if fin:
            n = cuadros
        elif was_clip:                       # se desmarcó «todo el clip»: dura lo que cubría (en el original)
            n = self._dur_to_end
        else:                                # el número cambió: se suma la diferencia (lo borrado sigue sin verse)
            n = cuadros + int(self.dur_frames.value()) - self._dur_shown
        n = max(1, min(MAX_CUADROS, n))
        self._dur_cur = (n, fin)
        self._dur_shown = int(self.dur_frames.value())
        self.duration_changed.emit(self._dur_key, n, fin)

    def _typed(self):
        if not self._loading:            # sólo lo que escribe el usuario (no cuando el panel carga otra nota)
            self._timer.start()

    def _emit_note(self):
        if not self._loading and self._key is not None:
            self.note_edited.emit(self._key, self.edit.toPlainText())

    def flush(self):
        if self._timer.isActive():
            self._timer.stop()
            self._emit_note()

    def refresh(self, items: list[tuple], current_frame: int | None, current: Dibujo | None,
                fmt_frame, current_key=None, info: dict | None = None):
        """items: [(cuadro global donde empieza, Dibujo, cuadro donde termina (sin incluir))]. fmt_frame(k) -> texto
        del cuadro. current_key: la clave del dibujo del cuadro actual (la nota que se está escribiendo va a ESE
        dibujo aunque después cambie la película). info (3.5): {"seen": cuadros que se ven, "clip": todo el clip,
        "short": se ve menos que su duración porque se borraron cuadros}."""
        self._loading = True
        items = [(it[0], it[1], it[2] if len(it) > 2 else it[0] + 1) for it in items]
        sig = tuple((k, d.nota, e) for k, d, e in items)
        if sig != self._sig:                 # rearmar la lista sólo si cambió algo
            self._sig = sig
            self.list.clear()
            for k, d, e in items:
                note = d.nota.strip().replace("\n", " ")
                where = fmt_frame(k)
                if e - k > 1:                    # 3.5: un dibujo largo dice de qué cuadro a qué cuadro
                    where = f"{where}–{fmt_frame(e - 1)}"      # 3.7: sólo los números, sin «cuadros»
                text = where + ("  ·  " + note if note else "  ·  " + _("(sin nota)"))
                it = QListWidgetItem(text)
                it.setData(Qt.UserRole, k)
                self.list.addItem(it)
        sel = next((self.list.item(i) for i in range(self.list.count())
                    if self.list.item(i).data(Qt.UserRole) == current_frame), None)
        if sel is not None:
            self.list.setCurrentItem(sel)
        else:
            self.list.clearSelection()
        if current_frame is None:
            self.lbl.setText("")
            self.edit.setEnabled(False)
        else:
            self.lbl.setText(tr("Cuadro {frame}", frame=fmt_frame(current_frame)))
            self.edit.setEnabled(True)
        text = current.nota if current else ""
        if current_key != self._key:
            self._loading = False
            self.flush()                     # lo que se estaba escribiendo va al dibujo anterior
            self._loading = True
            self._frame = current_frame
            self._key = current_key
            self.edit.setPlainText(text)
        elif self.edit.toPlainText() != text and not self._timer.isActive():
            self.edit.setPlainText(text)     # cambió de afuera (deshacer, importar)
        self.b_del.setEnabled(current is not None)
        self._show_duration(current, info or {})
        self._loading = False

    def _show_duration(self, current: Dibujo | None, info: dict):
        """3.5: la fila «Dura [N] cuadros ☐ Todo el clip» del dibujo actual."""
        self._dur_loading = True
        on = current is not None
        for w in (self.dur_lab, self.dur_frames, self.dur_clip):
            w.setEnabled(on)
        if on:
            seen = int(info.get("seen", current.cuadros))
            clip = bool(current.hasta_fin_clip)
            short = bool(info.get("short")) and not clip
            shown = max(1, min(MAX_CUADROS, seen if (clip or short) else current.cuadros))
            other = self._dur_key != self._key
            self._dur_key = self._key
            self._dur_cur = (current.cuadros, clip)
            self._dur_to_end = int(info.get("to_end", seen) or 1)
            if self.dur_frames.value() != shown and (other or not self.dur_frames.hasFocus()):
                self.dur_frames.setValue(shown)
            self._dur_shown = int(self.dur_frames.value())
            self.dur_clip.setChecked(clip)
            self.dur_frames.setEnabled(not clip)
            self.dur_orig.setText(tr("({n} en el original)", n=current.cuadros) if short else "")
            self.dur_orig.setVisible(short)
        else:
            self._dur_key = self._dur_cur = None
            self.dur_frames.setValue(1)
            self.dur_clip.setChecked(False)
            self.dur_orig.hide()
        self._dur_loading = False


class DrawWarnBar(QFrame):
    """3.6: la barrita que baja arriba del video cuando algo no se puede en modo dibujo. Se va sola a los 3 s."""
    never_again = Signal()
    SHOW_MS = 3000

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("drawWarn")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("#drawWarn { background: #c62828; border-radius: 6px; }"
                           "#drawWarn QLabel { color: white; font-weight: bold; }"
                           "#drawWarn QPushButton, #drawWarn QToolButton { color: white; background: transparent;"
                           " border: 1px solid rgba(255,255,255,0.6); border-radius: 4px; padding: 2px 8px; }")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 6, 6)
        self.lbl = QLabel(_("Estás en modo dibujo"))
        self.lbl.setToolTip(_("Tab vuelve al modo video."))
        self.b_never = QPushButton(_("No volver a mostrar"))
        self.b_never.setFocusPolicy(Qt.NoFocus)
        self.b_never.clicked.connect(self._never)
        self.b_close = QToolButton()
        self.b_close.setText("✕")
        self.b_close.setFocusPolicy(Qt.NoFocus)
        self.b_close.setToolTip(_("Cerrar"))
        self.b_close.clicked.connect(self.hide_bar)
        lay.addWidget(self.lbl, 1)
        lay.addWidget(self.b_never)
        lay.addWidget(self.b_close)
        self._timer = QTimer(self, singleShot=True, interval=self.SHOW_MS, timeout=self.hide_bar)
        self._anim = None
        self.hide()

    def place(self, area: QRectF | None = None):
        """Arriba y centrada en `area` (el lugar del video en la ventana)."""
        par = self.parentWidget()
        if par is None:
            return
        a = area if area is not None else QRectF(par.rect())
        w = int(min(a.width() - 20, max(self.sizeHint().width(), 320)))
        x = int(a.left() + (a.width() - w) / 2)
        self.setFixedWidth(max(120, w))
        self._top = int(a.top() + 8)
        self.move(x, self._top if self.isVisible() else self._top)

    def show_bar(self, area: QRectF | None = None):
        from PySide6.QtCore import QPropertyAnimation, QEasingCurve
        self.place(area)
        h = self.sizeHint().height()
        self.resize(self.width(), h)
        start = QPoint(self.x(), self._top - h - 8)
        end = QPoint(self.x(), self._top)
        was = self.isVisible()
        self.show()
        self.raise_()
        if not was:
            self.move(start)
            self._anim = QPropertyAnimation(self, b"pos", self)
            self._anim.setDuration(150)
            self._anim.setStartValue(start)
            self._anim.setEndValue(end)
            self._anim.setEasingCurve(QEasingCurve.OutCubic)
            self._anim.start()
        self._timer.start()

    def hide_bar(self):
        self._timer.stop()
        self.hide()

    def _never(self):
        self.never_again.emit()
        self.hide_bar()
