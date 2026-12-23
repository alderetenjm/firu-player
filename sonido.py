"""Sonido (3.6): volumen arriba de 100 %, ecualizador de 10 bandas y desfase del audio.

- El ecualizador es uno para todas las ventanas (se guarda en Preferencias). Por dentro son filtros «equalizer» de
  FFmpeg (los mismos para mpv, en vivo, y para exportar): livianos, y sólo los de las bandas que no están en 0.
- El desfase: uno general (sólo para escuchar) y uno de cada archivo (se guarda en el .firuedit y se exporta).
  Positivo = el audio suena más tarde.
- Nada de esto cambia el video: al exportar con algo de esto, sólo el audio se vuelve a comprimir.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
                               QLabel, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget)

from idioma import _, tr

BANDS = (60, 170, 310, 600, 1000, 3000, 6000, 12000, 14000, 16000)       # Hz, como VLC
DB_MAX = 20
DELAY_MAX = 5000                                                         # ms
VOL_MAX_CHOICES = (150, 200, 300)
SIMPLE = (("Graves", (0, 1, 2)), ("Medios", (3, 4, 5)), ("Agudos", (6, 7, 8, 9)))
# Presets propios (los nombres como en VLC, los valores no son los suyos): dB por banda
PRESETS = {
    "Graves": (8, 7, 5, 2, 0, 0, 0, 0, 0, 0),
    "Agudos": (0, 0, 0, 0, 0, 2, 5, 7, 8, 8),
    "Graves y agudos": (7, 5, 2, 0, -2, 0, 2, 5, 7, 7),
    "Voz": (-4, -2, 0, 2, 4, 5, 4, 2, 0, -2),
    "Rock": (5, 4, 2, -2, -3, -1, 2, 4, 5, 5),
    "Pop": (-1, 2, 4, 5, 3, 0, -1, -1, -1, -1),
    "Clásica": (0, 0, 0, 0, 0, 0, -4, -4, -4, -6),
    "Auriculares": (3, 6, 3, -2, -1, 1, 3, 6, 8, 9),
}


def band_label(f: int) -> str:
    return f"{f // 1000} kHz" if f >= 1000 else f"{f} Hz"


def eq_default() -> dict:
    return {"on": False, "bands": [0.0] * len(BANDS), "preamp": 0.0, "simple": False}


def eq_clean(eq) -> dict:
    """Lo guardado en Preferencias, en rango (lo que no sirve vuelve a lo de fábrica)."""
    out = eq_default()
    if not isinstance(eq, dict):
        return out
    try:
        b = [max(-DB_MAX, min(DB_MAX, float(x))) for x in eq.get("bands", [])]
        if len(b) == len(BANDS):
            out["bands"] = b
        out["preamp"] = max(-DB_MAX, min(DB_MAX, float(eq.get("preamp", 0) or 0)))
    except (TypeError, ValueError):
        return eq_default()
    out["on"] = bool(eq.get("on", False))
    out["simple"] = bool(eq.get("simple", False))
    return out


def eq_flat(eq: dict) -> bool:
    return all(abs(x) < 0.05 for x in eq["bands"]) and abs(eq["preamp"]) < 0.05


def eq_filter(eq) -> str:
    """Los filtros de FFmpeg del ecualizador ('' si está apagado o plano)."""
    eq = eq_clean(eq)
    if not eq["on"] or eq_flat(eq):
        return ""
    parts = [f"equalizer=f={f}:t=o:w=1:g={g:g}" for f, g in zip(BANDS, eq["bands"]) if abs(g) >= 0.05]
    if abs(eq["preamp"]) >= 0.05:
        parts.append(f"volume={eq['preamp']:g}dB")
    return ",".join(parts)


def mpv_af(eq) -> str:
    f = eq_filter(eq)
    return f"lavfi=[{f}]" if f else ""


def simple_value(eq: dict, i: int) -> float:
    idx = SIMPLE[i][1]
    return sum(eq["bands"][k] for k in idx) / len(idx)


def set_simple(eq: dict, i: int, v: float) -> dict:
    """Modo simple: mover «graves», «medios» o «agudos» pone ese valor en sus bandas."""
    eq = eq_clean(eq)
    for k in SIMPLE[i][1]:
        eq["bands"][k] = max(-DB_MAX, min(DB_MAX, float(v)))
    eq["on"] = True
    return eq


def clamp_delay(ms) -> int:
    try:
        return max(-DELAY_MAX, min(DELAY_MAX, int(round(float(ms)))))
    except (TypeError, ValueError):
        return 0


def audio_filters(sound: dict | None) -> list[str]:
    """Filtros del audio exportado: desfase, ecualizador y volumen (en ese orden). El largo lo arregla quien llama."""
    if not sound:
        return []
    out = []
    d = clamp_delay(sound.get("delay", 0))
    if d > 0:
        out.append(f"adelay=delays={d}:all=1")
    elif d < 0:
        out.append(f"atrim=start={-d / 1000:.3f},asetpts=PTS-STARTPTS")
    if sound.get("eq"):
        out.append(sound["eq"])
    v = sound.get("volume")
    if v and int(v) != 100:
        out.append(f"volume={int(v) / 100:g}")
    return out


class VolumeSlider(QSlider):
    """La barrita del volumen: verde hasta 100 % y naranja arriba (como VLC), con una rayita en el 100."""
    GREEN, ORANGE = QColor("#34c759"), QColor("#ff9500")

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        lo, hi = self.minimum(), max(self.minimum() + 1, self.maximum())
        vertical = self.orientation() == Qt.Vertical
        L = (self.height() if vertical else self.width()) - 12
        def pos(v):                      # de valor a píxel (de abajo hacia arriba en vertical)
            f = (v - lo) / (hi - lo)
            return (self.height() - 6 - f * L) if vertical else (6 + f * L)
        c = (self.width() if vertical else self.height()) / 2
        groove = 4
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(128, 128, 128, 110))
        if vertical:
            p.drawRoundedRect(QRectF(c - groove / 2, 6, groove, L), 2, 2)
        else:
            p.drawRoundedRect(QRectF(6, c - groove / 2, L, groove), 2, 2)
        v = self.value()
        for a, b, col in ((lo, min(v, 100), self.GREEN), (100, v, self.ORANGE)):
            if b <= a:
                continue
            p.setBrush(col)
            if vertical:
                p.drawRoundedRect(QRectF(c - groove / 2, pos(b), groove, pos(a) - pos(b)), 2, 2)
            else:
                p.drawRoundedRect(QRectF(pos(a), c - groove / 2, pos(b) - pos(a), groove), 2, 2)
        if hi > 100:                     # la rayita del 100 %
            p.setPen(QPen(self.palette().text().color(), 1))
            if vertical:
                p.drawLine(QPointF(c - 6, pos(100)), QPointF(c + 6, pos(100)))
            else:
                p.drawLine(QPointF(pos(100), c - 6), QPointF(pos(100), c + 6))
        p.setPen(QPen(QColor(0, 0, 0, 90), 1))
        p.setBrush(self.ORANGE if v > 100 else self.GREEN)
        hp = QPointF(c, pos(v)) if vertical else QPointF(pos(v), c)
        p.drawEllipse(hp, 6, 6)
        p.end()


class EqDialog(QDialog):
    """Sonido → Ecualizador y desfase… Una sola, para todas las ventanas; queda abierta mientras se reproduce."""
    eq_changed = Signal(dict)
    general_delay_changed = Signal(int)
    file_delay_changed = Signal(int)

    def __init__(self, eq: dict, general_ms: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Ecualizador y desfase"))
        self.setWindowModality(Qt.NonModal)
        self.eq = eq_clean(eq)
        self._loading = False
        lay = QVBoxLayout(self)
        # --- ecualizador
        ge = QGroupBox(_("Ecualizador (para todas las ventanas)"))
        ve = QVBoxLayout(ge)
        top = QHBoxLayout()
        self.c_simple = QCheckBox(_("Simple: graves, medios y agudos"))
        self.c_simple.toggled.connect(self._simple_toggled)
        self.c_preset = QComboBox()
        self.c_preset.addItem(_("Presets…"), "")
        for name in PRESETS:
            self.c_preset.addItem(_(name), name)
        self.c_preset.activated.connect(self._preset)
        self.b_flat = QPushButton(_("Plano"))
        self.b_flat.setToolTip(_("Todas las bandas a 0 dB."))
        self.b_flat.clicked.connect(self.flat)
        self.b_onoff = QPushButton()
        self.b_onoff.setToolTip(_("Apagarlo no pierde el ajuste."))
        self.b_onoff.clicked.connect(self.toggle_on)
        self.lbl_state = QLabel()
        self.lbl_state.setObjectName("hint")
        top.addWidget(self.c_simple)
        top.addStretch()
        top.addWidget(self.c_preset)
        top.addWidget(self.b_flat)
        top.addWidget(self.b_onoff)
        ve.addLayout(top)
        ve.addWidget(self.lbl_state)
        self.full = QWidget()
        grid = QGridLayout(self.full)
        grid.setContentsMargins(0, 0, 0, 0)
        self.sliders = []
        self.values = []
        cols = [("Pre", None)] + [(band_label(f), i) for i, f in enumerate(BANDS)]
        for c, (lab, i) in enumerate(cols):
            s = self._slider()
            s.valueChanged.connect(lambda v, i=i: self._band_moved(i, v))
            val = QLabel("0")
            val.setAlignment(Qt.AlignCenter)
            name = QLabel(_("Preamp.") if i is None else lab)
            name.setAlignment(Qt.AlignCenter)
            grid.addWidget(val, 0, c)
            grid.addWidget(s, 1, c, Qt.AlignHCenter)
            grid.addWidget(name, 2, c)
            if i is None:
                self.pre_slider, self.pre_val = s, val
            else:
                self.sliders.append(s)
                self.values.append(val)
        self.simple = QWidget()
        sg = QGridLayout(self.simple)
        sg.setContentsMargins(0, 0, 0, 0)
        self.simple_sliders = []
        self.simple_values = []
        for c, (name, _idx) in enumerate(SIMPLE):
            s = self._slider()
            s.valueChanged.connect(lambda v, c=c: self._simple_moved(c, v))
            val = QLabel("0")
            val.setAlignment(Qt.AlignCenter)
            lb = QLabel(_(name))
            lb.setAlignment(Qt.AlignCenter)
            sg.addWidget(val, 0, c)
            sg.addWidget(s, 1, c, Qt.AlignHCenter)
            sg.addWidget(lb, 2, c)
            self.simple_sliders.append(s)
            self.simple_values.append(val)
        ve.addWidget(self.full)
        ve.addWidget(self.simple)
        lay.addWidget(ge)
        # --- desfase
        gd = QGroupBox(_("Desfase del audio"))
        fd = QFormLayout(gd)
        self.s_general = self._delay_spin()
        self.s_general.setValue(clamp_delay(general_ms))
        self.s_general.valueChanged.connect(lambda v: None if self._loading else self.general_delay_changed.emit(v))
        self.s_file = self._delay_spin()
        self.s_file.valueChanged.connect(lambda v: None if self._loading else self.file_delay_changed.emit(v))
        self.lbl_file = QLabel("")
        self.lbl_file.setObjectName("hint")
        fd.addRow(_("General (sólo para escuchar)"), self.s_general)
        fd.addRow(_("De este archivo (se guarda y se exporta)"), self.s_file)
        fd.addRow("", self.lbl_file)
        hint = QLabel(_("Positivo: el audio suena más tarde. Negativo: más temprano. Vale también al arrastrar y "
                        "al ir cuadro a cuadro."))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        fd.addRow(hint)
        lay.addWidget(gd)
        row = QHBoxLayout()
        row.addStretch()
        b = QPushButton(_("Cerrar"))
        b.clicked.connect(self.close)
        row.addWidget(b)
        lay.addLayout(row)
        for x in self.findChildren(QPushButton):
            x.setAutoDefault(False)          # 3.7: Enter en esta ventana no aprieta «Plano» ni «Apagar»
        self.c_simple.setChecked(self.eq["simple"])
        self._load()

    @staticmethod
    def _slider() -> QSlider:
        s = QSlider(Qt.Vertical)
        s.setRange(-DB_MAX, DB_MAX)
        s.setFixedHeight(120)
        s.setTickPosition(QSlider.TicksBothSides)
        s.setTickInterval(10)
        s.setFocusPolicy(Qt.ClickFocus)
        return s

    @staticmethod
    def _delay_spin() -> QSpinBox:
        s = QSpinBox()
        s.setRange(-DELAY_MAX, DELAY_MAX)
        s.setSingleStep(10)
        s.setSuffix(" ms")
        s.setKeyboardTracking(False)
        s.setMinimumWidth(110)
        return s

    # --- mostrar
    def _load(self):
        self._loading = True
        for s, v, g in zip(self.sliders, self.values, self.eq["bands"]):
            s.setValue(int(round(g)))
            v.setText(f"{g:+.0f}" if g else "0")
        self.pre_slider.setValue(int(round(self.eq["preamp"])))
        self.pre_val.setText(f"{self.eq['preamp']:+.0f}" if self.eq["preamp"] else "0")
        for i, (s, v) in enumerate(zip(self.simple_sliders, self.simple_values)):
            g = simple_value(self.eq, i)
            s.setValue(int(round(g)))
            v.setText(f"{g:+.0f}" if round(g) else "0")
        self.full.setVisible(not self.eq["simple"])
        self.simple.setVisible(self.eq["simple"])
        self.b_onoff.setText(_("Apagar") if self.eq["on"] else _("Prender"))
        self.lbl_state.setText(_("Prendido") if self.eq["on"] and not eq_flat(self.eq) else
                               _("Prendido (plano)") if self.eq["on"] else _("Apagado"))
        self._loading = False

    def set_file(self, name: str | None, ms: int):
        """El desfase del archivo de la ventana activa (sin ventana o sin video: desactivado)."""
        self._loading = True
        self.s_file.setEnabled(name is not None)
        self.s_file.setValue(clamp_delay(ms))
        self.lbl_file.setText(name or _("(no hay un video abierto)"))
        self._loading = False

    # --- cambios
    def _emit(self):
        self._load()
        self.eq_changed.emit(dict(self.eq, bands=list(self.eq["bands"])))

    def _band_moved(self, i, v):
        if self._loading:
            return
        if i is None:
            self.eq["preamp"] = float(v)
        else:
            self.eq["bands"][i] = float(v)
        self.eq["on"] = True                 # mover algo lo prende
        self._emit()

    def _simple_moved(self, c, v):
        if self._loading:
            return
        self.eq = set_simple(self.eq, c, v)
        self._emit()

    def _simple_toggled(self, on):
        if self._loading:
            return
        self.eq["simple"] = bool(on)
        self._emit()

    def _preset(self, idx):
        name = self.c_preset.itemData(idx)
        if not name:
            return
        self.eq["bands"] = [float(x) for x in PRESETS[name]]
        self.eq["on"] = True
        self.c_preset.setCurrentIndex(0)
        self._emit()

    def flat(self):
        self.eq["bands"] = [0.0] * len(BANDS)
        self.eq["preamp"] = 0.0
        self._emit()

    def toggle_on(self):
        self.eq["on"] = not self.eq["on"]
        self._emit()


# pruebas automáticas: en vez de mostrar la ventanita, contestar con esto: SOUND_HOOK(opciones) -> dict o None
SOUND_HOOK = None


def ask_export_sound(parent, volume: int, eq_on: bool, delay_ms: int, last: dict) -> dict | None:
    """Antes de exportar, si hay algo del sonido que se pueda llevar al video: casillas «Subir el volumen», «Con
    ecualizador» y «Con el desfase de este archivo». Devuelve {"volume", "eq", "delay"} (True/False cada uno) o None
    si se canceló. Si no hay nada para preguntar, {} sin mostrar nada."""
    offer = {}
    if volume > 100:
        offer["volume"] = tr("Subir el volumen ({v} %)", v=volume)
    if eq_on:
        offer["eq"] = _("Con ecualizador")
    if delay_ms:
        offer["delay"] = tr("Con el desfase de este archivo ({ms:+d} ms; el largo del video no cambia)", ms=delay_ms)
    if not offer:
        return {}
    defaults = {"volume": bool(last.get("volume", False)), "eq": bool(last.get("eq", False)),
                "delay": bool(last.get("delay", True))}
    if SOUND_HOOK is not None:
        r = SOUND_HOOK(dict(offer))
        return None if r is None else {k: bool(r.get(k, defaults[k])) for k in offer}
    dlg = QDialog(parent)
    dlg.setWindowTitle(_("Sonido al exportar"))
    lay = QVBoxLayout(dlg)
    t = QLabel(_("¿Qué ajustes del sonido van en el video exportado?"))
    t.setObjectName("dlgTitle")
    t.setWordWrap(True)
    lay.addWidget(t)
    boxes = {}
    for k, label in offer.items():
        cb = QCheckBox(label)
        cb.setChecked(defaults[k])
        lay.addWidget(cb)
        boxes[k] = cb
    row = QHBoxLayout()
    row.addStretch()
    bc = QPushButton(_("Cancelar"))
    bc.clicked.connect(dlg.reject)
    bo = QPushButton(_("Exportar"))
    bo.setDefault(True)
    bo.clicked.connect(dlg.accept)
    row.addWidget(bc)
    row.addWidget(bo)
    lay.addLayout(row)
    if dlg.exec() != QDialog.Accepted:
        return None
    return {k: cb.isChecked() for k, cb in boxes.items()}
