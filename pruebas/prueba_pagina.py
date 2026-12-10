"""Página de descarga (web/): el botón apunta al .exe de la última Release, aunque sea prerelease.

Correr:  python3 pruebas/prueba_pagina.py   → "PAGINA OK n/n"
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, "..", "web")
sys.path.insert(0, WEB)
import completar as C

checks = []
def check(nombre, ok, extra=""):
    checks.append(bool(ok))
    print(("OK   " if ok else "FALLA"), nombre, extra)

with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
    PAGINA = f.read()

URL = "https://github.com/alderetenjm/firu-player/releases/download/v3.5-beta/"
def rel(tag, nombre, exe=True, draft=False, pre=True):
    assets = [{"name": f"FiruPlayer-{tag}-instalador.zip", "size": 1, "browser_download_url": URL + "a.zip"}]
    if exe:
        assets.append({"name": f"Instalar.FiruPlayer.{tag}.exe", "size": 3 * 1048576,
                       "browser_download_url": URL + f"Instalar.FiruPlayer.{tag}.exe"})
    return {"tag_name": "v" + tag, "name": nombre, "draft": draft, "prerelease": pre, "assets": assets}

# la API devuelve las Releases de la más nueva a la más vieja
nueva = [rel("3.6-beta", "FiruPlayer 3.6 beta", draft=True), rel("3.5-beta", "FiruPlayer 3.5 beta"),
         rel("3.4-beta", "FiruPlayer 3.4 beta")]
out = C.completar(PAGINA, nueva)
check("los marcadores están en la página", all(m in PAGINA for m in ("__EXE_URL__", "__ZIP_URL__", "__VERSION__")))
check("toma la última Release publicada (prerelease) y saltea los borradores",
      f'href="{URL}Instalar.FiruPlayer.3.5-beta.exe"' in out)
check("muestra la versión", '<span id="version">FiruPlayer 3.5 beta</span>' in out)
check("el link del .zip apunta al .zip de la misma Release", f'href="{URL}a.zip"' in out)
check("no quedan marcadores", "__EXE_URL__" not in out and "__ZIP_URL__" not in out and "__VERSION__" not in out)

out = C.completar(PAGINA, [rel("3.5-beta", "FiruPlayer 3.5 beta", exe=False), rel("3.4-beta", "FiruPlayer 3.4 beta")])
check("si la última no tiene .exe, usa la anterior que sí", "Instalar.FiruPlayer.3.4-beta.exe" in out)

out = C.completar(PAGINA, [])
check("sin Releases, el botón va a la lista de versiones",
      'href="https://github.com/alderetenjm/firu-player/releases"' in out and "__" + "EXE_URL" not in out)

check("la página no promete links que no existen (Linux, Store y donaciones como «Próximamente»)",
      PAGINA.count("Próximamente") == 3)

# versión en inglés (web/en/): mismos marcadores y mismo botón, imágenes en ../img
import re
with open(os.path.join(WEB, "en", "index.html"), encoding="utf-8") as f:
    INGLES = f.read()
out = C.completar(INGLES, nueva)
check("en inglés: el botón también toma la última Release", f'href="{URL}Instalar.FiruPlayer.3.5-beta.exe"' in out
      and "__EXE_URL__" not in out and "__VERSION__" not in out)
check("en inglés: Linux, Store y donaciones como «Coming soon»", INGLES.count("Coming soon") == 3)
check("cada página enlaza a la otra", 'href="en/"' in PAGINA and 'href="../"' in INGLES)

for nombre, texto, base in (("español", PAGINA, WEB), ("inglés", INGLES, os.path.join(WEB, "en"))):
    rutas = re.findall(r'(?:src|href|content)="((?:\.\./)?img/[^"]+)"', texto)
    check(f"en {nombre}: las imágenes que usa existen", rutas and
          all(os.path.exists(os.path.normpath(os.path.join(base, r))) for r in rutas), ", ".join(rutas))

print(f"PAGINA OK {sum(checks)}/{len(checks)}" if all(checks) else "FALLARON")
sys.exit(0 if all(checks) else 1)
