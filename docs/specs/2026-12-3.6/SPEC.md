# SPEC: FiruPlayer 3.6 beta

Requisitos: REQ-36-A1..G1 (`docs/requisitos/REQUISITOS-3.6.md`). Estado: aprobada (Juan Manuel 14/12, plan de la 3.6).
Orden de trabajo: A → B → E → C → D → F.

## A. Notas y modo dibujo (`dibujo_vista.py`, `firuplayer.py`)
- **A1.** `NotesPanel.eventFilter` (ShortcutOverride y KeyPress del recuadro): si la tecla (con sus modificadores) es
  una de `shortcut_keys("modo_dibujo")` o es Tab/Shift+Tab, se acepta el ShortcutOverride, y en el KeyPress: `flush()`,
  se saca el foco y se emite `toggle_draw = Signal()`, que la ventana conecta a `toggle_draw_mode`. El recuadro deja
  de usar `setTabChangesFocus`. El panel recibe las teclas con `keys_for_draw` (función que devuelve las del atajo).
- **A2.** Enter o Intro sin Shift (y sin Ctrl/Alt): `flush()` y saca el foco. Shift+Enter: renglón nuevo (lo normal del
  recuadro).
- **A3.** `dur_clip` dice «Hasta el final» (en inglés «Until the end»).
- **A4.** `PlayerWindow.draw_warning(why)`: según `pref("draw_warn", "todo")`: `"todo"` → `QApplication.beep()` +
  `DrawWarnBar.show_bar()`; `"sonido"` → sólo el sonido; `"nada"` → nada. Siempre deja una línea en la bitácora.
  - `DrawWarnBar` (hija de `stage`, arriba y al ancho del video): «Estás en modo dibujo», botón «No volver a mostrar»
    (guarda `draw_warn="sonido"`) y X. Baja con una animación de 150 ms y se esconde sola a los 3 s.
  - Se llama desde `copy`, `cut`, `delete` y `paste` en modo dibujo cuando no hacen nada.
  - Preferencias → Edición → grupo «Modo dibujo»: «Cuando algo no se puede en modo dibujo» (Sonido y barrita / Sólo
    sonido / Nada).
- **A5.** `DrawLayer.paintEvent`, con `active`: según `pref("draw_mark", "borde")`: `"borde"` → rectángulo rojo de
  2 px dentro del borde de la imagen visible (la intersección de `video_rect()` con la capa); `"punto"` → círculo rojo
  de 10 px a 12 px de la esquina de arriba a la derecha; `"nada"` → nada. Preferencias → Edición → «Modo dibujo»:
  «Marca en el video» (Borde rojo / Punto rojo en una esquina / Nada). La marca sólo existe en la capa (no en
  `render_stack`), así que no se exporta.
- **A6.** La fila del mínimo: el texto en su propio renglón con `wordWrap`, y el número en el renglón de abajo.

## B. Copiar y pegar (`firuplayer.py`)
- **B1.** `paste()` en modo video con `sel=(a,b)`: `doc.change(doc.with_inserted(a, fresh) sobre doc.without(a, b))`,
  un solo `change` (un paso de deshacer). Los dibujos copiados se agregan como en la 3.5. Después de pegar (con o sin
  tramo) `sel = None` y el cursor queda en el primer cuadro pegado.
- **B2.** `DRAW_CLIPBOARD` pasa a ser `{"range": bool, "items": [(desplazamiento, Dibujo)]}`.
  - `copy()` en modo dibujo con `sel`: cuadros globales `[ka, kb)` del tramo; por cada `(inicio, fin, clave, d, iv)` de
    `drawing_spans()` con `ka <= inicio < kb`: `(inicio − inicio del primero, d con cuadros = min(fin, kb) − inicio y
    sin «hasta el final»)`: al pegar, el primero cae en el cuadro actual y los otros con la misma separación. Sin `sel`: `{"range": False, "items": [(0, dibujo del cuadro)]}` (como la 3.5).
  - `paste()` en modo dibujo con `range`: por cada item, el cuadro `k = actual + desplazamiento` (si `k` pasa el final,
    se saltea); clave `key_at_frame(k)`; si ya hay un dibujo en esa clave, `junto_con`. Todo en un `change_drawings`.
    Sin `range`: como la 3.5 (se suma al dibujo que se edita en el cuadro).
  - `cut()`/`delete()` en modo dibujo con `sel`: borran los dibujos que empiezan en el tramo (`cut` copia antes).
- **B3.** `trace()` en `copy`, `cut`, `paste`, `delete`, `undo`, `redo`, con «modo dibujo»/«modo video», el tramo
  (`cuadros a–b`) y `_where()`. `_where()` usa el nombre del `.firuedit` si la película se abrió o guardó como edición.

## E. Exportar en segundo plano (`exportar.py` nuevo, `firuplayer.py`)
- `ExportQueue` (uno solo, `EXPORTS`): `add(job)`; corre de a uno, en orden. `job`: ventana, ffmpeg, argumentos,
  duración, salida, `on_success`, `success_message`, `on_fail`. `running`, `waiting` (lista), `fraction`, señales
  `changed` y `finished(job, ok)`. `cancel(job)`: mata FFmpeg (o lo saca de la fila), borra el archivo a medias.
  `run_export(...)` (misma firma) crea el job y lo pone en la fila.
- `ExportProgress` (no modal): título «Exportando — nombre», texto del avance y lo que falta, el perrito
  (`DogRunner`), «(N en fila)» si hay más, botones «Seguir en segundo plano» (la esconde) y «Cancelar» (cancela). La X
  pregunta «Todavía se está exportando «nombre» (42 %). ¿Qué querés hacer?» con «Seguir en segundo plano», «Cancelar
  exportación» y «Volver». Al terminar se cierra sola.
- Ventana: mientras corre su exportación, el título es «Exportando 42 % · nombre» («(1 en fila)» si hay más), y abajo
  del video una franja (`ExportStrip`, 22 px) con la barrita naranja y el perrito. Se va al terminar.
- `closeEvent` de una ventana con exportaciones suyas (corriendo o en fila): después de lo de cambios sin guardar,
  pregunta lo mismo que la X del progreso. «Seguir en segundo plano»: la ventana se esconde (no se cierra) y se cierra
  sola cuando terminan sus exportaciones. «Cancelar exportación»: cancela las suyas y se cierra. «Volver»: no se cierra.
- Si no queda ninguna ventana a la vista y hay exportaciones, aparece el ícono junto al reloj (`QSystemTrayIcon`,
  cuando el sistema lo tiene) con «FiruPlayer: exportando 42 %». Al terminar todo, la ventanita de siempre («Listo…»
  o «Falló…») y el programa se cierra.
- **E2.** `DogRunner`: pinta la barra (gris de fondo, naranja hasta la fracción), el triángulo blanco con borde naranja
  en la punta y el perrito (`perro.png`) detrás, con un saltito de 2 cuadros. `QTimer` de 100 ms que corre sólo
  mientras hay una exportación y el widget se ve.

## C. Sonido (`sonido.py` nuevo, `firuplayer.py`, `edicion.py`)
- **C1.** `pref("vol_max", 150)` ∈ {150, 200, 300}: rango de la barrita y `volume-max` de mpv. La barrita pinta verde
  hasta 100 y naranja arriba de 100 (estilo propio). ↑/↓ y la rueda llegan hasta el tope.
- **C2.** `pref("eq") = {"on": bool, "bands": [10 × dB], "preamp": dB, "simple": bool}`. Bandas 60, 170, 310, 600 Hz,
  1, 3, 6, 12, 14, 16 kHz; −20..+20 dB. `eq_filter(eq)` → cadena de `equalizer=f=F:t=o:w=1:g=G` (sólo las bandas ≠ 0)
  más `volume=PdB` si hay preamp; `''` si está apagado o plano. Modo simple: graves = bandas 0–2, medios = 3–5,
  agudos = 6–9 (mover uno pone ese valor en sus bandas). `EqDialog` (Sonido → «Ecualizador y desfase…», no modal, una
  sola para todas las ventanas): casilla «Simple», sliders, presets, «Plano» (todo a 0), «Apagar»/«Prender» (no pierde
  el ajuste). Mover algo lo prende. Se aplica en vivo a todas las ventanas (`af` de mpv, también el reproductor del
  arrastre).
- **C3.** `pref("audio_delay", 0)` (general) y `Doc.audio_delay` (ms, este archivo), ±5000. mpv: `audio-delay =
  (general + archivo)/1000`. Al arrastrar y cuadro a cuadro, el reproductor del arrastre toca desde `t − desfase`.
  `.firuedit`: clave `desfase_audio` (sólo si ≠ 0). Cambiar el del archivo marca la película como modificada.
- **Exportar.** `sound_opts(...)` → `{"volume": %, "eq": filtro, "delay": ms}`. Antes de exportar (presets, Más
  formatos, WhatsApp) y sólo si el video lleva audio y hay algo: una ventanita con casillas «Subir el volumen
  (150 %)», «Con ecualizador» y «Con el desfase de este archivo (+120 ms)», cada una sólo si corresponde. De fábrica,
  la última elección (volumen y ecualizador desmarcados la primera vez; desfase marcado). `export_args_opts(...,
  sound=...)` agrega después del concat: `adelay=D:all=1` (D > 0) o `atrim=start=−D/1000,asetpts=PTS-STARTPTS` (D < 0),
  el ecualizador, `volume=V/100`, y `apad,atrim=duration=largo` (el largo no cambia). Guardar `.mkv`: sólo el desfase.

## D. Recortar bordes (`edicion.py`, `recorte.py` nuevo)
- `Doc.crop: tuple[int, int, int, int] | None` (izquierda, derecha, arriba, abajo, en píxeles de la película).
  `full_size()` = lo que antes era `frame_size()`; `frame_size()` = el tamaño ya recortado. `crop_filter()` →
  `crop=W':H':izq:arriba`. `screen_filter()` lo suma al final; `export_args_opts` recorta `[vc]` antes de los dibujos.
  `plain_movie()` es False con recorte.
- `crop_values(W, H, l, r, t, b)` deja todo en rango, par, y al menos 16 × 16. `crop_for_ratio(W, H, rw, rh)` da el
  recorte centrado más grande con esa proporción.
- `Doc.change_crop(crop)`: un paso de deshacer (`_snapshot` guarda el recorte); los dibujos se pasan de la película
  vieja a la nueva: `x' = (x·W₀ + l₀ − l₁)/W₁`, `y' = (y·W₀ + t₀ − t₁)/W₁` (y el grosor por `W₀/W₁`).
- `change_transform` usa `full_size()`; si el tamaño de la película cambia, el recorte se quita (los dibujos se
  acomodan igual).
- `.firuedit`: `"recorte": [izq, der, arriba, abajo]` (versión 6 si hay recorte); al abrir, uno inválido se ignora.
  `.mkv`: el recorte se aplica a la imagen (recomprime) y al volver a abrir no hay recorte.
- `CropDialog`: cuatro números (px), dos candaditos (🔒 arriba = abajo, izquierda = derecha; cerrado, cambiar uno copia
  el valor al otro), botones 1:1, 4:5, 9:16, 16:9 y «Sin recorte», el tamaño que queda. Vista en vivo: cambia el `vf`
  de mpv (sin tocar el documento); Aceptar → `change_crop`; Cancelar vuelve como estaba.

## F. Íconos
- `icono.ico` (16, 24, 32 con la cabeza; 48, 64, 128, 256 con el cuerpo) e `icono.png` (256) del perrito nuevo;
  `perro.png` (el perrito sin triángulo, 96 px de alto) para la animación. La ventana usa `icono.ico` si está (Qt elige
  la cabeza en los tamaños chicos). El instalador y el `.exe` usan `icono.ico` (ya era así).

## Criterios de aceptación
- **CA-A1** Con el foco en la nota, Tab: la nota queda guardada, sin tabulador, el foco sale y el modo cambia. Con el
  atajo cambiado a F2, F2 hace lo mismo.
- **CA-A2** Enter guarda y saca el foco; Shift+Enter deja dos renglones.
- **CA-A3** La casilla dice «Hasta el final».
- **CA-A4** En modo dibujo, Supr sin dibujo: suena (beep) y se ve la barrita; se esconde sola; «No volver a mostrar»
  deja `draw_warn="sonido"` y ya no aparece la barrita.
- **CA-A5** En modo dibujo hay píxeles rojos en el borde de la imagen (borde) o en la esquina (punto); fuera de modo
  dibujo no; un video exportado en modo dibujo no tiene la marca.
- **CA-A6** El texto del mínimo entra entero en el panel.
- **CA-B1** Copiar 5 cuadros, marcar otros 10 y pegar: la película tiene 10 − 5 cuadros menos, lo pegado está donde
  empezaba el tramo, nada queda marcado, y un Ctrl+Z vuelve todo.
- **CA-B2** En modo dibujo, tramo con 2 dibujos (cuadros 10 y 14): Ctrl+C y Ctrl+V en el cuadro 30 de otra ventana →
  dibujos en 30 y 34 con sus notas; la película no cambia de largo.
- **CA-B3** La bitácora tiene «copiar», «pegar», «deshacer» con el modo y el tramo, y el nombre del `.firuedit`.
- **CA-C1** El volumen llega a 150 (de fábrica) y con la preferencia a 300; mpv tiene `volume-max` igual; exportar con
  «Subir el volumen» sube el nivel del audio (medido con `volumedetect`).
- **CA-C2** `eq_filter` da la cadena esperada; plano/apagado da `''`; el modo simple mueve sus bandas; mover una banda
  prende el ecualizador; en vivo el `af` de mpv lo tiene; exportar «Con ecualizador» cambia el audio (graves −20 dB
  bajan el nivel de un tono de 60 Hz).
- **CA-C3** El desfase de mpv es la suma; se guarda en el `.firuedit` y se lee; exportar con +500 ms deja silencio al
  principio y el mismo largo.
- **CA-D1** `crop_values` y `crop_for_ratio` dan valores pares, en rango y con la proporción pedida; el video
  exportado mide lo recortado; un dibujo en un punto de la imagen sigue en el mismo punto de la imagen (pixel rojo); el
  recorte se guarda en el `.firuedit`, se deshace con un Ctrl+Z, y los candaditos copian el valor.
- **CA-E1** Mientras exporta, la ventana no está bloqueada (el progreso no es modal), el título dice «Exportando N %»
  y se ve la franja; dos exportaciones van en fila (la segunda arranca cuando termina la primera); cerrar el progreso y
  elegir «Seguir en segundo plano» sigue exportando; «Cancelar exportación» la corta y borra el archivo; cerrar la
  ventana con «Seguir» la esconde y termina el archivo.
- **CA-E2** Mientras exporta el perrito cambia de cuadro (timer activo, ~10 por segundo); al terminar el timer se para.
- **CA-F1** `icono.ico` tiene los 7 tamaños; la ventana tiene ícono; el instalador se arma con el ícono nuevo.
- **CA-G1** «3.6 beta» en Acerca de y en el nombre del instalador.

## Lo que no se puede probar acá
El sonido de Windows y cómo suena el ecualizador o el 300 %; el ícono junto al reloj de Windows; la animación en la
placa vieja; que el antivirus no se queje del `.exe` con el ícono nuevo.
