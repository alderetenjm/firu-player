# Licencias de terceros / Third-party licenses

Firu Player se publica con la **GNU General Public License v3.0** (ver [`LICENSE`](LICENSE)).
Revisión hecha el 10/12/2026 sobre la 3.4 beta.

## Qué lleva el instalador (`Instalar Firu Player X.Y beta.exe`)

El `.exe` lleva **sólo código propio**: los `.py` del programa (en código fuente, no compilado), `icono.ico`/`icono.png`,
`LEEME.md`, `requirements.txt`, este archivo y `LICENSE`, más el script de instalación `instalar.ps1`, dentro de un
instalador hecho con NSIS.

**No lleva** Python, Qt, mpv ni FFmpeg: el instalador los **baja de sus sitios oficiales** en la PC del usuario
(lo mismo que hace `armar_windows.ps1`). Por eso Firu Player no los redistribuye y no le tocan las obligaciones de
quien distribuye esos binarios (por ejemplo, ofrecer su código fuente). Igual, todos son compatibles con la GPL-3.0.

| Componente | Cómo llega | Licencia | ¿Compatible con GPL-3.0? |
|---|---|---|---|
| Código de Firu Player | en el `.exe` (fuente) | GPL-3.0 | — |
| Ícono de Firu y íconos de la barra (`iconos.py`, SVG de trazo) | en el `.exe` | propios, GPL-3.0 | — |
| Rótulo de instalador NSIS (stub) | en el `.exe` | zlib/libpng (permite cualquier uso, sin obligaciones para el instalador generado) | sí |
| Python (embeddable 3.x) | lo baja el instalador de python.org | PSF License | sí |
| pip (`get-pip.py`) | lo baja el instalador de pypa.io | MIT | sí |
| PySide6-Essentials (Qt 6) | `pip install` desde PyPI | LGPL-3.0 (o GPL) | sí (se usa como biblioteca, sin modificarla) |
| python-mpv | `pip install` desde PyPI | GPL-2.0+ o LGPL-2.1+ (a elección) | sí |
| libmpv (build de shinchiro/mpv-winbuild-cmake) | lo baja el instalador de GitHub | GPL (mpv compilado con partes GPL; GPL-2.0+/GPL-3.0) | sí |
| FFmpeg y ffprobe (build «full» de gyan.dev; si falla, build «gpl» de BtbN) | lo baja el instalador | GPL-3.0 (incluyen x264, x265 y otras partes GPL) | sí |
| 7-Zip (`7zr.exe`, para descomprimir) | lo baja el instalador de 7-zip.org | LGPL-2.1 | sí (se ejecuta como programa aparte) |
| Vulkan runtime (`vulkan-1.dll`, sólo si falta) | lo baja el instalador de LunarG | Apache-2.0 | sí |
| Visual C++ Redistributable (sólo si falta) | lo baja el instalador de Microsoft | licencia de Microsoft, se instala como componente del sistema | sí (excepción de «bibliotecas del sistema» de la GPL) |

Herramientas que se usan sólo para armar o probar (no se distribuyen): PyInstaller (GPL con excepción), NSIS,
GitHub Actions, Xvfb.

## Obligaciones al distribuir el `.exe`

1. **Código fuente disponible**: está en este repositorio público y además el `.exe` lleva los `.py` sin compilar.
   En cada Release se enlaza el tag con el código exacto de esa versión.
2. **Texto de la licencia**: `LICENSE` va dentro del instalador (en `app.zip`) y en el repo.
3. **Avisos de terceros**: el programa los muestra en Ayuda → Acerca de → Licencias y créditos (mpv, python-mpv,
   FFmpeg, Qt/PySide6, Python) y aclara que el instalador no los incluye y los baja de sus sitios oficiales.
4. **Sin garantía**: la GPL-3.0 lo aclara; el README lo menciona.

## Si en el futuro se empaquetan las bibliotecas adentro del `.exe`

Si algún día el instalador lleva libmpv o FFmpeg adentro (por ejemplo, para que instale sin internet), entonces sí
hay que acompañar cada binario con su licencia y ofrecer su código fuente exacto (link a la versión y a la receta
del build). La GPL-3.0 de Firu Player ya es compatible con eso; sólo cambian los avisos.

---

**English summary.** Firu Player is GPL-3.0. The installer contains only Firu Player's own source code and icons
inside an NSIS installer (NSIS stub: zlib license). Python (PSF), PySide6/Qt (LGPL-3.0), python-mpv (GPL-2.0+ /
LGPL-2.1+), libmpv (GPL), FFmpeg (GPL-3.0 builds), 7-Zip (LGPL), Vulkan runtime (Apache-2.0) and the Visual C++
runtime are downloaded at install time from their official sources, not redistributed. All are GPL-3.0 compatible.
