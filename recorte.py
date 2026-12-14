"""Recortar los bordes (3.6): Edición → Girar y espejar → Recortar bordes…

Cuatro números (píxeles de cada lado), dos candaditos (arriba con abajo, izquierda con derecha: cerrados, cambiar uno
copia el valor al otro, como «sincronizar» en VLC), botones de proporción y vista en vivo en el video. Vale para toda
la película y se guarda como el giro. Las cuentas están en edicion.py (crop_values, crop_for_ratio, Doc.change_crop).
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QToolButton,
                               QVBoxLayout)

from edicion import crop_for_ratio, crop_values
from idioma import _, tr

RATIOS = ((1, 1), (4, 5), (9, 16), (16, 9))
LOCK, UNLOCK = "🔒", "🔓"


class CropDialog(QDialog):
    preview = Signal(object)              # (izq, der, arriba, abajo) o None: para ver en vivo

    def __init__(self, W: int, H: int, crop=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Recortar bordes"))
        self.W, self.H = int(W), int(H)
        self._loading = False
        lay = QVBoxLayout(self)
        t = QLabel(tr("La película mide {w} × {h}. ¿Cuántos píxeles saco de cada lado?", w=self.W, h=self.H))
        t.setWordWrap(True)
        lay.addWidget(t)
        g = QGridLayout()
        self.s = {}
        for k in ("izq", "der", "arriba", "abajo"):
            sp = QSpinBox()
            sp.setRange(0, max(0, (self.W if k in ("izq", "der") else self.H) - 16))
            sp.setSingleStep(2)
            sp.setSuffix(" px")
            sp.setKeyboardTracking(False)
            sp.setMinimumWidth(100)
            sp.valueChanged.connect(lambda v, k=k: self._changed(k, v))
            self.s[k] = sp
        self.lock_v = self._lock(_("Arriba y abajo iguales"))
        self.lock_h = self._lock(_("Izquierda y derecha iguales"))
        g.addWidget(QLabel(_("Arriba")), 0, 1, Qt.AlignHCenter)
        g.addWidget(self.s["arriba"], 1, 1)
        g.addWidget(self.lock_v, 2, 1, Qt.AlignHCenter)
        g.addWidget(QLabel(_("Izquierda")), 2, 0)
        g.addWidget(self.s["izq"], 3, 0)
        g.addWidget(self.lock_h, 3, 1, Qt.AlignHCenter)
        g.addWidget(QLabel(_("Derecha")), 2, 2)
        g.addWidget(self.s["der"], 3, 2)
        g.addWidget(self.s["abajo"], 4, 1)
        g.addWidget(QLabel(_("Abajo")), 5, 1, Qt.AlignHCenter)
        lay.addLayout(g)
        row = QHBoxLayout()
        row.addWidget(QLabel(_("Proporción:")))
        self.ratio_buttons = []
        for rw, rh in RATIOS:
            b = QPushButton(f"{rw}:{rh}")
            b.setToolTip(_("Recorta lo justo, centrado, para que quede con esa proporción."))
            b.clicked.connect(lambda _=False, r=(rw, rh): self.set_ratio(*r))
            row.addWidget(b)
            self.ratio_buttons.append(b)
        b0 = QPushButton(_("Sin recorte"))
        b0.clicked.connect(lambda: self.set_crop(None))
        row.addWidget(b0)
        row.addStretch()
        lay.addLayout(row)
        self.lbl = QLabel("")
        self.lbl.setObjectName("hint")
        lay.addWidget(self.lbl)
        hint = QLabel(_("Vale para toda la película y se ve en vivo. Los dibujos quedan pegados a la imagen."))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        bt = QHBoxLayout()
        bt.addStretch()
        c = QPushButton(_("Cancelar"))
        c.clicked.connect(self.reject)
        ok = QPushButton(_("Recortar"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        bt.addWidget(c)
        bt.addWidget(ok)
        lay.addLayout(bt)
        self.set_crop(crop, emit=False)
        self.lock_v.setChecked(bool(crop) and crop[2] == crop[3])
        self.lock_h.setChecked(bool(crop) and crop[0] == crop[1])

    @staticmethod
    def _lock(tip: str) -> QToolButton:
        b = QToolButton()
        b.setCheckable(True)
        b.setText(UNLOCK)
        b.setToolTip(tip)
        b.toggled.connect(lambda on, b=b: b.setText(LOCK if on else UNLOCK))
        return b

    def value(self):
        v = self.s
        return crop_values(self.W, self.H, v["izq"].value(), v["der"].value(), v["arriba"].value(),
                           v["abajo"].value())

    def set_crop(self, crop, emit: bool = True):
        l, r, t, b = crop or (0, 0, 0, 0)
        self._loading = True
        for k, x in zip(("izq", "der", "arriba", "abajo"), (l, r, t, b)):
            self.s[k].setValue(int(x))
        self._loading = False
        self._show(emit)

    def set_ratio(self, rw: int, rh: int):
        c = crop_for_ratio(self.W, self.H, rw, rh)
        self.lock_h.setChecked(c[0] == c[1])
        self.lock_v.setChecked(c[2] == c[3])
        self.set_crop(c)

    def _changed(self, k: str, v: int):
        if self._loading:
            return
        if v % 2:                            # (FFmpeg necesita medidas pares)
            v -= 1
            self._loading = True
            self.s[k].setValue(v)
            self._loading = False
        pair = {"izq": "der", "der": "izq", "arriba": "abajo", "abajo": "arriba"}[k]
        lock = self.lock_h if k in ("izq", "der") else self.lock_v
        if lock.isChecked() and self.s[pair].value() != v:          # candado cerrado: el otro lado se copia
            self._loading = True
            self.s[pair].setValue(v)
            self._loading = False
        self._show(True)

    def _show(self, emit: bool):
        c = self.value()
        l, r, t, b = c or (0, 0, 0, 0)
        self.lbl.setText(tr("Queda de {w} × {h}", w=self.W - l - r, h=self.H - t - b))
        if emit:
            self.preview.emit(c)
