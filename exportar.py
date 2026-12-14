"""Exportar en segundo plano (3.6).

- ExportQueue (EXPORTS): las exportaciones hacen fila y corren de a una. FFmpeg es un proceso aparte, leído desde un
  hilo; lo demás pasa en el hilo de Qt (señales).
- ExportProgress: la ventanita de progreso, que ya no bloquea. Su X (o Esc) pregunta si seguir en segundo plano o
  cancelar.
- DogRunner: la barrita naranja con el perrito que persigue el triángulo de play (unas 10 imágenes por segundo, sólo
  mientras exporta). Va en la ventanita de progreso y abajo de cada ventana que está exportando.
- El ícono junto al reloj aparece cuando no queda ninguna ventana a la vista y todavía hay exportaciones.

La ventana (firuplayer.py) pone las preguntas con ASK y se entera de los cambios con EXPORTS.changed.
"""
from __future__ import annotations

import os
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QMessageBox, QProgressBar, QProgressDialog, QPushButton,
                               QSystemTrayIcon)

from diagnostico import trace
from edicion import NO_WINDOW
from idioma import _, tr

APP_NAME = "FiruPlayer"
ORANGE = QColor("#f28c1b")
HERE = Path(__file__).resolve().parent

# las pone firuplayer.py: ASK(parent, texto, opciones, **kw) -> clave elegida o None (Volver)
ASK = None
ICON_PATH: Path | None = None
ON_ALL_DONE = None                         # terminó todo y no queda ninguna ventana a la vista: cerrar el programa


def _dog_pixmap() -> QPixmap | None:
    for d in (HERE, Path(os.environ.get("FIRU_APP_DIR", HERE))):
        p = d / "perro.png"
        if p.exists():
            pm = QPixmap(str(p))
            if not pm.isNull():
                return pm
    return None


class DogRunner(QProgressBar):
    """La barra de progreso con el perrito. Es una QProgressBar (así la usa QProgressDialog) pintada a mano."""
    FPS_MS = 100                     # ~10 imágenes por segundo

    def __init__(self, parent=None, height: int = 40):
        super().__init__(parent)
        self.setRange(0, 1000)
        self.setValue(0)
        self.setTextVisible(False)
        self.setFixedHeight(height)
        self.frame = 0
        self.timer = QTimer(self, interval=self.FPS_MS, timeout=self._tick)
        self._dog = _dog_pixmap()
        self._scaled = None

    def set_running(self, on: bool):
        """El timer corre sólo mientras exporta (y el widget se ve)."""
        if on and not self.timer.isActive():
            self.timer.start()
        elif not on and self.timer.isActive():
            self.timer.stop()

    def showEvent(self, e):
        super().showEvent(e)
        if EXPORTS.running is not None:
            self.set_running(True)

    def hideEvent(self, e):
        super().hideEvent(e)
        self.set_running(False)

    def _tick(self):
        self.frame += 1
        if EXPORTS.running is None:
            self.set_running(False)
        self.update()

    def fraction(self) -> float:
        span = max(1, self.maximum() - self.minimum())
        return max(0.0, min(1.0, (self.value() - self.minimum()) / span))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        bar_h = 3 if h < 30 else 5
        y_bar = h - bar_h - 1
        dog_h = max(8, h - bar_h - 4)
        tri = max(5.0, dog_h * 0.45)
        # el lugar para que el perrito entre entero al principio
        dog_w = dog_h
        if self._dog is not None:
            if self._scaled is None or self._scaled.height() != dog_h:
                self._scaled = self._dog.scaledToHeight(dog_h, Qt.SmoothTransformation)
            dog_w = self._scaled.width()
        left = dog_w + tri + 4
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(128, 128, 128, 90))
        p.drawRoundedRect(QRectF(0, y_bar, w, bar_h), bar_h / 2, bar_h / 2)
        x = self.fraction() * w
        p.setBrush(ORANGE)
        if x > 0:
            p.drawRoundedRect(QRectF(0, y_bar, x, bar_h), bar_h / 2, bar_h / 2)
        tip = max(left, x)
        hop = -2 if self.frame % 2 else 0                # el saltito de 2 cuadros
        # el triángulo de play, blanco con borde naranja, en la punta
        cy = y_bar - 2 - tri / 2 + hop / 2
        path = QPainterPath()
        path.moveTo(tip - tri * 0.85, cy - tri / 2)
        path.lineTo(tip, cy)
        path.lineTo(tip - tri * 0.85, cy + tri / 2)
        path.closeSubpath()
        p.setPen(QPen(ORANGE, 1.5))
        p.setBrush(QColor("white"))
        p.drawPath(path)
        # el perrito, detrás del triángulo
        dx = tip - tri - 2 - dog_w
        dy = y_bar - 1 - dog_h + hop
        if self._scaled is not None:
            p.drawPixmap(int(dx), int(dy), self._scaled)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(ORANGE)
            p.drawEllipse(QRectF(dx, dy, dog_w, dog_h))
        p.end()


@dataclass
class ExportJob:
    window: object
    ffmpeg: str
    args: list
    duration: float
    out: str
    on_success: object = None
    success_message: bool = True
    on_fail: object = None
    proc: object = None
    canceled: bool = False
    finished: bool = False
    fraction: float = 0.0
    t0: float = 0.0
    rest: float | None = None
    dlg: object = None
    modal: bool = False                 # guardar (.mkv, sobrescribir): no va a la fila y bloquea su ventana
    err: list = field(default_factory=list)

    @property
    def name(self) -> str:
        return Path(self.out).name


class _Signals(QObject):
    progress = Signal(object, float)        # job, segundos exportados
    done = Signal(object, int, str)         # job, código de salida, últimas líneas de error


def _visible(w) -> bool:
    try:
        return bool(w is not None and w.isVisible())
    except RuntimeError:
        return False


def _msg_parent(w):
    return w if _visible(w) else None


class ExportQueue(QObject):
    changed = Signal()
    finished = Signal(object, bool)         # job, salió bien

    def __init__(self):
        super().__init__()
        self.running: ExportJob | None = None
        self.waiting: list[ExportJob] = []
        self.saving: list[ExportJob] = []   # guardados: corren aparte, sin esperar la fila
        self.background = False             # la ventanita se mandó a segundo plano: las que siguen, también
        self._sig = None
        self._tray = None

    # --- consultas ---
    def busy(self) -> bool:
        return self.running is not None or bool(self.waiting)

    def jobs_of(self, window) -> list[ExportJob]:
        return [j for j in ([self.running] if self.running else []) + self.waiting + self.saving
                if j.window is window]

    def active_of(self, window) -> ExportJob | None:
        """La exportación que corre ahora para esa ventana (un guardado o la de la fila), o None."""
        for j in self.saving:
            if j.window is window:
                return j
        j = self.running
        return j if j is not None and j.window is window else None

    def busy_all(self) -> bool:
        return self.busy() or bool(self.saving)

    def status(self, window=None) -> str:
        """«Exportando 42 %» (más «(1 en fila)» si hay otras esperando). '' si no exporta nada de esa ventana."""
        sv = self.active_of(window) if window is not None else None
        if sv is not None and sv.modal:
            return tr("Guardando {p} %", p=int(sv.fraction * 100))
        j = self.running
        if j is None or (window is not None and j.window is not window and not self.jobs_of(window)):
            return ""
        if window is not None and j.window is not window:
            return tr("En fila para exportar ({n})", n=len(self.jobs_of(window)))
        txt = tr("Exportando {p} %", p=int(j.fraction * 100))
        if self.waiting:
            txt += " " + tr("({n} en fila)", n=len(self.waiting))
        return txt

    # --- fila ---
    def add(self, job: ExportJob):
        if self._sig is None:
            self._sig = _Signals()
            self._sig.progress.connect(self._on_progress, Qt.QueuedConnection)
            self._sig.done.connect(self._on_done, Qt.QueuedConnection)
        if job.modal:                        # guardar: arranca ya, con la ventana bloqueada (si no, lo que se editara
            self.saving.append(job)          # mientras tanto se perdía al recargar el archivo guardado)
            self._launch(job, True)
            return
        if not self.busy():
            self.background = False
        self.waiting.append(job)
        trace("exportar: a la fila", job.name, f"({len(self.waiting)} esperando)" if self.running else "")
        if self.running is None:
            self._start_next()
        else:
            self._refresh()

    def _start_next(self):
        if self.running is not None or not self.waiting:
            self._refresh()
            return
        job = self.waiting.pop(0)
        self.running = job
        self._launch(job, not self.background)

    def _launch(self, job: ExportJob, show: bool):
        job.t0 = time.monotonic()
        if show:                             # en segundo plano ni se crea (QProgressDialog se muestra sola)
            job.dlg = ExportProgress(job, _msg_parent(job.window))
            job.dlg.show()
        trace("exportar: arranca FFmpeg", job.name, f"({job.duration:.2f} s de película)",
              "(guardar)" if job.modal else "")
        threading.Thread(target=self._worker, args=(job,), daemon=True, name="exportar").start()
        self._refresh()

    def _worker(self, job: ExportJob):
        try:
            proc = subprocess.Popen([job.ffmpeg] + job.args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, creationflags=NO_WINDOW)
        except OSError as e:
            self._sig.done.emit(job, -1, str(e))
            return
        job.proc = proc
        if job.canceled:
            proc.kill()

        def read_err():
            for raw in proc.stderr:
                job.err.append(raw.decode(errors="ignore").rstrip())
                del job.err[:-20]

        te = threading.Thread(target=read_err, daemon=True)
        te.start()
        for raw in proc.stdout:
            line = raw.decode(errors="ignore").strip()
            if line.startswith("out_time_us="):
                try:
                    self._sig.progress.emit(job, int(line.split("=", 1)[1]) / 1e6)
                except ValueError:
                    pass
        code = proc.wait()
        te.join(timeout=2)
        self._sig.done.emit(job, code, "\n".join(job.err[-8:]))

    def _on_progress(self, job: ExportJob, sec: float):
        if job.finished or not job.duration:
            return
        job.fraction = max(0.0, min(0.999, sec / job.duration))
        el = time.monotonic() - job.t0
        job.rest = (el / job.fraction - el) if job.fraction > 0.02 and el > 2 else None
        if job.dlg is not None:
            job.dlg.update_progress()
        self._refresh()

    def cancel(self, job: ExportJob):
        """Cancelar una exportación (la que corre o una de la fila)."""
        trace("exportar: cancelar", job.name)
        job.canceled = True
        if job in self.waiting:
            self.waiting.remove(job)
            job.finished = True
            self.finished.emit(job, False)
            if job.on_fail:
                job.on_fail()
            self._refresh()
            return
        p = job.proc
        if p is not None and p.poll() is None:
            p.kill()

    def send_to_background(self):
        self.background = True
        if self.running and self.running.dlg is not None:
            self.running.dlg.hide()
        trace("exportar: sigue en segundo plano")
        self._refresh()

    def _on_done(self, job: ExportJob, code: int, err_text: str):
        job.finished = True
        trace("exportar: terminó FFmpeg", "cancelado" if job.canceled else f"código {code}",
              f"en {time.monotonic() - job.t0:.1f} s", job.name,
              (err_text.strip().splitlines() or [""])[-1] if code != 0 and not job.canceled else "")
        if job.dlg is not None:
            job.dlg.done_ok = True
            job.dlg.close()
            job.dlg.deleteLater()
            job.dlg = None
        if job in self.saving:
            self.saving.remove(job)
        else:
            self.running = None
        ok = not job.canceled and code == 0
        if not ok:
            try:
                os.remove(job.out)
            except OSError:
                pass
        parent = _msg_parent(job.window)
        try:
            if not ok:
                if not job.canceled:
                    QMessageBox.warning(parent, APP_NAME, _("Falló la exportación:\n\n") + err_text)
                if job.on_fail:
                    job.on_fail()
            else:
                if job.success_message:
                    mb = os.path.getsize(job.out) / 1e6 if os.path.exists(job.out) else 0
                    QMessageBox.information(parent, APP_NAME, tr('Listo: {a0}  ({a1:.1f} MB)', a0=job.name, a1=mb))
                if job.on_success:
                    job.on_success()
        except Exception as e:               # (una ventana ya cerrada, por ejemplo) que no corte la fila
            trace("exportar: error después de terminar", repr(e))
        self.finished.emit(job, ok)
        if not job.modal:
            self._start_next()               # la que sigue, después de lo de terminar (reemplazar el archivo, etc.)
        self._refresh()
        if not self.busy_all() and not any(_visible(w) for w in QApplication.topLevelWidgets()
                                           if w.inherits("QMainWindow")) and ON_ALL_DONE is not None:
            ON_ALL_DONE()

    # --- avisos: título de las ventanas, franja, ícono junto al reloj ---
    def _refresh(self):
        self.changed.emit()
        self._update_tray()

    def _update_tray(self):
        from_hidden = self.busy_all() and not any(_visible(w) for w in QApplication.topLevelWidgets()
                                              if w.inherits("QMainWindow"))
        if not from_hidden:
            if self._tray is not None:
                self._tray.hide()
            return
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        if self._tray is None:
            ic = QIcon(str(ICON_PATH)) if ICON_PATH else QApplication.windowIcon()
            self._tray = QSystemTrayIcon(ic)
        self._tray.setToolTip(APP_NAME + ": " + (self.status() or _("exportando")).lower())
        self._tray.show()

    def tray_visible(self) -> bool:
        return bool(self._tray is not None and self._tray.isVisible())


EXPORTS = ExportQueue()


def ask_keep_or_cancel(parent, job: ExportJob) -> str | None:
    """«Todavía se está exportando… ¿Qué querés hacer?» → "seguir", "cancelar" o None (Volver)."""
    text = tr("Todavía se está exportando «{name}» ({p} %).", name=job.name, p=int(job.fraction * 100))
    opts = [("seguir", _("Seguir en segundo plano")), ("cancelar", _("Cancelar exportación"))]
    if ASK is None:
        return "seguir"
    return ASK(parent, text, opts, detail=_("¿Qué querés hacer?"), cancel_label=_("Volver"))


class ExportProgress(QProgressDialog):
    """La ventanita de progreso (no modal). Cancelar cancela; la X o Esc preguntan."""

    def __init__(self, job: ExportJob, parent=None):
        super().__init__(_("Preparando…"), _("Cancelar"), 0, 1000, parent)
        self.job = job
        self.done_ok = False
        self.setWindowTitle(tr('Exportando — {a0}', a0=job.name))
        self.setWindowModality(Qt.NonModal)
        self.dog = DogRunner(self, 40)
        self.setBar(self.dog)
        self.setMinimumDuration(0)
        self.setMinimumWidth(420)
        self.setAutoClose(False)
        self.setAutoReset(False)
        self.setValue(0)
        self.canceled.connect(self._cancel)
        self.b_bg = None
        if job.modal:
            self.setWindowModality(Qt.WindowModal)
            self.setWindowTitle(tr('Guardando — {a0}', a0=job.name))
        else:                                # 3.6: «Seguir en segundo plano», al lado de «Cancelar»
            from PySide6.QtWidgets import QPushButton
            self.b_bg = QPushButton(_("Seguir en segundo plano"), self)
            self.b_bg.clicked.connect(EXPORTS.send_to_background)

    def resizeEvent(self, e):
        super().resizeEvent(e)               # QProgressDialog acomoda sus partes a mano
        if getattr(self, "b_bg", None) is None:
            return
        cb = next((b for b in self.findChildren(QPushButton) if b is not self.b_bg and b.isVisible()), None)
        hint = self.b_bg.sizeHint()
        if cb is not None:
            g = cb.geometry()
            self.b_bg.setGeometry(g.left() - hint.width() - 8, g.top(), hint.width(), g.height())
        self.b_bg.show()

    def sizeHint(self):
        h = super().sizeHint()
        if getattr(self, "b_bg", None) is not None:
            h.setWidth(max(h.width(), self.b_bg.sizeHint().width() * 2 + 60))
        return h

    def _cancel(self):
        if not self.done_ok and not self.job.finished:
            EXPORTS.cancel(self.job)

    def update_progress(self):
        j = self.job
        self.setValue(int(j.fraction * 1000))
        txt = tr("Exportando… {a0:.1f} %", a0=j.fraction * 100)
        if j.rest is not None:
            r = j.rest
            txt += "   ·   " + (tr("faltan ~{a0} min {a1:02d} s", a0=int(r // 60), a1=int(r % 60))
                                   if r >= 60 else tr("faltan ~{a0} s", a0=int(r)))
        if EXPORTS.waiting:
            txt += "\n" + tr("({n} en fila)", n=len(EXPORTS.waiting))
        self.setLabelText(txt)

    def _ask(self):
        choice = ask_keep_or_cancel(self, self.job)
        if choice == "seguir":
            EXPORTS.send_to_background()
        elif choice == "cancelar":
            self._cancel()

    def closeEvent(self, e):
        if self.done_ok or self.job.finished:
            e.accept()
            return
        e.ignore()                       # (QProgressDialog cancelaría sin preguntar)
        if not self.job.modal:           # guardar: sólo con «Cancelar»
            self._ask()

    def reject(self):                    # Esc
        if self.done_ok or self.job.finished:
            super().reject()
            return
        if not self.job.modal:
            self._ask()


def run_export(parent, ffmpeg: str, args: list[str], duration: float, out: str,
               on_success=None, success_message=True, on_fail=None, modal: bool = False) -> ExportJob:
    """Poner una exportación en la fila (corre en cuanto termina la anterior). modal: guardar (corre ya y bloquea
    su ventana hasta terminar)."""
    job = ExportJob(parent, ffmpeg, list(args), float(duration or 0), out, on_success, success_message, on_fail,
                    modal=modal)
    EXPORTS.add(job)
    return job
