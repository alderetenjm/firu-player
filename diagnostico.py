"""Bitácora de lo que hace el programa, para saber por qué se cerró de golpe (beta 3).

Sin Qt. `actividad.log` (carpeta de preferencias) anota, una línea por hecho y al instante, lo que pasa: abrir
videos, saltos de la barra, play/pausa, Ctrl+Enter, loops, modo dibujo, cada paso de exportar, cuelgues (3.1),
errores de mpv y de Python. Si el programa
se cierra bien, la última línea es «CIERRE NORMAL». Si al arrancar la bitácora anterior no la tiene, el programa se
cerró de golpe: se guarda aparte como `cierre-anormal.log` y el programa lo avisa.
3.4: las sesiones anteriores (hasta 20, con tope de tamaño) quedan en `actividad.anteriores.log`.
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
KEEP_SESSIONS = 20                 # 3.4: sesiones anteriores que se guardan en «actividad.anteriores.log»
MAX_HISTORY_BYTES = 8_000_000      # tope del historial: si se pasa, se tiran las sesiones más viejas enteras
SESSION_MARK = "===== SESIÓN "     # separa las sesiones dentro del historial
ERRORS_MAX_BYTES = 4_000_000       # «errores.log»: si pasa esto al arrancar, se queda con el final
ERRORS_KEEP_BYTES = 2_000_000


def split_sessions(text: str) -> list[str]:
    """Parte el historial en sesiones (cada una empieza con su línea SESSION_MARK)."""
    out, cur = [], []
    for line in text.splitlines(keepends=True):
        if line.startswith(SESSION_MARK) and cur:
            out.append("".join(cur))
            cur = []
        cur.append(line)
    if cur and "".join(cur).strip():
        out.append("".join(cur))
    return out


def archive_session(folder: Path, old: str, when: str = "") -> None:
    """3.4: la bitácora de la sesión que terminó se suma al final de «actividad.anteriores.log», que guarda las
    últimas KEEP_SESSIONS sesiones y no pasa de MAX_HISTORY_BYTES (se tiran las más viejas; si una sola sesión ya
    se pasa, se queda con su final). Reemplaza a «actividad.anterior.log» (que sólo guardaba una)."""
    if not old.strip():
        return
    hist = folder / "actividad.anteriores.log"
    try:
        prev = hist.read_text("utf-8", errors="replace") if hist.exists() else ""
    except OSError:
        prev = ""
    first = old.lstrip().splitlines()[0] if old.strip() else ""
    head = f"{SESSION_MARK}{when} · {first[:120]}\n"
    sessions = split_sessions(prev) + [head + (old if old.endswith("\n") else old + "\n")]
    sessions = sessions[-KEEP_SESSIONS:]
    while len(sessions) > 1 and sum(len(s.encode("utf-8")) for s in sessions) > MAX_HISTORY_BYTES:
        sessions.pop(0)
    if len(sessions[0].encode("utf-8")) > MAX_HISTORY_BYTES:
        s = sessions[0]
        sessions[0] = s.splitlines(keepends=True)[0] + "(se recortó el principio)\n" + s[-(MAX_HISTORY_BYTES // 2):]
    try:
        tmp = hist.with_name(hist.name + ".tmp")          # un corte a mitad de escritura no pierde el historial
        tmp.write_text("".join(sessions), "utf-8")
        os.replace(tmp, hist)
        legacy = folder / "actividad.anterior.log"      # el de antes de la 3.4: ya no se usa
        if legacy.exists():
            legacy.unlink()
    except OSError:
        pass


def trim_errors_log(path: Path) -> None:
    """3.4: «errores.log» se escribía siempre al final y nunca se achicaba. Si al arrancar pasa ERRORS_MAX_BYTES,
    se queda con los últimos ERRORS_KEEP_BYTES (desde el principio de una línea)."""
    try:
        if not path.exists() or path.stat().st_size <= ERRORS_MAX_BYTES:
            return
        data = path.read_bytes()[-ERRORS_KEEP_BYTES:]
        nl = data.find(b"\n")
        data = data[nl + 1:] if nl >= 0 else data
        path.write_bytes("(se recortó el principio)\n".encode("utf-8") + data)
    except OSError:
        pass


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
                when = time.strftime("%Y-%m-%d", time.localtime(self.path.stat().st_mtime))
                archive_session(folder, old, when)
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
