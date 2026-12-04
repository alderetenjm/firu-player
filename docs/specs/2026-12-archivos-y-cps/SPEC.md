# SPEC: ventana de archivos propia, cps de los exportados, ventana quieta al guardar, mpv sin Lua, duración de la nota (3.3 beta)

Requisitos: REQ-D1-01..06 (`docs/requisitos/REQUISITOS-3.3.md`). Estado: aprobada (Juan Manuel 03/12 15:04).

## Comportamiento
- **Ventanas de archivos**: todas pasan por `ask_open_file`, `ask_open_files`, `ask_save_file` (módulo `firuplayer`;
  `whatsapp.py` usa la de guardar). Con la preferencia `native_dialogs` en False (de fábrica) se llama a `QFileDialog`
  con `DontUseNativeDialog`; en True, como antes. Preferencias → General: casilla «Usar la ventana de archivos de
  Windows (más lenta; a veces se traba)». Bitácora: «ventana de archivos: propia|Windows».
- **Lectura de cps y cuadros** (`edicion.probe`, `Segment.frame_count`): si `r_frame_rate` es un cps nominal
  (`STANDARD_FPS`) a menos de 1 % del promedio, se usa ese; si el resultado está a menos de 0,1 % de un nominal, se
  toma el nominal (MKV en ms). La duración es la de la pista de video (en MKV primero la etiqueta `DURATION`/
  `DURATION-*`) **sólo si el archivo dura hasta 0,15 s más** (relleno del AAC, capítulos); si el audio dura bastante
  más, se respeta la del archivo. `frame_count` tolera 1,2 ms. El loop de un archivo suelto usa ab-loop hasta el final
  del video (no del archivo).
- (Revisión) `new_mpv` pregunta una vez qué opciones conoce la libmpv (`options`) y pasa sólo esas. `ask_save_file`
  agrega la extensión del filtro si falta y pregunta antes de reemplazar. La ventana propia se traduce con
  `qtbase_es.qm`.
- **Guardar sin mover**: al terminar de guardar un `.mkv`, la ventana se reabre en la misma posición y tamaño
  (no se llama a `_fit_window_to_video`).
- **mpv**: `self.player` y `self.scrub_player` se crean con `load-stats-overlay`, `load-osd-console`,
  `load-auto-profiles`, `load-select`, `load-commands`, `load-positioning`, `load-context-menu` en no; si libmpv
  rechaza alguna, se vuelve a crear sin ella (de la más nueva a la más vieja) y se anota en la bitácora.
- **Duración de la nota**: preferencia `note_frames` (entero, 1..300, de fábrica 1). Subtítulo/`.srt` de la nota en el
  cuadro K: de `frame_ms(K)` a `frame_ms(min(K + n, siguiente nota, total))`.

## Criterios de aceptación
- CA-1 (REQ-D1-01): con la preferencia de fábrica, guardar, exportar, abrir e importar abren la ventana propia
  (`DontUseNativeDialog`); con «ventana de Windows» tildada, la nativa. · `prueba_33` (se registra con qué opciones se
  llamó a `QFileDialog`).
- CA-2 (REQ-D1-01): la ventana propia de verdad se abre, tiene el nombre propuesto y se puede cancelar.
  · `prueba_33` (se abre, se lee el nombre y se cierra con Esc).
- CA-3 (REQ-D1-02): un MP4 de 160 cuadros a 29,97 exportado con notas (subtítulo o .srt) y uno sin notas (con
  capítulos) se leen con 30000/1001 y 160 cuadros; un `.mkv` guardado también. · `prueba_33`.
- CA-4 (REQ-D1-02): Un video con cps realmente variable (avg y r distintos más de 1 %) sigue usando el promedio.
  · `prueba_33` (con un archivo de lavfi armado para eso).
- CA-5 (REQ-D1-03): Ctrl+S de un video con dibujos: al terminar, la ventana está en la misma posición y tamaño.
  · `prueba_33`.
- CA-6 (REQ-D1-04): el reproductor arranca con los scripts incorporados apagados (las opciones que la libmpv conoce
  quedan en «no»); si una opción es desconocida, igual arranca. · `prueba_33` (crea un mpv con una opción inventada).
- CA-7 (REQ-D1-05): con 1 cuadro (de fábrica) todo igual que la 3.2 (`prueba_32` y `prueba_export_cps` en verde); con
  5 cuadros el subtítulo dura 5 cuadros, se corta en la nota siguiente si está antes y en el final del video; el `.srt`
  igual. Preferencias → Edición muestra el campo y la aclaración con VLC. · `prueba_33`.
- CA-9 (REQ-D1-07): el `.exe` contiene sólo `instalar.ps1` (UTF-8 con BOM, CRLF) y `app.zip`; el script no tiene
  `Invoke-Expression`, `FromBase64String`, `-EncodedCommand` ni `Bypass`; toma `[/desinstalar] [carpeta] [opciones]`
  como argumentos (también al volver con permisos de administrador); registra como desinstalador
  `powershell -File instalador.ps1 /desinstalar` con `instalador-app.zip` al lado; NSIS usa `Exec` (sin `cmd.exe` ni
  `nsExec`). `chequeo_ps.py` pasa para el `.cmd` y el `.ps1`. · `pruebas/prueba_instalador.py`. **No se puede probar en
  Linux:** que Windows lo instale/desinstale de verdad ni qué dice el antivirus.
- CA-8 (REQ-D1-06): Acerca de dice 3.3 beta. · `prueba_acerca`.
- Sin regresiones: todas las pruebas existentes.

## Casos borde
- Preferencia vieja sin `native_dialogs` / `note_frames`: valores de fábrica.
- La ventana propia con un filtro de varias extensiones (abrir video).
- Nota en el último cuadro: el subtítulo termina en el final del video.

## Fuera de alcance
Ver `REQUISITOS-3.3.md`.
