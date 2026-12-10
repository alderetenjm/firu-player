# SPEC: sincronía con loop, ventana en cascada, paneles con flechita, duración de la nota, bitácora (3.4 beta)

Requisitos: REQ-E1-01..07 (`docs/requisitos/REQUISITOS-3.4.md`). Estado: aprobada (respuestas del usuario 06/12 vía Juan
Manuel).

## Comportamiento
- **Grupo de sincronía** (`firuplayer.py`, `SYNC`, `sync_start`, `sync_forget`, `_sync_tick`):
  - `play_all_windows` arranca todas como antes y después crea el grupo (ventanas, referencia) y un `QTimer` de
    200 ms. Reemplaza a `_resync`.
  - En cada vuelta del timer, para cada ventana del grupo (no la referencia): fase = posición − inicio del loop
    (selección o película entera); diferencia `d` = fase de la ventana − fase de la referencia, en cuadros, llevada a
    ±medio loop si las dos loopean un tramo del mismo largo (±1,5 cuadros).
  - No se mide si alguna está saltando (`seeking`) o a menos de 0,35 s del inicio o 0,15 s del final del loop.
  - |d| ≥ 8 cuadros (≥ 3 en los primeros 2 s, como hacía `_resync`): salto exacto al tiempo de la referencia (+ 0,1 s) y 1 s sin medir esa ventana.
    1,5 ≤ |d| < 8: velocidad = elegida × (1 − 0,03·d), limitada a ±8 %. |d| < 0,5: vuelve a la velocidad elegida.
  - Sale del grupo (y vuelve a su velocidad): pausa, `toggle_play`, `frame_step`, `_scrub_start`, saltar a un dibujo,
    modo dibujo, recargar la película, cerrar. Si sale la referencia o queda sola, el grupo se deshace.
  - Bitácora: «sincro: grupo de N», «sincro: salto … cuadros», «sincro: ajuste de velocidad …» (como mucho una vez
    por segundo y ventana), «sincro: sale …».
- **Cascada** (`new_window`, `_fit_window_to_video`): la ventana creada al lado de otra queda marcada `_cascaded`;
  al ajustarse al video conserva su esquina de arriba a la izquierda y sólo se mete adentro de la pantalla.
- **Paleta en franja** (`_left_extra`, `_set_palette_open`, `_layout_stage`): `palette_open` (False al crear la
  ventana y cada vez que se sale del modo dibujo). La franja (paleta dentro de un `QScrollArea`) ocupa a la izquierda
  el ancho de la paleta si `draw_mode and palette_open`; el video, la barra de abajo y la capa de dibujo empiezan a
  la derecha de la franja. Al cambiar el ancho de la franja (abrir/cerrar, entrar/salir del modo dibujo) con la
  ventana normal, se mueve `x` y se cambia el ancho en la misma cantidad (el video queda quieto), sin pasarse del
  borde izquierdo de la pantalla.
- **Flechitas** (`EdgeTab`, `_edge_hover`): dos botones de 22×64, hijos del escenario, con «‹»/«›». Izquierda: en el
  borde izquierdo del video; derecha: en el borde derecho del video. Visibles si hay película y el mouse está dentro
  de la ventana y a menos de 56 px de ese borde del video, o sobre la barra de arriba o la de abajo, o sobre la
  flechita. Se revisa en `_refresh_ui` cada ~160 ms.
  - Apuntan hacia donde se va a mover el panel: izquierda «‹» para abrir y «›» para cerrar; derecha «›» para abrir
    y «‹» para cerrar.
  - Clic izquierda: en modo video → `palette_open = True` + modo dibujo; en modo dibujo → abre/cierra la paleta.
    Clic derecha: `toggle_notes`.
  - La botonera de arriba ya no tiene «Notas». Menú Dibujos → «Herramientas de dibujo» (checkable).
- **Duración de la nota en el panel** (`NotesPanel.frames`, señal `frames_changed`): `QSpinBox` 1..300 en una fila
  «Al exportar, cada nota dura [n] cuadros», con la aclaración de VLC en el tooltip. Guarda `note_frames`, llama a
  `apply_note_frames()` y actualiza el número en los paneles de todas las ventanas.
- **Bitácora** (`diagnostico.archive_session`, `trim_errors_log`): ver REQ-E1-06.

## Criterios de aceptación
- CA-1 (REQ-E1-01): con 2 ventanas en loop agrupadas por Ctrl+Enter, si una se atrasa 3 cuadros, al rato su velocidad
  sube y la diferencia baja a menos de 1,5 cuadros; si se atrasa 20, salta. · `prueba_34`.
- CA-2 (REQ-E1-01): `_sync_tick` no corrige cerca del punto de loop; la diferencia circular de una ventana en el
  cuadro 2 contra la referencia en el 158 de 160 es +4, no −156. · `prueba_34` (funciones puras).
- CA-3 (REQ-E1-01): pausar una ventana o darle play/pausa la saca del grupo con su velocidad elegida; pausar la
  referencia deshace el grupo. · `prueba_34`.
- CA-4 (REQ-E1-02): con una ventana corrida a un costado, la nueva (en cascada con ella) no termina centrada: queda en
  la esquina en cascada; la primera sí se centra. · `prueba_34`.
- CA-5 (REQ-E1-03): el panel de notas tiene el número; cambiarlo cambia `note_frames` y `edicion.NOTE_FRAMES` y el
  número del panel de las otras ventanas. · `prueba_34`.
- CA-6 (REQ-E1-04): al entrar al modo dibujo la paleta está cerrada; al abrirla con la flechita, la franja aparece a la
  izquierda, el video no cambia de tamaño ni de lugar en la pantalla, y la paleta no se superpone al video; al salir
  del modo dibujo, la ventana vuelve a su lugar y la paleta queda cerrada para la próxima. · `prueba_34`.
- CA-7 (REQ-E1-05): las flechitas están ocultas con el mouse en el centro del video y visibles cerca de cada borde y
  sobre las barras; clic en la izquierda en modo video entra al modo dibujo con la paleta; clic en la derecha abre y
  cierra las notas; la botonera ya no tiene «Notas». · `prueba_34`.
- CA-8 (REQ-E1-06): `prueba_bitacora` 14/14.
- CA-9 (REQ-E1-07): Acerca de dice 3.4 beta. · `prueba_acerca`.
- Sin regresiones: todas las pruebas existentes (las que suponían la paleta visible al entrar al modo dibujo se ajustan).

## Casos borde
- Ventana maximizada o en pantalla completa: abrir la paleta no la mueve; el video pierde ese ancho.
- Ventanas de distinto largo o una sin loop: se sincronizan sin llevar la diferencia a ±medio loop; si la referencia
  terminó (sin loop), el grupo se deshace.
- Velocidad elegida distinta: esa ventana no se corrige.

## Fuera de alcance
Ver `REQUISITOS-3.4.md`.
