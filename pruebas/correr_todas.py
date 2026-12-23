"""Corre las pruebas automáticas de a una (en paralelo fallan por los tiempos) y dice cuáles pasaron.

Uso, desde la carpeta del programa:
    python3 pruebas/correr_todas.py                 # todas
    python3 pruebas/correr_todas.py prueba_34 ...   # sólo esas

- Antes de cada prueba vuelve a generar los videos (prueba_edicion sobrescribe videos/work.mov).
- En Linux usa Xvfb (xvfb-run) si no hay pantalla. En Windows corre directo.
- Una prueba pasa si termina con código 0, no muestra «FALLA» ni «FALLARON» y muestra lo esperado.
- Con la variable FIRU_SALTEAR="prueba_a,prueba_b" se saltean pruebas (para las que no pueden andar en un entorno).
- Con FIRU_TOLERADAS="prueba_a" la prueba corre y se muestra igual, pero su falla no hace fallar el conjunto
  (para fallas conocidas del entorno, como prueba_beta20 con OpenGL por software). Sale como «FALLA (tolerada)».
- prueba_instalador no está acá: va después de armar el instalador (sh instalador/armar_exe.sh).
"""
import os
import re
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
VIDEOS = os.path.join(AQUI, "videos")
WINDOWS = sys.platform == "win32"

# nombre → textos que tienen que aparecer en la salida (además de código 0 y sin fallas)
PRUEBAS = {
    "prueba_bitacora": [], "prueba_formatos": [r"FALLAS 0\b"], "prueba_dibujos_modelo": [],
    "prueba_girar_modelo": [], "prueba_edicion": [r"work\.mov ahora:"],
    "prueba_pausa": [r"mpv pause=False", r"mpv pause=True"],
    "prueba_whatsapp": [r"ventanita visible: True", r"portapapeles: True", r"carpeta temporal borrada al cerrar: True"],
    "prueba_rehacer": [r"REHACER OK"], "prueba_beta11": [r"BETA11 OK"], "prueba_beta2": [],
    "prueba_dibujos": [r"DIBUJOS OK"], "prueba_idioma": [r"IDIOMA OK"], "prueba_acerca": [],
    "prueba_girar": [], "prueba_bienvenida": [], "prueba_ventana30": [], "prueba_export_cps": [],
    "prueba_girar_export": [], "prueba_31": [], "prueba_32": [], "prueba_33": [], "prueba_34": [], "prueba_35_modelo": [r"M35 OK"], "prueba_35": [r"B35 OK"], "prueba_36": [r"B36 OK"], "prueba_36_exportar": [r"E36 OK"], "prueba_36_modelo": [r"M36 OK"], "prueba_36_sonido": [r"S36 OK"], "prueba_36_recorte": [r"R36 OK"],
    "prueba_37": [r"B37 OK"],
    "prueba_beta20": [r"BETA20 OK"], "prueba_pagina": [r"PAGINA OK"],
}
MALAS = re.compile(r"\bFALLA\b|FALLARON")   # ojo: algunas pruebas muestran un Traceback a propósito
TIEMPO_MAX = 300


def generar_videos():
    sh = shutil.which("sh") or shutil.which("bash")
    subprocess.run([sh, "generar_videos.sh"], cwd=AQUI, check=True)
    # prueba_ventana30 usa g640.mp4, que crea prueba_girar: se crea acá para poder correrla sola
    if not os.path.exists(os.path.join(VIDEOS, "g640.mp4")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30",
                        "-frames:v", "150", "-c:v", "libx264", "-pix_fmt", "yuv420p", "g640.mp4"], cwd=VIDEOS, check=True)


def correr(nombre):
    generar_videos()
    cmd = [sys.executable, os.path.join(AQUI, nombre + ".py")]
    if not WINDOWS and not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a", "-s", "-screen 0 1600x1000x24"] + cmd
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=VIDEOS, env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=TIEMPO_MAX)
        salida, codigo = (p.stdout or "") + (p.stderr or ""), p.returncode
    except subprocess.TimeoutExpired as ex:
        salida, codigo = f"{ex.stdout or ''}{ex.stderr or ''}\n(se pasó de {TIEMPO_MAX} s)", -1
    faltan = [r for r in PRUEBAS[nombre] if not re.search(r, salida)]
    ok = codigo == 0 and not MALAS.search(salida) and not faltan
    return ok, codigo, faltan, salida, time.time() - t0


def main():
    nombres = sys.argv[1:] or list(PRUEBAS)
    saltear = {s.strip() for s in os.environ.get("FIRU_SALTEAR", "").split(",") if s.strip()}
    toleradas = {s.strip() for s in os.environ.get("FIRU_TOLERADAS", "").split(",") if s.strip()}
    resultados = []
    for n in nombres:
        if n in saltear:
            print(f"--- {n}: SALTEADA (FIRU_SALTEAR)", flush=True)
            resultados.append((n, None))
            continue
        ok, codigo, faltan, salida, seg = correr(n)
        print(f"::group::{n}: {'OK' if ok else 'FALLA'} ({seg:.0f} s, código {codigo})", flush=True)
        fallas = [l for l in salida.splitlines() if re.match(r"\s*(FALLA|FALLARON|  …)", l)]
        if fallas:                                   # primero lo que falló (la salida puede ser larga)
            print("Lo que falló:\n" + "\n".join(fallas[:30]), flush=True)
        print(salida[-6000:], flush=True)
        if faltan:
            print("No apareció:", faltan, flush=True)
        print("::endgroup::", flush=True)
        resultados.append((n, ok))
    print("\nRESUMEN")
    for n, ok in resultados:
        estado = "SALTEADA" if ok is None else "OK   " if ok else "FALLA (tolerada)" if n in toleradas else "FALLA"
        print(f"  {estado}  {n}")
    malas = [n for n, ok in resultados if ok is False and n not in toleradas]
    print(f"{len([1 for _, ok in resultados if ok])} OK, {len(malas)} con fallas, "
          f"{len([1 for n, ok in resultados if ok is False and n in toleradas])} toleradas, "
          f"{len([1 for _, ok in resultados if ok is None])} salteadas")
    sys.exit(1 if malas else 0)


if __name__ == "__main__":
    main()
