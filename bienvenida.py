"""Asistente de primera ejecución, recorrido práctico y lecciones sueltas (3.0 beta).

Se abre sólo la primera vez (sin estado.json) y se puede repetir desde Ayuda → Tutorial y configuración inicial.
Escribe únicamente preferencias que ya existen en Preferencias. Recibe el módulo principal (`fp`) para no importarlo
dos veces (el programa corre como __main__).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QEventLoop, QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication, QCursor, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

import idioma
from idioma import _, tr

# ---------------------------------------------------------------------------------------------------------------
# Los seis ajustes de la configuración rápida (todos son preferencias que ya existen)
# ---------------------------------------------------------------------------------------------------------------
SETTINGS = [
    ("window_frame", "Estilo de ventana",
     [(False, "Sin marco, controles ocultos"), (True, "Ventana normal de Windows")]),
    ("time_mode", "El tiempo se muestra como",
     [("tc", "Tiempo (1:04:05)"), ("cuadros", "Número de cuadro")]),
    ("play_on_open", "Al abrir un video",
     [(False, "Queda en pausa"), (True, "Arranca solo")]),
    ("scrub_audio", "Sonido al arrastrar la línea de tiempo",
     [(True, "Sí"), (False, "No")]),
    ("arrow_audio", "Sonido al ir cuadro a cuadro con ← →",
     [(False, "No"), (True, "Sí")]),
    ("show_icons", "Íconos de edición arriba",
     [(False, "Escondidos"), (True, "Visibles")]),
]
FACTORY = {"window_frame": False, "time_mode": "tc", "play_on_open": False, "scrub_audio": True,
           "arrow_audio": False, "show_icons": False}
PROFILES = [
    ("ver", "Ver y comparar videos", "Mirar uno o varios videos. Arranca solo al abrir.",
     {"play_on_open": True}),
    ("editar", "Editar y cortar", "Cortar y armar películas. Los íconos de edición quedan a la vista.",
     {"show_icons": True}),
    ("animacion", "Animación (revisar cuadro a cuadro)", "Número de cuadro, sonido con ← → y los íconos a la vista.",
     {"time_mode": "cuadros", "arrow_audio": True, "show_icons": True}),
    ("fabrica", "Que quede como viene", "Los valores de fábrica, sin cambiar nada.", {}),
]

# Atajos esenciales (id del atajo, texto). Se leen de los atajos ACTUALES, no están escritos fijos.
ESSENTIAL = [
    ("play___pausa", "Reproducir / pausar"), ("cuadro_anterior|cuadro_siguiente", "Cuadro a cuadro"),
    ("entrada", "Marcar entrada"), ("salida", "Marcar salida"), ("borrar", "Borrar lo marcado"),
    ("deshacer", "Deshacer"), ("girar_derecha", "Girar a la derecha"), ("modo_dibujo", "Dibujar sobre el cuadro"),
    ("zoom_mas", "Acercar (también la rueda)"), ("sin_zoom", "Sin zoom"), ("pantalla", "Pantalla completa"),
    ("abrir", "Abrir un video"),
]

STEP_NAMES = ["play", "scrub", "frames", "bars", "cut", "zoom", "export"]
# Lecciones sueltas de Ayuda → Tutorial y configuración inicial: (sid, texto, pasos)
LESSONS = [
    ("leccion_cortar", "Lección: Cortar", ["cut"]),
    ("leccion_zoom", "Lección: Zoom y mover", ["zoom"]),
    ("leccion_sumar", "Lección: Sumar videos e imágenes", ["sumar"]),
    ("leccion_loop", "Lección: Loop y velocidad", ["loop"]),
    ("leccion_dibujar", "Lección: Dibujar y notas", ["draw"]),
    ("leccion_ventanas", "Lección: Varias ventanas (Ctrl+Enter)", ["ventanas"]),
    ("leccion_girar", "Lección: Girar y espejar", ["girar"]),
    ("leccion_exportar", "Lección: Exportar", ["export"]),
]


def _keys(fp, sid: str) -> str:
    """Los atajos actuales de una acción (o de dos, separadas por |) como texto."""
    out = []
    for one in sid.split("|"):
        ks = fp.shortcut_keys(one)
        out.append(fp.key_text(ks[0]) if ks else "")
    out = [o for o in out if o]
    return " / ".join(out) if out else "—"


def option_label(key: str, value) -> str:
    for k, _t, opts in SETTINGS:
        if k == key:
            for v, label in opts:
                if v == value:
                    return _(label)
    return str(value)


# ---------------------------------------------------------------------------------------------------------------
# Clip de práctica
# ---------------------------------------------------------------------------------------------------------------
def make_practice(fp) -> str | None:
    """Genera (una vez) un clip de 10 s en la carpeta de preferencias: imagen que se mueve con un contador y un beep
    por segundo. Devuelve la ruta, o None si FFmpeg no pudo."""
    out = Path(fp.STORE.path.parent) / "practica.mp4" if fp.STORE else None
    if out is None:
        return None
    if out.is_file() and out.stat().st_size > 1000:
        return str(out)
    exe = fp.find_tool("ffmpeg")
    if not exe:
        return None
    cmd = [exe, "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=24:duration=10",
           "-f", "lavfi", "-i", "aevalsrc=0.4*sin(2*PI*880*t)*lt(mod(t\\,1)\\,0.12):s=44100:d=10",
           "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
           "-movflags", "+faststart", str(out)]
    try:
        subprocess.run(cmd, capture_output=True, timeout=60, creationflags=fp.NO_WINDOW, check=True)
    except (OSError, subprocess.SubprocessError):
        try:
            out.unlink()
        except OSError:
            pass
        return None
    return str(out) if out.is_file() else None


# ---------------------------------------------------------------------------------------------------------------
# Asistente
# ---------------------------------------------------------------------------------------------------------------
class Wizard(QDialog):
    tour_requested = Signal()

    PAGES = 4                       # idioma · uso · configuración · final (el recorrido va entre la 3 y la 4)

    def __init__(self, fp, repeat: bool = False, parent=None):
        super().__init__(parent)
        self.fp, self.repeat = fp, repeat
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setModal(False)
        self.index = 0
        self.profile: str | None = None
        self.vals = {k: fp.pref(k, FACTORY[k]) for k in FACTORY}
        self.open_prefs = False
        self.finished_how: str | None = None        # "hecho" | "saltado"
        self.tour_note = ""
        self._lang0 = idioma.LANG
        self.setMinimumWidth(620)
        self._root = QVBoxLayout(self)
        self.build()
        self._center()

    # --- ventana
    def _center(self):
        scr = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if scr is not None:
            g = scr.availableGeometry()
            self.adjustSize()
            self.move(g.center() - self.rect().center())

    def build(self):
        """(Re)arma todo el texto: se llama de nuevo al cambiar el idioma, sin perder lo elegido."""
        while self._root.count():
            it = self._root.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                self._clear(it.layout())
        self.setWindowTitle(tr("FiruPlayer {v}: configuración inicial", v=self.fp.APP_VERSION))
        self.step_lbl = QLabel(tr("Paso {n} de {t}", n=self._shown_step(), t=5))
        self.step_lbl.setObjectName("welcomeSub")
        self._root.addWidget(self.step_lbl)
        self.title = QLabel()
        self.title.setObjectName("welcomeTitle")
        self.title.setWordWrap(True)
        self._root.addWidget(self.title)
        self.body = QStackedWidget()
        for page in (self._page_idioma, self._page_uso, self._page_config, self._page_final):
            self.body.addWidget(page())
        self._root.addWidget(self.body, 1)
        row = QHBoxLayout()
        self.b_skip = QPushButton(_("Saltar"))
        self.b_back = QPushButton(_("Atrás"))
        self.b_next = QPushButton(_("Siguiente"))
        self.b_next.setDefault(True)
        self.b_skip.clicked.connect(self.skip)
        self.b_back.clicked.connect(lambda: self.go(self.index - 1))
        self.b_next.clicked.connect(self.next)
        row.addWidget(self.b_skip)
        row.addStretch(1)
        row.addWidget(self.b_back)
        row.addWidget(self.b_next)
        self._root.addLayout(row)
        self.go(self.index)

    def _clear(self, lay):
        while lay.count():
            it = lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    def _shown_step(self) -> int:
        return self.index + 1 if self.index < 3 else 5

    def go(self, i: int):
        self.index = max(0, min(self.PAGES - 1, i))
        self.body.setCurrentIndex(self.index)
        titles = [_("Bienvenido a FiruPlayer"), _("¿Para qué lo vas a usar?"), _("Configuración rápida"),
                  _("Listo: atajos y dónde cambiar todo")]
        self.title.setText(titles[self.index])
        self.step_lbl.setText(tr("Paso {n} de {t}", n=self._shown_step(), t=5))
        self.b_back.setEnabled(self.index > 0)
        self.b_next.setText(_("Empezar") if self.index == 3 else _("Siguiente"))
        self.b_skip.setVisible(self.index < 3)

    # --- pantallas
    def _page_idioma(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        t = QLabel(_("FiruPlayer es un reproductor y editor de videos simple: mirás, cortás, sumás videos, dibujás "
                     "correcciones y exportás, todo en tu PC."))
        t.setWordWrap(True)
        lay.addWidget(t)
        lay.addWidget(QLabel(_("Idioma / Language")))
        row = QHBoxLayout()
        self.lang_group = QButtonGroup(self)
        self.lang_btns = {}
        for code, name in (("es", "Español"), ("en", "English")):
            b = QPushButton(name)
            b.setCheckable(True)
            b.setMinimumHeight(48)
            b.setChecked(idioma.LANG == code)
            self.lang_group.addButton(b)
            b.clicked.connect(lambda _c=False, c=code: self.set_lang(c))
            self.lang_btns[code] = b
            row.addWidget(b)
        lay.addLayout(row)
        lay.addStretch(1)
        return w

    def set_lang(self, code: str):
        if self.fp.STORE:
            self.fp.STORE.data["language"] = code
            self.fp.STORE.save()
        idioma.set_language(code)
        self.build()                    # retraduce todo sin perder lo elegido
        self.go(self.index)

    def _page_uso(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        t = QLabel(_("Elegí una opción: sólo prepara la pantalla siguiente, después podés cambiar lo que quieras."))
        t.setWordWrap(True)
        lay.addWidget(t)
        self.uso_group = QButtonGroup(self)
        self.uso_btns = {}
        for pid, name, desc, _o in PROFILES:
            b = QPushButton()
            b.setCheckable(True)
            b.setMinimumHeight(56)
            b.setText(("✓ " if self.profile == pid else "") + _(name) + "\n" + _(desc))
            b.setChecked(self.profile == pid)
            b.setStyleSheet("text-align: left; padding: 6px 12px;")
            self.uso_group.addButton(b)
            b.clicked.connect(lambda _c=False, p=pid: self.pick_profile(p))
            self.uso_btns[pid] = b
            lay.addWidget(b)
        lay.addStretch(1)
        return w

    def pick_profile(self, pid: str):
        """Rellena la pantalla 3 con los valores de esa tarjeta. No guarda nada todavía."""
        self.profile = pid
        over = next(o for p, _n, _d, o in PROFILES if p == pid)
        self.vals = {**FACTORY, **over}
        for p, name, desc, _o in PROFILES:
            self.uso_btns[p].setText(("✓ " if p == pid else "") + _(name) + "\n" + _(desc))
        self._refresh_config()

    def _page_config(self) -> QWidget:
        w = QWidget()
        lay = QGridLayout(w)
        self.cfg_btns: dict[tuple, QPushButton] = {}
        for r, (key, label, opts) in enumerate(SETTINGS):
            lay.addWidget(QLabel(_(label)), r, 0)
            grp = QButtonGroup(w)
            for c, (val, text) in enumerate(opts):
                b = QPushButton()
                b.setCheckable(True)
                b.setMinimumHeight(40)
                b.setStyleSheet("text-align: left; padding: 4px 10px;")
                b.clicked.connect(lambda _c=False, k=key, v=val: self.set_value(k, v))
                grp.addButton(b)
                lay.addWidget(b, r, c + 1)
                self.cfg_btns[(key, val)] = b
        lay.setColumnStretch(1, 1)
        lay.setColumnStretch(2, 1)
        self._refresh_config()
        return w

    def _refresh_config(self):
        if not hasattr(self, "cfg_btns"):
            return
        for key, _l, opts in SETTINGS:
            for val, text in opts:
                b = self.cfg_btns[(key, val)]
                on = self.vals.get(key) == val
                b.setChecked(on)
                b.setText(("✓ " if on else "") + _(text))

    def set_value(self, key: str, val):
        self.vals[key] = val
        self._refresh_config()

    def _page_final(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        if self.tour_note:
            n = QLabel(self.tour_note)
            n.setWordWrap(True)
            lay.addWidget(n)
        grid = QGridLayout()
        for i, (sid, text) in enumerate(ESSENTIAL):
            grid.addWidget(QLabel(_(text)), i // 2, (i % 2) * 2)
            k = QLabel(_keys(self.fp, sid))
            k.setStyleSheet("border: 1px solid gray; border-radius: 4px; padding: 1px 6px; font-weight: bold;")
            k.setProperty("sid", sid)
            grid.addWidget(k, i // 2, (i % 2) * 2 + 1, Qt.AlignLeft)
        lay.addLayout(grid)
        b = QPushButton(_("Ver y cambiar todos los atajos"))
        b.clicked.connect(self._want_shortcuts)
        lay.addWidget(b, 0, Qt.AlignLeft)
        lay.addSpacing(6)
        self.sum_lbl = QLabel()
        self.sum_lbl.setWordWrap(True)
        self.sum_lbl.setText(self.summary_text())
        lay.addWidget(self.sum_lbl)
        t = QLabel(_("Todo esto se cambia en Preferencias. Podés repetir este recorrido en Ayuda → Tutorial y "
                     "configuración inicial."))
        t.setWordWrap(True)
        lay.addWidget(t)
        if sys.platform == "win32":
            d = QPushButton(_("Usar FiruPlayer para abrir mis videos"))
            d.setToolTip(_("Abre la configuración de aplicaciones predeterminadas de Windows."))
            d.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("ms-settings:defaultapps")))
            lay.addWidget(d, 0, Qt.AlignLeft)
        lay.addStretch(1)
        return w

    def summary_text(self) -> str:
        return "\n".join(f"• {_(label)}: {option_label(key, self.vals.get(key))}" for key, label, _o in SETTINGS)

    def _want_shortcuts(self):
        self.open_prefs = True

    # --- navegación
    def next(self):
        if self.index == 2:
            self.apply()
            if self.start_tour():
                return
            self.go(3)
            return
        if self.index == 3:
            self.finish("hecho")
            return
        self.go(self.index + 1)

    def apply(self):
        """Guarda los seis ajustes en sus claves (no toca los atajos)."""
        st = self.fp.STORE
        if not st:
            return
        for k in FACTORY:
            st.data[k] = self.vals[k]
        st.save()
        for w in list(self.fp.WINDOWS):
            w.apply_prefs()

    def start_tour(self) -> bool:
        clip = make_practice(self.fp)
        if not clip:
            self.tour_note = _("No pude preparar el video de práctica, así que salteé el recorrido. Lo podés "
                               "repetir en Ayuda → Tutorial y configuración inicial.")
            self.build()
            return False
        self.tour_note = ""
        self.tour_requested.emit()
        return True

    def after_tour(self):
        self.index = 3
        self.build()
        self.show()
        self.raise_()
        self.activateWindow()

    def skip(self):
        self.finish("saltado")

    def finish(self, how: str):
        if self.finished_how:
            return
        self.finished_how = how
        st = self.fp.STORE
        if st and not self.repeat:
            st.data["onboarding"] = {"hecho": True, "aviso": True}
            st.save()
        if self.repeat and idioma.LANG != self._lang0:
            idioma.set_language(self._lang0)      # el idioma nuevo vale al volver a abrir (como en Preferencias)
        self.accept()

    def reject(self):
        self.finish("saltado")

    def closeEvent(self, e):
        if not self.finished_how:
            self.finish("saltado")
        super().closeEvent(e)


# ---------------------------------------------------------------------------------------------------------------
# Recorrido práctico: tarjeta flotante que deja pasar los clics
# ---------------------------------------------------------------------------------------------------------------
def step_texts(fp) -> dict:
    return {
        "play": (_("Reproducir y pausar"), tr("Hacé clic en el video o apretá {k} para reproducir y pausar.",
                                              k=_keys(fp, "play___pausa"))),
        "scrub": (_("Línea de tiempo"), _("Arrastrá la barra de abajo con el mouse y escuchá cómo suena el audio.")),
        "frames": (_("Cuadro a cuadro"), tr("Con el video en pausa, apretá {k} para ir de a un cuadro.",
                                            k=_keys(fp, "cuadro_anterior|cuadro_siguiente"))),
        "bars": (_("Barras"), tr("Las barras aparecen al mover el mouse. Apretá Alt para dejarlas fijas y {k} para "
                                 "mostrar los íconos de arriba.", k=_keys(fp, "iconos"))),
        "cut": (_("Cortar"), tr("Marcá una parte con {i} (entrada) y {o} (salida), borrala con {d} y volvé con {u}. "
                                "No toca tu archivo.", i=_keys(fp, "entrada"), o=_keys(fp, "salida"),
                                d=_keys(fp, "borrar"), u=_keys(fp, "deshacer"))),
        "zoom": (_("Zoom"), tr("Girá la rueda del mouse sobre el video para acercar, arrastrá para mover y {k} "
                               "para volver.", k=_keys(fp, "sin_zoom"))),
        "export": (_("Exportar"), _("Abrí el botón «Exportar» de arriba para ver los formatos. No exporta nada.")),
        "sumar": (_("Sumar videos e imágenes"), _("Arrastrá más videos o imágenes sobre la ventana: se suman uno "
                                                  "detrás del otro en la misma línea de tiempo.")),
        "loop": (_("Loop y velocidad"), tr("Apretá {l} para repetir el video sin parar. {m} y {r} cambian la "
                                           "velocidad.", l=_keys(fp, "loop"), m=_keys(fp, "mas_lento"),
                                           r=_keys(fp, "mas_rapido"))),
        "draw": (_("Dibujar y notas"), tr("Apretá {k} para dibujar sobre el cuadro y {n} para ver las notas.",
                                          k=_keys(fp, "modo_dibujo"), n=_keys(fp, "panel_notas"))),
        "ventanas": (_("Varias ventanas"), tr("Podés abrir varios videos, cada uno en su ventana. {k} los "
                                              "reproduce todos a la vez.", k=_keys(fp, "todas"))),
        "girar": (_("Girar y espejar"), tr("Probá {r} para girar a la derecha y {h} para espejar. Está en Edición → "
                                           "Girar, espejar y recortar.", r=_keys(fp, "girar_derecha"),
                                           h=_keys(fp, "espejo_horizontal"))),
    }


class Tour(QObject):
    finished = Signal(bool)         # True = lo completó, False = lo saltó

    def __init__(self, fp, steps: list[str], clip: str, parent=None):
        super().__init__(parent)
        self.fp, self.steps, self.clip = fp, list(steps), clip
        self.i = -1
        self.st: dict = {}
        self.win = None
        self.done = False
        self.card = None
        self.timer = QTimer(self, interval=120, timeout=self.poll)

    # --- vida
    def start(self):
        fp = self.fp
        if fp.STORE:
            fp.STORE.volatile.add(os.path.normcase(os.path.abspath(self.clip)))
        self.win = fp.new_window()
        self.win.resize(960, 600)
        self.win.load_path(self.clip)
        self._build_card()
        QShortcut(QKeySequence("F2"), self.win, activated=self.advance)
        QShortcut(QKeySequence("Shift+F2"), self.win, activated=self.stop)
        self.advance()
        self.timer.start()

    def _build_card(self):
        c = QFrame(self.win)
        c.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        c.setAttribute(Qt.WA_ShowWithoutActivating)
        c.setFrameShape(QFrame.StyledPanel)
        c.setAutoFillBackground(True)
        c.setFixedWidth(300)
        lay = QVBoxLayout(c)
        self.l_step = QLabel()
        self.l_step.setObjectName("welcomeSub")
        self.l_title = QLabel()
        self.l_title.setStyleSheet("font-weight: bold; font-size: 15px;")
        self.l_text = QLabel()
        self.l_text.setWordWrap(True)
        for lb in (self.l_step, self.l_title, self.l_text):
            lb.setAttribute(Qt.WA_TransparentForMouseEvents)       # los clics pasan a la ventana
            lay.addWidget(lb)
        row = QHBoxLayout()
        self.b_skip = QPushButton(_("Saltar recorrido") + " (Shift+F2)")
        self.b_next = QPushButton(_("Siguiente") + " (F2)")
        for b in (self.b_skip, self.b_next):
            b.setFocusPolicy(Qt.NoFocus)
        self.b_skip.clicked.connect(self.stop)
        self.b_next.clicked.connect(self.advance)
        row.addWidget(self.b_skip)
        row.addWidget(self.b_next)
        lay.addLayout(row)
        self.card = c
        c.show()
        self._place()

    def _place(self):
        if not self.card or not self.win:
            return
        g = self.win.frameGeometry()
        self.card.move(g.right() - self.card.width() - 16, g.top() + 70)

    # --- pasos
    def current(self) -> str | None:
        return self.steps[self.i] if 0 <= self.i < len(self.steps) else None

    def advance(self):
        if self.done:
            return
        self.i += 1
        if self.i >= len(self.steps):
            self._end(True)
            return
        name = self.steps[self.i]
        self.st = {}
        self._init_step(name)
        title, text = step_texts(self.fp)[name]
        self.l_step.setText(tr("Paso {n} de {t}", n=self.i + 1, t=len(self.steps)))
        self.l_title.setText(title)
        self.l_text.setText(text)
        self.b_next.setText((_("Terminar") if self.i == len(self.steps) - 1 else _("Siguiente")) + " (F2)")
        self.card.adjustSize()
        self._place()

    def _init_step(self, name: str):
        w, st = self.win, self.st
        if name == "play":
            st["p"] = w.player.pause
        elif name == "scrub":
            st["done"] = False
            w.timeline.scrub_ended.connect(lambda: st.__setitem__("done", True))
        elif name == "frames":
            st["seen"] = set()
        elif name == "bars":
            st["pin"] = w._pinned
        elif name == "cut":
            st["d0"], st["phase"] = w.doc.duration, 0
        elif name == "export":
            st["done"] = False
            w.b_export.menu().aboutToShow.connect(lambda: st.__setitem__("done", True))
        elif name == "loop":
            st["l"] = w.loop_on

    def check(self, name: str) -> bool:
        w, st = self.win, self.st
        try:
            if name == "play":
                return w.player.pause != st["p"]
            if name in ("scrub", "export"):
                return bool(st["done"])
            if name == "frames":
                if w.player.pause:
                    st["seen"].add(w.doc.global_frame(w.position()))
                return len(st["seen"]) >= 3
            if name == "bars":
                return w._pinned != st["pin"]
            if name == "cut":
                d = w.doc.duration
                if st["phase"] == 0 and d < st["d0"] - 0.05:
                    st["phase"] = 1
                elif st["phase"] == 1 and abs(d - st["d0"]) < 0.02:
                    return True
                return False
            if name == "zoom":
                return w.video.zoom > 0
            if name == "loop":
                return w.loop_on != st["l"]
            if name == "draw":
                return bool(getattr(w, "draw_mode", False))
            if name == "girar":
                return w.doc.has_transforms()
        except (AttributeError, RuntimeError, TypeError):
            return False
        return False                   # «sumar» y «ventanas» avanzan con Siguiente

    def poll(self):
        if self.done or not self.win:
            return
        if not self.win.isVisible():       # cerraron la ventana de práctica: es lo mismo que saltar
            self._end(False)
            return
        self._place()
        name = self.current()
        if name and not self.st.get("_adv") and self.check(name):
            self.st["_adv"] = True
            QTimer.singleShot(500, self.advance)          # un instante para que se vea que lo hizo

    def stop(self):
        self._end(False)

    def _end(self, ok: bool):
        if self.done:
            return
        self.done = True
        self.timer.stop()
        self.finished.emit(ok)
        self.close_window()

    def close_window(self):
        """Cierra la ventana de práctica sin preguntar nada (no es un archivo del usuario)."""
        if self.card:
            self.card.close()
            self.card = None
        w, self.win = self.win, None
        if w is not None:
            w.doc.modified = False
            w.doc.drawings_dirty = False
            if getattr(w, "draw_mode", False):
                w.set_draw_mode(False)
            w.close()
        if self.fp.STORE:
            self.fp.STORE.volatile.discard(os.path.normcase(os.path.abspath(self.clip)))


# ---------------------------------------------------------------------------------------------------------------
# Puntos de entrada
# ---------------------------------------------------------------------------------------------------------------
def run_wizard(fp, repeat: bool = False) -> Wizard:
    """Muestra el asistente completo y espera a que termine (con el recorrido en el medio)."""
    fp.WIZARD_ACTIVE = True
    dlg = Wizard(fp, repeat)
    loop = QEventLoop()

    def tour():
        t = Tour(fp, STEP_NAMES, make_practice(fp))
        dlg._tour = t
        t.finished.connect(lambda ok: dlg.after_tour())
        dlg.hide()
        t.start()

    dlg.tour_requested.connect(tour)
    dlg.finished.connect(loop.quit)
    dlg.show()
    dlg.raise_()
    try:
        loop.exec()
    finally:
        fp.WIZARD_ACTIVE = False
    return dlg


def run_lesson(fp, steps: list[str]) -> Tour | None:
    clip = make_practice(fp)
    if not clip:
        return None
    t = Tour(fp, steps, clip)
    fp._lessons = [x for x in getattr(fp, "_lessons", []) if not x.done] + [t]
    t.start()
    return t
