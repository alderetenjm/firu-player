# Firu Player

**English** · [Español](#español)

A lightweight video player and editor for Windows, modeled on QuickTime 7 Pro and extended for animators who review renders frame by frame. Built in Python with PySide6, libmpv and FFmpeg.

> Current version: **3.4 beta**. Developed by **Juan Manuel Alderete Núñez**, in collaboration with Gabriel Elías Sabsay, an animator who tested every beta.

## What it does

- **Frame-accurate playback**: step frame by frame, scrub with picture and per-frame audio, loop the In/Out range, zoom and pan.
- **Non-destructive editing**: cut, copy, paste and add clips with frame-exact cuts and undo/redo. A movie is a list of segments over the original files, played through mpv's `edl://`.
- **Drawings and notes on frames**: pencil, eraser, arrow and outlined text, with color, width and opacity. Each drawing belongs to a single frame and stays attached to that image across edits. Notes can be exported as `.txt` or `.srt`.
- **Synchronized windows** (Ctrl+Enter): every open window seeks to the active window's frame and starts together.
- **Save your work**: a self-contained `.mkv` with drawings, notes and chapters, or a lightweight `.firuedit` project file.
- **Export**: presets (H.264, ProRes, WhatsApp, Instagram) plus 71 tested container/codec/audio combinations; drawings can be burned in or exported separately.
- **Rotate and mirror** per segment, applied on export.
- **Welcome wizard** with quick setup and a guided tour; Spanish and English UI; follows the Windows light/dark theme live.
- **Diagnostics**: activity log, error log and hang watchdog, so a tester can send useful bug reports.
- **Windows installer** built with NSIS, which installs or updates in place and migrates settings from earlier versions.

## Tech stack

| Area | Tools |
|---|---|
| UI | Python 3.10+, PySide6 (Qt 6), mpv render API on `QOpenGLWidget` |
| Media | libmpv (python-mpv), FFmpeg / ffprobe |
| Packaging | PyInstaller, NSIS, PowerShell |
| Testing | Automated UI tests on Linux under Xvfb with generated test videos |

About 14,000 lines of Python across the app and its tests.

## How it was built

The project follows a lightweight spec-driven process, and every artifact of that process is in this repo:

1. **Requirements with IDs** from user feedback ([`docs/requisitos/`](docs/requisitos)), each traced to its source.
2. **Specs with verifiable acceptance criteria** ([`docs/specs/`](docs/specs)).
3. **Task plans**: one commit per task ([`docs/plan/`](docs/plan)).
4. **One automated test per criterion** ([`pruebas/`](pruebas)): over 20 test suites that drive the real UI under Xvfb.
5. **Independent review** of each release against its spec, followed by fixes.
6. **Changelog and release notes** ([`CHANGELOG.md`](CHANGELOG.md)).

The documentation is in Spanish, the language the project was developed in.

## Repository layout

```
firuplayer.py        main app: window, playback, timeline, menus, save/export
edicion.py           edit model: segments, frame-exact cuts, undo, EDL, project files
dibujos.py           per-frame drawings and notes model
dibujo_vista.py      drawing canvas
formatos.py          export formats and encoder arguments
whatsapp.py          WhatsApp export
bienvenida.py        welcome wizard and tutorial
diagnostico.py       logs and hang watchdog
idioma.py, textos_en.py   translations
instalador/          Windows installer (NSIS) and build scripts
pruebas/             automated tests
docs/                requirements, specs and plans
```

## Running from source

```bash
pip install -r requirements.txt   # PySide6, python-mpv
# libmpv and FFmpeg/ffprobe must be available on the system
python firuplayer.py
```

On Windows, `armar_windows.ps1` downloads libmpv and FFmpeg and builds `dist\FiruPlayer\FiruPlayer.exe` with PyInstaller. See [`LEEME.md`](LEEME.md) and [`pruebas/LEEME.md`](pruebas/LEEME.md) for build and test details.

## License

Firu Player is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License v3.0**. See [`LICENSE`](LICENSE). © 2026 Juan Manuel Alderete Núñez.

The Windows installer downloads libmpv and FFmpeg, which have their own (GPL/LGPL) licenses; the app lists them under Help → About → Licenses and credits.

## Downloads and versions

Each release is on the [Releases](https://github.com/alderetenjm/firu-player/releases) page, with the installer `.exe` attached. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for how branches, tags and releases are named.

---

## Español

Reproductor y editor liviano de video para Windows. Toma como modelo a QuickTime 7 Pro y le suma lo que necesita un animador que revisa renders cuadro a cuadro. Está hecho en Python con PySide6, libmpv y FFmpeg.

> Versión actual: **3.4 beta**. Desarrollado por **Juan Manuel Alderete Núñez**, con la colaboración de Gabriel Elías Sabsay, animador que probó cada beta.

## Qué hace

- **Reproducción exacta al cuadro**: avanzar de a un cuadro, recorrer la barra viendo la imagen y con un pedacito de audio por cuadro, loop entre entrada y salida, zoom y paneo.
- **Edición no destructiva**: cortar, copiar, pegar y sumar tramos con cortes exactos al cuadro y deshacer/rehacer. La película es una lista de tramos sobre los originales y se reproduce con `edl://` de mpv.
- **Dibujos y notas por cuadro**: lápiz, goma, flecha y texto con reborde, con color, grosor y transparencia. Cada dibujo pertenece a un solo cuadro y sigue pegado a esa imagen aunque se edite la película. Las notas se exportan en `.txt` o `.srt`.
- **Ventanas sincronizadas** (Ctrl+Enter): todas las ventanas se paran en el cuadro de la ventana activa y arrancan juntas.
- **Guardar el trabajo**: un `.mkv` con dibujos, notas y capítulos adentro, o un `.firuedit` liviano.
- **Exportar**: atajos (H.264, ProRes, WhatsApp, Instagram) y 71 combinaciones probadas de contenedor, códec y audio. Los dibujos pueden ir pegados al video o exportarse aparte.
- **Girar y espejar** por tramo, aplicado al exportar.
- **Asistente de bienvenida** con configuración rápida y recorrido. Interfaz en español e inglés; sigue el tema claro u oscuro de Windows en vivo.
- **Diagnóstico**: bitácora de actividad, registro de errores y vigilante de cuelgues, para que quien prueba pueda mandar reportes útiles.
- **Instalador para Windows** hecho con NSIS: instala o actualiza en la misma carpeta y trae las preferencias de versiones anteriores.

## Tecnología

| Área | Herramientas |
|---|---|
| Interfaz | Python 3.10+, PySide6 (Qt 6), API de render de mpv sobre `QOpenGLWidget` |
| Video | libmpv (python-mpv), FFmpeg / ffprobe |
| Empaquetado | PyInstaller, NSIS, PowerShell |
| Pruebas | Pruebas automáticas de la interfaz en Linux con Xvfb y videos generados |

Son unas 14.000 líneas de Python entre el programa y sus pruebas.

## Cómo se hizo

El proyecto sigue un proceso liviano guiado por especificaciones, y todo lo que produjo ese proceso está en el repo:

1. **Requisitos con ID** a partir del feedback del usuario ([`docs/requisitos/`](docs/requisitos)), cada uno con su origen.
2. **Specs con criterios de aceptación verificables** ([`docs/specs/`](docs/specs)).
3. **Plan de tareas**, con un commit por tarea ([`docs/plan/`](docs/plan)).
4. **Una prueba automática por criterio** ([`pruebas/`](pruebas)): más de 20 suites que manejan la interfaz real con Xvfb.
5. **Revisión independiente** de cada versión contra su spec, y corrección de lo encontrado.
6. **CHANGELOG y notas de versión** ([`CHANGELOG.md`](CHANGELOG.md)).

## Cómo correrlo desde el código

```bash
pip install -r requirements.txt   # PySide6, python-mpv
# hacen falta libmpv y FFmpeg/ffprobe instalados en el sistema
python firuplayer.py
```

En Windows, `armar_windows.ps1` baja libmpv y FFmpeg y arma `dist\FiruPlayer\FiruPlayer.exe` con PyInstaller. Los detalles de armado y pruebas están en [`LEEME.md`](LEEME.md) y [`pruebas/LEEME.md`](pruebas/LEEME.md).

## Licencia

Firu Player es software libre: se puede redistribuir y modificar según los términos de la **Licencia Pública General de GNU, versión 3**. Ver [`LICENSE`](LICENSE). © 2026 Juan Manuel Alderete Núñez.

El instalador de Windows baja libmpv y FFmpeg, que tienen sus propias licencias (GPL/LGPL); el programa las lista en Ayuda → Acerca de → Licencias y créditos.

## Descargas y versiones

Cada versión está en la página de [Releases](https://github.com/alderetenjm/firu-player/releases), con el `.exe` del instalador adjunto. Cómo se nombran las ramas, los tags y las versiones: [`CONTRIBUTING.md`](CONTRIBUTING.md).
