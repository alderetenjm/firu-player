"""Bitácora de lo que hace el programa, para saber por qué se cerró de golpe (beta 3).

Sin Qt. `actividad.log` (carpeta de preferencias) anota, una línea por hecho y al instante, lo que pasa: abrir
videos, saltos de la barra, play/pausa, Ctrl+Enter, loops, modo dibujo, cada paso de exportar, cuelgues (3.1),
errores de mpv y de Python. Si el programa
se cierra bien, la última línea es «CIERRE NORMAL». Si al arrancar la bitácora anterior no la tiene, el programa se
cerró de golpe: se guarda aparte como `cierre-anormal.log` y el programa lo avisa.
"""
from __future__ import annotations

import os
import platform
import sys
import threading
import time
from pathlib import Path

MAX_BYTES = 2_000_000
CLEAN = "CIERRE NORMAL"


class Trace:
    def __init__(self, folder: Path, version: str = ""):
        self.folder = folder
        self.path = folder / "actividad.log"
        self.abnormal: Path | None = None        # bitácora de la corrida anterior, si terminó mal
        self.f = None
        self.lock = threading.Lock()
        self.t0 = time.monotonic()
        self.seek_count = 0
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                old = self.path.read_text("utf-8", errors="replace")
                prev = folder / "actividad.anterior.log"
                prev.write_text(old, "utf-8")
                if old.strip() and CLEAN not in old.rstrip().splitlines()[-1]:
                    self.abnormal = folder / "cierre-anormal.log"
                    self.abnormal.write_text(old, "utf-8")
            self.f = open(self.path, "w", encoding="utf-8", buffering=1)
        except OSError:
            self.f = None
        self("INICIO", version, platform.platform(), "Python " + sys.version.split()[0])

    def __call__(self, *what):
        if self.f is None:
            return
        line = f"{time.strftime('%H:%M:%S')} +{time.monotonic() - self.t0:8.2f} [{threading.current_thread().name[:10]}] "
        line += " ".join(str(x) for x in what).replace("\n", " | ")
        with self.lock:
            try:
                if self.f.tell() > MAX_BYTES:            # que no crezca sin fin (loops largos)
                    self.f.seek(0)
                    self.f.truncate()
                    self.f.write("(se recortó el principio)\n")
                self.f.write(line + "\n")
            except (OSError, ValueError):
                pass

    def throttled_seek(self, t: float):
        """Los saltos de la barra son cientos por segundo: se anota uno de cada 25."""
        self.seek_count += 1
        if self.seek_count % 25 == 1:
            self("barra: salto", f"{t:.3f}", f"(n.º {self.seek_count})")

    def close_clean(self):
        self(CLEAN)
        try:
            if self.f is not None:
                self.f.close()
        except OSError:
            pass
        self.f = None


TRACE: Trace | None = None


def trace(*what):
    if TRACE is not None:
        TRACE(*what)
