# SPEC: guardar con dibujos (.firuedit / .mkv), notas y subtítulos, clic que activa (3.2 beta)

Requisitos: REQ-C1-01..14 (`docs/requisitos/REQUISITOS-3.2.md`). Estado: aprobada (Juan Manuel 03:51, «todas las
recomendadas»). Versión objetivo: 3.2 beta.

## Problema y objetivo
El usuario dibuja y anota cuadros y no tenía cómo guardar ese trabajo para retomarlo (el `.firuedit` no guardaba dibujos y la
recuperación se borraba). Las notas como subtítulo rompían la imagen en su placa y en VLC caían un cuadro antes. Después
de la 3.2 guarda todo con Ctrl+S, en un `.mkv` con todo adentro o en un `.firuedit` liviano, y las notas caen en su cuadro.

## Comportamiento
- **Guardar (Ctrl+S)**: con archivo ya guardado (`.firuedit` o `.mkv` de Firu) guarda ahí; si no, como «Guardar como…».
- **Guardar como… (Ctrl+Shift+S)**: video entero sin cortes ni giros → `.mkv` (copia sin recomprimir); con edición →
  pregunta (preferencia `save_kind`: preguntar / edicion / mkv). Siempre abre la ventana de nombre; de fábrica
  «nombre (dibujos).mkv» o «nombre.firuedit». No deja guardar el `.mkv` encima de un video original de la película.
- **`.mkv`**: video, audio, notas como subtítulo SRT (un cuadro), un capítulo por dibujo y adjunto
  `firuplayer.firudibujos` (JSON de «Exportar sólo los dibujos», cuadros del video guardado). Al terminar, la ventana
  abre ese `.mkv`. Con edición: H.264 crf 12 + FLAC (`MKV_EDIT_OPTS`).
- **`.firuedit`** versión 4 si hay dibujos: `dibujos: [{id, n, …}]` y cada tramo con su `id` (los pedazos de un mismo tramo comparten id). Los de versión ≤ 3 se siguen abriendo.
- **Cerrar** con cambios: Guardar / No guardar / Cancelar. Si guardar es un `.mkv` (tarda), la ventana se cierra al terminar.
- **Subtítulos**: mpv con `sub-visibility=no`; un rótulo de Firu muestra `sub-text` (no en un `.mkv` de Firu).
- **Tiempos**: inicio de la nota = `frame_ms(K)` = round(K·1000/cps) (mitades hacia arriba, como FFmpeg); fin = `frame_ms(K+1)`.
  MKV guarda el video en ms; MP4/MOV con subtítulos se exportan con `-video_track_timescale 1000`. Copia a MKV con
  `-avoid_negative_ts disabled` (si no, el video se corre unos ms por los B-frames).
- **Notas al exportar**: subtítulo / .txt y .srt / sólo .txt / sólo .srt / no. `.txt` en UTF-8 con BOM, fin de línea
  CRLF, «Frame N  —  timecode  —  nota» con N y timecode del video exportado. `.srt` = `nombre.srt` al lado del video.
- **Clic que activa**: en Windows, `WM_MOUSEACTIVATE` sobre una ventana inactiva marca el clic siguiente como «de
  activación» (no reproduce). Se anota en la bitácora.
- **Recuperación**: «Descartarlos» mueve a `recuperar/descartados`; se borran a los 7 días.

## Criterios de aceptación
- CA-1 (REQ-C1-01): Dado un video exportado con notas como subtítulo, cuando se abre y se para en el cuadro de una nota,
  entonces mpv tiene `sub-visibility` en no y el rótulo de Firu muestra el texto; en otro cuadro, el rótulo no se ve.
  · Verificación: `prueba_32` «subtítulo propio».
- CA-2 (REQ-C1-02): Dado un video de 29,97 cps con notas en los cuadros 10, 30 y 100, cuando se exporta a MP4 y a MKV,
  entonces en los dos el inicio de cada subtítulo es igual al tiempo de su cuadro (ffprobe) y dura un cuadro.
  · `prueba_32` «subtítulo en su cuadro (mp4/mkv)».
- CA-3 (REQ-C1-04/05): Dado notas en «.txt y .srt», cuando se exporta, entonces el `.txt` empieza con BOM, no tiene
  «(10)» repetido y cada línea es «Cuadro N — tiempo — nota»; el `.srt` existe y coincide con los tiempos de CA-2.
  Con «sólo .txt» / «sólo .srt» se escribe sólo ese. El valor viejo «archivo» equivale a «.txt y .srt».
  · `prueba_32` «notas en archivos».
- CA-4 (REQ-C1-06): Dado una ventana inactiva, cuando llega `WM_MOUSEACTIVATE` y después el clic sobre el video,
  entonces no hay play; un segundo clic sí. · `prueba_32` «clic que activa» (simula el aviso con `_mouse_activate()`).
- CA-5 (REQ-C1-07/08/11): Dado un video entero con dibujos y notas, cuando se guarda, entonces se escribe un `.mkv` sin
  preguntar formato, con el video copiado (mismo códec y cantidad de cuadros), subtítulos y adjunto; al abrirlo en otra
  ventana aparecen los mismos dibujos y notas en los mismos cuadros, editables, y sin «cambios sin guardar».
  · `prueba_32` «mkv: copia, dibujos al reabrir».
- CA-6 (REQ-C1-07/08): Dado una película con un corte, cuando se guarda eligiendo «Edición», entonces el `.firuedit`
  guarda los dibujos; al abrirlo vuelven los dibujos en sus cuadros. Eligiendo «Video con dibujos», el `.mkv` tiene los
  cuadros de la película y los dibujos en sus cuadros nuevos. · `prueba_32` «firuedit con dibujos», «mkv con edición».
- CA-7 (REQ-C1-09): La primera vez siempre abre la ventana de nombre y el nombre propuesto no es el del original; elegir
  el original para el `.mkv` se rechaza. Ctrl+S después guarda en el mismo archivo sin preguntar.
  · `prueba_32` «nombre propuesto», «no pisa el original», «Ctrl+S guarda ahí».
- CA-8 (REQ-C1-10): Dado dibujos sin guardar, cuando se cierra, entonces aparece «¿Querés guardarlos?»; «No guardar»
  cierra; tras guardar, cerrar no pregunta. · `prueba_32` «pregunta al cerrar».
- CA-9 (REQ-C1-12): El menú Archivo no tiene «sobrescribir»; Ctrl+Shift+S es «Guardar como…»; Preferencias muestra la
  opción de formato. · `prueba_32` «sin sobrescribir».
- CA-10 (REQ-C1-13): «Descartarlos» deja el archivo en `recuperar/descartados`. · `prueba_32` «recuperación descartada».
- CA-11 (REQ-C1-14): «Acerca de» dice 3.2 beta. · `prueba_acerca`.
- Sin regresiones: todas las pruebas existentes en verde (beta20 con su falla conocida).

## Casos borde y errores
- Original con B-frames (dts negativo): la copia a MKV deja el cuadro 0 en 0.
- Guardar `.mkv` sobre el mismo `.mkv` abierto: se escribe a un temporal y se reemplaza al terminar (se suelta el archivo).
- Falla FFmpeg al guardar: aviso y no se cierra la ventana aunque se haya pedido cerrar.
- `.firuedit` con tramos que faltan: los dibujos de esos tramos se pierden, el resto se abre.

## Fuera de alcance
Ver `REQUISITOS-3.2.md`.
