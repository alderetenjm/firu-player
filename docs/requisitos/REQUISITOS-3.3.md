# Requisitos — Firu Player 3.3 beta

Última actualización: 2026-12-03. Origen: feedback del usuario sobre la 3.2 beta (WhatsApp 03/12 00:59–01:06, audio
WA0000, `errores.log` y `actividad.log`) y decisiones de Juan Manuel (03/12 15:04). Análisis:
las notas internas del proyecto.

| ID | Tipo | Prioridad | Requisito | Origen | Estado |
|----|------|-----------|-----------|--------|--------|
| REQ-D1-01 | bug | alta | Las ventanas de archivos (abrir, guardar, exportar, importar, copia de WhatsApp) usan una ventana propia de Firu (la de Qt, sin el Explorador de Windows), que no se cuelga. Preferencia para volver a la de Windows; de fábrica, la propia. | `errores.log` 03/12 00:47: cuelgue dentro de `QFileDialog.getSaveFileName` (ventana nativa); el usuario 03/12 audio; Juan 15:04 | aprobado |
| REQ-D1-02 | bug | alta | Un video exportado con notas (tiempos en ms) se lee con sus cps reales (29,97 = 30000/1001) y su cantidad real de cuadros: no se desfasa en Ctrl+Enter ni en loop. | `actividad.log` 03/12 00:59: «Demo 1 (drawings)_h264 ….mp4 fps=29.9722… 163 cuadros» contra 160; el usuario 01:02 | aprobado |
| REQ-D1-03 | cambio | media | Guardar (Ctrl+S) no mueve la ventana: conserva su lugar y tamaño al reabrir el archivo guardado. | El usuario 01:05 | aprobado |
| REQ-D1-04 | bug | baja | mpv no carga sus scripts Lua incorporados (consola, estadísticas, select, perfiles…): se acaban los «0xe24c4a02» de `errores.log`. Si la versión de libmpv no conoce alguna opción, el programa arranca igual. | `errores.log` 3.2 (151 líneas) | aprobado |
| REQ-D1-05 | nuevo | baja | Preferencia en Preferencias → Edición: duración de cada nota como subtítulo, en cuadros (de fábrica 1, como hoy), con la aclaración «(Nota: en algunos reproductores, como VLC, hace falta que dure más cuadros para que se vea al avanzar cuadro a cuadro.)». Se aplica al subtítulo al exportar, al `.srt` y al `.mkv`; no pisa la nota siguiente ni pasa el final del video. | El usuario 00:59 (VLC cuadro a cuadro); Juan 15:04 | aprobado |
| REQ-D1-07 | cambio | media | El `.exe` dispara menos alarmas de antivirus: en vez de un `.cmd` con PowerShell oculto, `Invoke-Expression` y los archivos en base64, lleva un script PowerShell común (`instalar.ps1`) y un zip común (`app.zip`), que se ejecutan con `-File` y `RemoteSigned`; sin `-EncodedCommand`. El desinstalador es ese script con su zip. El `.cmd` de siempre se sigue armando aparte. | el antivirus 01/12 «NSIS:MalwareX-gen»; Juan 03/12 16:52 | aprobado |
| REQ-D1-06 | cambio | baja | Versión «3.3 beta» (la 3.2 beta ya la tiene el usuario). | Juan 15:04 | aprobado |

## Supuestos
- [SUPUESTO] La ventana propia de archivos usa el tema oscuro del programa y recuerda la última carpeta como hoy (la carpeta inicial que ya se pasaba).
- [SUPUESTO] Si dos cps difieren menos de 1 %, se toma `r_frame_rate` (el nominal) en vez de `avg_frame_rate` (el medido).
- [SUPUESTO] La cantidad de cuadros se cuenta con la duración de la pista de video (o su `DURATION` en MKV), no la del archivo, y tolera tiempos redondeados al milisegundo.

## Fuera de alcance
- Cambiar cómo se ven las notas en Firu (siguen igual).
- Arreglar VLC (la preferencia es la ayuda).
- Firma del `.exe` (es lo único que lo resuelve de fondo; sin poder probar con un antivirus real acá no hay garantía).
