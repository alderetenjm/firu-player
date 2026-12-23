"""Recortar los bordes (3.6): Edición → Girar, espejar y recortar → Recortar bordes…

Cuatro números (píxeles de cada lado), dos candaditos (arriba con abajo, izquierda con derecha: cerrados, cambiar uno
copia el valor al otro, como «sincronizar» en VLC), botones de proporción y vista en vivo en el video (3.7: el video no
cambia de tamaño y lo que se saca se ve oscurecido). Vale para toda la película y se guarda como el giro. Las cuentas están en edicion.py (crop_values, crop_for_ratio, Doc.change_crop).
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QToolButton,
                               QVBoxLayout)

import idioma
from edicion import CROP_MIN, crop_for_ratio, crop_values
from idioma import _, tr

RATIOS = ((1, 1), (4, 5), (9, 16), (16, 9))
LOCK, UNLOCK = "🔒", "🔓"
PAIR = {"izq": "der", "der": "izq", "arriba": "abajo", "abajo": "arriba"}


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
        self.max_lbl = {}
        cells = {}
        for k in PAIR:
            sp = QSpinBox()
            sp.setRange(0, 9999)             # 3.7: se escriben hasta 4 cifras; si se pasa, _changed lo baja al máximo
            sp.setSingleStep(2)
            sp.setSuffix(" px")
            sp.setKeyboardTracking(False)
            sp.setMinimumWidth(100)
            sp.valueChanged.connect(lambda v, k=k: self._changed(k, v))
            self.s[k] = sp
            m = QLabel(" ")                  # «máx. 466 px», sólo cuando se escribió de más
            m.setObjectName("hint")
            m.setAlignment(Qt.AlignHCenter)
            self.max_lbl[k] = m
            cells[k] = QVBoxLayout()
            cells[k].setSpacing(0)
            cells[k].addWidget(sp)
            cells[k].addWidget(m)
        self.lock_v = self._lock("↕", _("Arriba y abajo iguales"))
        self.lock_h = self._lock("↔", _("Izquierda y derecha iguales"))
        g.addWidget(QLabel(_("Arriba")), 0, 1, Qt.AlignHCenter)
        g.addLayout(cells["arriba"], 1, 1)
        g.addWidget(self.lock_v, 2, 1, Qt.AlignHCenter)
        g.addWidget(QLabel(_("Izquierda")), 2, 0)
        g.addLayout(cells["izq"], 3, 0)
        g.addWidget(self.lock_h, 3, 1, Qt.AlignHCenter)
        g.addWidget(QLabel(_("Derecha")), 2, 2)
        g.addLayout(cells["der"], 3, 2)
        g.addLayout(cells["abajo"], 4, 1)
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
        hint = QLabel(_("Lo que se saca se ve oscurecido hasta que confirmes. Vale para toda la película y los dibujos "
                        "quedan pegados a la imagen."))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        bt = QHBoxLayout()
        bt.addStretch()
        c = QPushButton(_("Cancelar"))
        c.clicked.connect(self.reject)
        # (sin _(): en inglés «Recortar» es «Trim», lo de recortar el largo; acá se recortan los bordes)
        ok = QPushButton("Crop" if idioma.LANG == "en" else "Recortar")
        self.b_ok = ok
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        bt.addWidget(c)
        bt.addWidget(ok)
        lay.addLayout(bt)
        self.set_crop(crop, emit=False)
        self.lock_v.setChecked(bool(crop) and crop[2] == crop[3])
        self.lock_h.setChecked(bool(crop) and crop[0] == crop[1])

    @staticmethod
    def _lock(arrow: str, tip: str) -> QToolButton:
        b = QToolButton()
        b.setCheckable(True)
        b.setText(f"{arrow} {UNLOCK}")       # 3.7: la flecha dice qué lados junta
        b.setToolTip(tip)
        b.toggled.connect(lambda on, b=b: b.setText(f"{arrow} {LOCK if on else UNLOCK}"))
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
            self.max_lbl[k].setText(" ")
        self._loading = False
        self._show(emit)

    def set_ratio(self, rw: int, rh: int):
        c = crop_for_ratio(self.W, self.H, rw, rh)
        self.lock_h.setChecked(c[0] == c[1])
        self.lock_v.setChecked(c[2] == c[3])
        self.set_crop(c)

    def side_max(self, k: str) -> int:
        """Lo máximo que se puede sacar de ese lado (par), con lo que ya saca el de enfrente."""
        room = max(0, (self.W if k in ("izq", "der") else self.H) - CROP_MIN)
        lock = self.lock_h if k in ("izq", "der") else self.lock_v
        room = room // 2 if lock.isChecked() else room - self.s[PAIR[k]].value()
        return max(0, room) // 2 * 2

    def _changed(self, k: str, v: int):
        if self._loading:
            return
        top = self.side_max(k)
        self.max_lbl[k].setText(tr("máx. {n} px", n=top) if v > top else " ")
        ok = min(v, top) // 2 * 2            # (FFmpeg necesita medidas pares)
        if ok != v:
            v = ok
            self._loading = True
            self.s[k].setValue(v)
            self._loading = False
        pair = PAIR[k]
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
