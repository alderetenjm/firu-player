"""Completa web/index.html con el instalador de la última versión publicada, para la página de descarga.

Uso (lo corre el workflow «Página»):
    gh api "repos/OWNER/REPO/releases?per_page=10" > releases.json
    python3 web/completar.py web/index.html releases.json salida/index.html

Toma la primera Release que no sea borrador y tenga un .exe adjunto. Las beta salen como prerelease y por eso
/releases/latest no las encuentra: hay que usar la lista. Si no hay ninguna, el botón va a la lista de versiones.
"""
import html
import json
import sys

LISTA = "https://github.com/alderetenjm/firu-player/releases"


def elegir(releases):
    for rel in releases:
        if rel.get("draft"):
            continue
        assets = rel.get("assets") or []
        exe = next((a for a in assets if a["name"].lower().endswith(".exe")), None)
        if exe:
            z = next((a for a in assets if a["name"].lower().endswith(".zip")), None)
            return rel, exe, z
    return None, None, None


def completar(texto, releases):
    rel, exe, z = elegir(releases)
    if exe:
        valores = {"__EXE_URL__": exe["browser_download_url"],
                   "__ZIP_URL__": z["browser_download_url"] if z else LISTA,
                   "__VERSION__": rel.get("name") or rel["tag_name"]}
    else:
        valores = {"__EXE_URL__": LISTA, "__ZIP_URL__": LISTA, "__VERSION__": "Última versión"}
    for k, v in valores.items():
        texto = texto.replace(k, html.escape(v))
    return texto


if __name__ == "__main__":
    entrada, datos, salida = sys.argv[1:4]
    with open(entrada, encoding="utf-8") as f:
        texto = f.read()
    with open(datos, encoding="utf-8") as f:
        releases = json.load(f)
    texto = completar(texto, releases)
    with open(salida, "w", encoding="utf-8") as f:
        f.write(texto)
    print("Página completada:", elegir(releases)[1]["browser_download_url"] if elegir(releases)[1] else LISTA)
