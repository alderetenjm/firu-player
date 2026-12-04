# Firu Player 1.1 beta (antes GabyPlayer) — notas de desarrollo

Reproductor y editor liviano estilo QuickTime 7 Pro para Windows, hecho para un animador (renders de Maya/Blender).
Este archivo es para retomar el desarrollo en otra conversación: qué hay, cómo está armado y qué falta.

## Pedido original (audios del 16/11/2026)

Copiar de QuickTime: ventana liviana al tamaño del video, scrubbing con imagen, I/O + loop del tramo, borrar /
recortar / copiar / pegar, sumar videos arrastrándolos a la misma línea de tiempo, varias ventanas con Ctrl+Enter,
Ctrl+L recordado por archivo, velocidad con audio a la vista, guardar encima o como edición (reference movie),
exportar. Agregar: audio al arrastrar, zoom con rueda + pan + play en la esquina + recentrado, abrir todo como VLC,
exportar para WhatsApp (con vista previa, sin achicar) e Instagram.

## Estado: todo lo anterior está hecho, más

Barra de herramientas con íconos, menús completos, pantalla de inicio con recientes, ícono propio, miniatura sobre
la línea de tiempo al pasar el mouse (con audio), tema claro/oscuro según Windows (cambia en vivo), Preferencias,
"Más formatos…" (71 combinaciones de contenedor/códec/audio probadas), WhatsApp: exporta a carpeta temporal, copia
al portapapeles y abre WhatsApp (app o Web) con ventanita para arrastrar al chat.

## 1.1 beta (21/11/2026) — qué cambió y cómo está armado

- **Nombre**: Firu Player. `APP_NAME = "Firu Player"`, `APP_ID = "FiruPlayer"` (carpeta de preferencias, temporales,
  registro, exe `python\FiruPlayer.exe`). Archivo principal: `firuplayer.py`. Ediciones `.firuedit`
  (`EDIT_EXTS` también abre `.gabyedit`). `Store` copia `estado.json` de la carpeta `GabyPlayer` la primera vez.
- **Ventana**: `Stage` (widget central) acomoda a mano video, barra de arriba (`self.top`: `QMenuBar` propio +
  nombre + flechita + min/max/cerrar, y debajo la `QToolBar`) y barra de abajo (`self.bar`, un renglón).
  Flotando (`_pinned` False o pantalla completa) las barras son hermanas del `QOpenGLWidget`, encima, con fondo
  semitransparente (propiedad `floating` en la hoja de estilos). Fijas: arriba/abajo del video.
  `_keep_video_size` agranda/achica la ventana al fijar/soltar o mostrar íconos para que el video no cambie.
- **Sin marco**: `Qt.FramelessWindowHint` (+ hints de min/max/sysmenu); mover con `startSystemMove()` (arrastrar el
  video o el nombre), agrandar con `startSystemResize()` desde 6 px de borde (`eventFilter` en `QApplication`).
  Win11: `DwmSetWindowAttribute(33, 2)` para esquinas redondeadas. Preferencia `window_frame` vuelve al marco.
- **Alt**: en `eventFilter`: Alt apretada sin nada más arma; cualquier otra tecla, clic o desactivar la ventana
  desarma; al soltar Alt armada → `toggle_pin()` y se consume. Alt+F4 se maneja explícito (`close()`).
- **Tiempo**: `fmt_frames(frame, fps, total)` decide las unidades por el largo total; `fmt_time` con modo
  `"cuadros"` muestra `frame + 1`. `b_time` (QToolButton) alterna; ancho fijo según el texto más largo.
- **Audio por cuadro**: `_audio_preview(t)` arma un pedacito centrado en el cuadro (`scrub_chunk` +
  `scrub_chunk_unit`); `_audio_tick` (cada 15 ms) salta y reproduce, o si el pedacito nuevo cae dentro del que está
  sonando (y no está atrasado > 0,25 s) sólo estira el final; para al llegar a `audio_end` o a un tiempo límite.
  Medido en Linux: cuadro a cuadro lento = un pedacito por paso; arrastre rápido = 2–3 saltos en 1,2 s.
- **Atajos**: cada acción se registra con un id (`_register`); `SHORTCUT_DEFAULTS` / `SHORTCUT_LABELS`; lo que el
  usuario cambia va a `estado.json["shortcuts"]` (sólo lo distinto de fábrica). `ShortcutsPage` +
  `KeyCaptureDialog` en Preferencias.
- **Soltar videos**: `insert_paths` corta en `cut_after(pos)` (fin del cuadro actual); en el cuadro 0 va al
  principio. `append_paths` sigue sumando al final.
- **Instalador** (`instalador/`): todo renombrado a FiruPlayer; modo `reemplazar` si encuentra
  `Uninstall\GabyPlayer`: `Quitar-GabyPlayer` mueve `python` y `bin` (o los copia si es otro disco), borra accesos,
  claves y archivos que puso el instalador viejo, y la carpeta si queda vacía. Parseado con pwsh 7 en Linux
  (`[Parser]::ParseInput`) y `Quitar-GabyPlayer` probado con carpetas de mentira. **Sin probar en Windows real.**

### Para revisar con el usuario (1.1)
- Audio por cuadro en Windows (¿se escucha cada pedacito o queda mudo por el búfer?).
- Mover/agrandar la ventana sin marco, Windows+flechas, esquinas en Win10/Win11.
- Instalador reemplazando GabyPlayer.

## Archivos

| Archivo | Qué tiene |
|---|---|
| `firuplayer.py` | App Qt: ventana, video (mpv render API sobre QOpenGLWidget), línea de tiempo, scrubbing, zoom/pan, menús, barra de herramientas, guardar, exportar, Preferencias, diálogos |
| `edicion.py` | Modelo de edición (`Doc` = lista de `Segment` sobre los originales), cortes exactos al cuadro, deshacer, EDL para mpv, `.gabyedit`, `export_args_opts` (FFmpeg filter_complex + concat), ffprobe |
| `formatos.py` | Tabla de contenedores / códecs / calidades / tamaños / cps; argumentos de cada encoder; atajos (WhatsApp, Instagram, H.264, ProRes); detección de encoders disponibles |
| `miniaturas.py` | Hilo que saca miniaturas con FFmpeg (caché + pre-carga repartida) |
| `whatsapp.py` | Carpeta temporal, portapapeles (CF_HDROP), abrir WhatsApp app/Web, ventanita con arrastre |
| `tema.py` | Paletas claro/oscuro, hoja de estilos, detección del modo de Windows |
| `iconos.py` | Íconos SVG propios (trazo simple, color según tema) |
| `armar_windows.ps1` | Baja libmpv, FFmpeg/ffprobe y vulkan-1.dll si falta; arma `dist\GabyPlayer\GabyPlayer.exe` con PyInstaller; borra `build` |
| `arreglar_vulkan.ps1`, `diagnostico.ps1/.py` | Ayudas para el problema de `vulkan-1.dll` faltante (PCs sin driver de video completo) |
| `pruebas/` | Pruebas automáticas (ver `pruebas/LEEME.md`) |

## Decisiones técnicas importantes

- **Motor**: libmpv (python-mpv) con la *render API* sobre OpenGL (no `wid`), para que Qt reciba el mouse (zoom/pan).
  En OpenGL por software (llvmpipe, "GDI Generic") se activa `gpu-dumb-mode` solo.
- **Cortes al cuadro**: los cortes se ponen a mitad de camino entre cuadros: `(n − 0.5) / fps`. Probado cuadro por
  cuadro: así mpv (EDL) y FFmpeg (`-ss` antes de `-i` + recodificar) incluyen exactamente los mismos cuadros.
  Para pararse en el cuadro n se busca `(n − 0.25) / fps` (mpv muestra el primer cuadro con pts ≥ t).
- **Edición no destructiva**: la película es una lista de tramos; mpv la reproduce como `edl://` (rutas escapadas con
  `%largo%`). Si un original cambia en disco (re-render), `QFileSystemWatcher` + `refresh_source` la recarga.
- **Scrubbing**: se pide un cuadro y se espera el evento `playback-restart` antes de pedir el siguiente (si no, con
  videos pesados nunca se veía nada). El sonido sale de un **segundo mpv sólo-audio** que suena de corrido y sólo salta
  si el mouse se alejó > 0,25 s (saltar cada 70 ms vaciaba el búfer de audio de Windows y no sonaba).
- **Exportar**: FFmpeg en un hilo con `subprocess` (no QProcess: en Windows quedaba en 0 %), progreso por `-progress
  pipe:1`, con tiempo restante. Ojo: cerrar un `QProgressDialog` emite `canceled` → desconectar antes de cerrar.
- **python-mpv**: `player["x"]` lee **opciones**; propiedades como `eof-reached` van con `player.eof_reached`
  (ese error rompía play después de pausa).
- **Guardar**: "Guardar como…" = edición `.gabyedit` (JSON con rutas absolutas y relativas). "Guardar sobrescribiendo"
  exporta a un temporal y hace `os.replace` (ProRes → ProRes 422 HQ; H.264 → H.264 CRF 16). Ctrl+S / botón Guardar
  usan lo elegido en Preferencias (por defecto: edición).
- **Preferencias** en `%APPDATA%\GabyPlayer\estado.json` (loops por archivo, recientes, formas de guardar/exportar,
  audio, WhatsApp, último "Más formatos…").

## Limitaciones conocidas / para revisar con el usuario

- Probado en Linux (Xvfb, OpenGL por software, sin placa de sonido). En Windows se probó a mano: abre, reproduce,
  pausa, edita, guarda. Falta confirmar: sonido del scrubbing, zoom con placa de video real, WhatsApp de escritorio
  (abrir por `whatsapp://`, pegar con Ctrl+V y arrastrar al chat).
- WhatsApp no permite que otro programa elija el chat y envíe: el último paso (chat + Enviar) es del usuario.
- La sincronización de Ctrl+Enter es "arrancan juntas", no sincronía exacta cuadro a cuadro entre ventanas.
- Sin firma digital: Windows muestra "Windows protegió su PC" la primera vez.

## Ideas para seguir

- Instalador (Inno Setup) + asociar extensiones de video y `.gabyedit`, y actualizaciones (armado en GitHub Actions
  + aviso de versión nueva). Ya se habló: el usuario estaba de acuerdo en hacerlo más adelante.
- Sincronía exacta entre ventanas (maestro/esclavo por tiempo).
- Marcadores, recordar posición/zoom por archivo, exportar sólo el tramo marcado.

## Cómo probar

```
cd pruebas
sh generar_videos.sh
cd videos
python3 ../prueba_formatos.py                       # 71 combinaciones de exportación
xvfb-run -a python3 ../prueba_edicion.py            # I/O, cortar, pegar, borrar cuadro, deshacer, sumar, scrubbing, guardar, exportar, sobrescribir
xvfb-run -a python3 ../prueba_pausa.py              # play/pausa con teclado
xvfb-run -a python3 ../prueba_whatsapp.py           # exportar a WhatsApp (temporal, portapapeles, abrir, limpieza)
xvfb-run -a python3 ../prueba_boton_exportar.py     # el botón Exportar sigue a lo elegido en la flechita
```
