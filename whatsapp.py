"""Mandar por WhatsApp: carpeta temporal, portapapeles, abrir WhatsApp y ventanita para arrastrar el video.

WhatsApp no deja que otro programa adjunte archivos solo, así que hacemos lo más cercano:
el video queda copiado (Ctrl+V en el chat), se abre WhatsApp y se puede arrastrar desde la ventanita.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QByteArray, QMimeData, QPoint, Qt, QUrl

from idioma import _, tr


def _qt_save(parent, title, start="", filt=""):
    return QFileDialog.getSaveFileName(parent, title, start, filt)[0]


ASK_SAVE = _qt_save      # 3.3: firuplayer lo cambia por su ventana de archivos (propia o la de Windows)
from PySide6.QtGui import QDesktopServices, QDrag, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QVBoxLayout)

PREFIX = "FiruPlayer_whatsapp_"
OLD_PREFIXES = ("GabyPlayer_whatsapp_",)
_tmpdir: str | None = None


# ---------------------------------------------------------------------------
# Carpeta temporal (se borra al cerrar la app)
# ---------------------------------------------------------------------------
def temp_dir() -> str:
    global _tmpdir
    if _tmpdir is None or not os.path.isdir(_tmpdir):
        _tmpdir = tempfile.mkdtemp(prefix=PREFIX)
    return _tmpdir


def cleanup():
    """Borrar la carpeta temporal de esta sesión (al cerrar la app)."""
    global _tmpdir
    if _tmpdir:
        shutil.rmtree(_tmpdir, ignore_errors=True)
        _tmpdir = None


def cleanup_old(max_age_h: float = 12):
    """Borrar carpetas que quedaron de sesiones anteriores (por ejemplo si la PC se apagó de golpe)."""
    base = Path(tempfile.gettempdir())
    now = time.time()
    for d in [x for pre in (PREFIX,) + OLD_PREFIXES for x in base.glob(pre + "*")]:
        try:
            if d.is_dir() and (now - d.stat().st_mtime > max_age_h * 3600 or not d.name.startswith(PREFIX)):
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass


def temp_path_for(name: str) -> str:
    safe = "".join(ch for ch in name if ch not in '<>:"/\\|?*').strip() or "video"
    p = Path(temp_dir()) / f"{safe}.mp4"
    i = 2
    while p.exists():
        p = Path(temp_dir()) / f"{safe} ({i}).mp4"
        i += 1
    return str(p)


# ---------------------------------------------------------------------------
# Portapapeles y abrir WhatsApp
# ---------------------------------------------------------------------------
def file_mime(path: str) -> QMimeData:
    md = QMimeData()
    md.setUrls([QUrl.fromLocalFile(path)])
    if sys.platform == "win32":
        md.setData("Preferred DropEffect", QByteArray(b"\x01\x00\x00\x00"))   # copiar (no mover)
    return md


def copy_to_clipboard(path: str):
    QApplication.clipboard().setMimeData(file_mime(path))


def desktop_app_installed() -> bool:
    """¿Está instalada la app de escritorio de WhatsApp? (registra el protocolo whatsapp:)"""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        buf = ctypes.create_unicode_buffer(512)
        n = wintypes.DWORD(512)
        # ASSOCSTR_FRIENDLYAPPNAME = 4
        r = ctypes.windll.shlwapi.AssocQueryStringW(0, 4, "whatsapp", None, buf, ctypes.byref(n))
        if r == 0 and buf.value:
            return True
    except Exception:
        pass
    try:
        import winreg
        winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "whatsapp").Close()
        return True
    except OSError:
        return False


def open_whatsapp(mode: str = "auto") -> str:
    """Abre WhatsApp. mode: auto | app | web. Devuelve cuál se abrió."""
    if mode in ("auto", "app") and (mode == "app" or desktop_app_installed()):
        if QDesktopServices.openUrl(QUrl("whatsapp://")):
            return "app"
    QDesktopServices.openUrl(QUrl("https://web.whatsapp.com/"))
    return "web"


def show_in_folder(path: str):
    if sys.platform == "win32":
        import subprocess
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent)))


# ---------------------------------------------------------------------------
# Ventanita "Listo para WhatsApp"
# ---------------------------------------------------------------------------
class DragTile(QFrame):
    """Recuadro con el video que se puede arrastrar al chat de WhatsApp."""

    def __init__(self, path: str, pixmap: QPixmap | None, parent=None):
        super().__init__(parent)
        self.path = path
        self.setObjectName("dragTile")
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip(_("Arrastrá esto al chat de WhatsApp"))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 10, 14, 10)
        lay.setSpacing(12)
        self.pic = QLabel()
        self.pic.setFixedSize(112, 64)
        self.pic.setAlignment(Qt.AlignCenter)
        self.pic.setObjectName("thumbImg")
        if pixmap is not None and not pixmap.isNull():
            self.pic.setPixmap(pixmap.scaled(self.pic.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        txt = QVBoxLayout()
        name = QLabel(Path(path).name)
        name.setObjectName("tileName")
        mb = os.path.getsize(path) / 1e6 if os.path.exists(path) else 0
        sub = QLabel(tr('{a0:.1f} MB  ·  arrastrame al chat', a0=mb))
        sub.setObjectName("hint")
        txt.addWidget(name)
        txt.addWidget(sub)
        lay.addWidget(self.pic)
        lay.addLayout(txt, 1)
        self._press: QPoint | None = None

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = e.position().toPoint()

    def mouseMoveEvent(self, e):
        if self._press is None or (e.position().toPoint() - self._press).manhattanLength() < 6:
            return
        drag = QDrag(self)
        drag.setMimeData(file_mime(self.path))
        if self.pic.pixmap() is not None and not self.pic.pixmap().isNull():
            drag.setPixmap(self.pic.pixmap())
        self._press = None
        drag.exec(Qt.CopyAction)

    def mouseReleaseEvent(self, e):
        self._press = None


class SendDialog(QDialog):
    def __init__(self, parent, path: str, pixmap: QPixmap | None, opened: str | None, open_mode: str):
        super().__init__(parent)
        self.path = path
        self.open_mode = open_mode
        self.setWindowTitle(_("Listo para WhatsApp"))
        self.setMinimumWidth(460)
        self.setAttribute(Qt.WA_DeleteOnClose)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        title = QLabel(_("El video está listo para mandar"))
        title.setObjectName("dlgTitle")
        lay.addWidget(title)
        where = {"app": _("Se abrió WhatsApp."), "web": _("Se abrió WhatsApp Web en el navegador.")}.get(opened or "", "")
        steps = QLabel(tr('{a0}\n1. Entrá al chat al que se lo querés mandar.\n2. Apretá Ctrl+V (ya está copiado), o arrastrá el video de abajo al chat.\n3. Tocá Enviar en WhatsApp.', a0=where))
        steps.setWordWrap(True)
        lay.addWidget(steps)
        lay.addWidget(DragTile(path, pixmap))
        note = QLabel(_("Es un archivo temporal: se borra cuando cerrás Firu Player."))
        note.setObjectName("hint")
        lay.addWidget(note)
        row = QHBoxLayout()
        b_open = QPushButton(_("Abrir WhatsApp"))
        b_open.clicked.connect(lambda: open_whatsapp(self.open_mode))
        b_web = QPushButton(_("WhatsApp Web"))
        b_web.clicked.connect(lambda: open_whatsapp("web"))
        b_copy = QPushButton(_("Copiar de nuevo"))
        b_copy.clicked.connect(lambda: copy_to_clipboard(self.path))
        b_save = QPushButton(_("Guardar una copia…"))
        b_save.clicked.connect(self._save_copy)
        b_close = QPushButton(_("Listo"))
        b_close.setDefault(True)
        b_close.clicked.connect(self.close)
        for b in (b_open, b_web, b_copy, b_save):
            row.addWidget(b)
        row.addStretch()
        row.addWidget(b_close)
        lay.addLayout(row)

    def _save_copy(self):
        out = ASK_SAVE(self, _("Guardar una copia"), str(Path.home() / Path(self.path).name), _("Video (*.mp4)"))
        if not out:
            return
        if not out.lower().endswith(".mp4"):
            out += ".mp4"
        try:
            shutil.copy2(self.path, out)
        except OSError as e:
            QMessageBox.warning(self, _("Firu Player"), tr('No pude guardar la copia:\n\n{a0}', a0=e))
