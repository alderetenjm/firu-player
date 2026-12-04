"""Miniaturas para la vista previa sobre la línea de tiempo.

Un hilo en segundo plano saca cuadros con FFmpeg y los guarda en memoria.
Lo que pide el mouse va primero; mientras tanto se pre-cargan miniaturas repartidas a lo largo
del video, así casi siempre aparecen al instante.
"""
from __future__ import annotations

import itertools
import queue
import subprocess
import threading

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from edicion import NO_WINDOW, find_tool

THUMB_W = 220
HOVER, PREFETCH = 0, 10


class ThumbnailWorker(QObject):
    ready = Signal(object, QImage)          # (clave, imagen)

    def __init__(self):
        super().__init__()
        self.cache: dict[tuple[str, float], QImage] = {}
        self.queue: queue.PriorityQueue = queue.PriorityQueue()
        self.pending: dict[tuple[str, float], int] = {}
        self.generation = 0
        self._count = itertools.count()
        self._stop = False
        self.ffmpeg = find_tool("ffmpeg")
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @staticmethod
    def key(path: str, src_t: float) -> tuple[str, float]:
        return (path, round(src_t, 3))

    def get(self, path: str, src_t: float) -> QImage | None:
        return self.cache.get(self.key(path, src_t))

    def request(self, path: str, src_t: float, priority: int = HOVER):
        k = self.key(path, src_t)
        if k in self.cache:
            return
        if self.pending.get(k, 99) <= priority:
            return
        self.pending[k] = priority
        self.queue.put((priority, next(self._count), self.generation, k))

    def new_generation(self):
        """La película cambió: descartar la pre-carga vieja (lo ya calculado queda en caché)."""
        self.generation += 1
        self.pending = {k: p for k, p in self.pending.items() if p == HOVER}

    def stop(self):
        self._stop = True
        self.queue.put((-1, -1, -1, None))

    def _run(self):
        while not self._stop:
            prio, _n, gen, k = self.queue.get()
            if k is None or self._stop:
                break
            if k in self.cache:
                continue
            if prio == PREFETCH and gen != self.generation:
                continue
            if self.pending.get(k) is None:
                continue
            img = self._grab(*k)
            self.pending.pop(k, None)
            if img is not None and not img.isNull():
                if len(self.cache) > 1500:
                    self.cache.clear()
                self.cache[k] = img
                try:
                    self.ready.emit(k, img)
                except RuntimeError:          # la app se está cerrando
                    break

    def _grab(self, path: str, t: float) -> QImage | None:
        if not self.ffmpeg:
            return None
        cmd = [self.ffmpeg, "-nostdin", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", path,
               "-frames:v", "1", "-vf", f"scale={THUMB_W}:-2:flags=bilinear", "-q:v", "4",
               "-f", "image2pipe", "-vcodec", "mjpeg", "-"]
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=15, creationflags=NO_WINDOW)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if r.returncode != 0 or not r.stdout:
            return None
        return QImage.fromData(r.stdout, "JPG")
