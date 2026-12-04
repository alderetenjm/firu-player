"""Arranca Firu Player. Si algo falla al abrir, lo muestra en una ventana y lo guarda en
%APPDATA%\\FiruPlayer\\error.log (con pythonw no hay consola donde verlo)."""
import os
import runpy
import sys
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

try:
    sys.argv[0] = os.path.join(AQUI, "firuplayer.py")
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit:
    raise
except BaseException:
    detalle = traceback.format_exc()
    try:
        carpeta = os.path.join(os.environ.get("APPDATA", AQUI), "FiruPlayer")
        os.makedirs(carpeta, exist_ok=True)
        log = os.path.join(carpeta, "error.log")
        with open(log, "w", encoding="utf-8") as f:
            f.write(detalle)
    except OSError:
        log = "(no se pudo guardar)"
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            None,
            "Firu Player no pudo abrir.\n\n" + detalle[-1500:] +
            "\n\nDetalle guardado en:\n" + log +
            "\n\nVolver a correr «Instalar Firu Player» suele arreglarlo.",
            "Firu Player", 0x10)
    except Exception:
        print(detalle, file=sys.stderr)
    sys.exit(1)
