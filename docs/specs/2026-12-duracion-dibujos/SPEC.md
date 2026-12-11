# SPEC: duración de los dibujos y sincro que aprende (3.5 beta)

Requisitos: REQ-F1-01..11 (`docs/requisitos/REQUISITOS-3.5.md`). Estado: aprobada (Juan Manuel 11/12, con el OK del
usuario al diseño).

## Modelo (`dibujos.py`, `edicion.py`, sin Qt)
- `Dibujo` gana `cuadros: int = 1` (1..9999) y `hasta_fin_clip: bool = False`, con `con_duracion(n, fin)`.
  `junto_con` conserva la duración del dibujo que recibe.
- La clave sigue siendo `(uid del tramo, cuadro n en el original)`.
- `Doc.long_mode` (clase, preferencia `long_cuts`): `"imagen"` (de fábrica) o `"cuadros"`.
- `Doc.drawing_intervals(key, d) -> [(a, b)]`, cuadros globales `[a, b)` donde se ve el dibujo:
  - `"imagen"`: por cada tramo con ese uid, la intersección de sus cuadros del original con `[n, n+N)`
    (`[n, ∞)` si `hasta_fin_clip`), llevada a cuadros globales. Lo borrado no se ve; si se borró el primer cuadro,
    arranca en el primero que queda.
  - `"cuadros"`: el primer cuadro global `a` que cae en `[n, n+N)` de ese uid; el intervalo es `[a, min(a+N, total))`.
    Con `hasta_fin_clip`, igual que `"imagen"`.
  - Intervalos contiguos se unen. Sin cuadros visibles: `[]`.
- `Doc.visible_drawings()` devuelve `(inicio, clave, dibujo)` con el inicio = primer cuadro visible (antes: el cuadro
  de la clave), ordenado por inicio.
- `Doc.drawing_spans()` devuelve `(inicio, fin, clave, dibujo, intervalos)` ordenados.
- `Doc.drawings_at(k)` devuelve los `(clave, dibujo)` que se ven en el cuadro k, del que empieza antes al que empieza
  después (el último queda encima).
- `Doc.edit_key(k)`: la clave del de arriba de `drawings_at(k)`; si no hay ninguno, `key_at_frame(k)`.

## Interfaz
- **Panel de notas** (`NotesPanel`): debajo del recuadro de la nota, una fila «Dura [N] cuadros ☐ Todo el clip»
  (`dur_frames`: QSpinBox 1..9999, `dur_clip`: QCheckBox). Con «Todo el clip» marcado el número se desactiva y muestra
  cuántos cuadros cubre. Señal `duration_changed(clave, n, fin)`. Sin dibujo en el cuadro, la fila se desactiva.
  - Si con `"imagen"` el dibujo se ve menos cuadros que los suyos, al lado dice «(N en el original)» y el número
    muestra los que se ven. Cambiar el número escribe la duración en el original sumando lo borrado.
  - La lista: un dibujo de más de 1 cuadro dice «cuadros 12–41 · nota» (números de cuadro desde 1, inicio y fin
    visibles). Los de 1 cuadro siguen como antes.
  - La fila de la 3.4 dice «Al exportar, cada nota dura al menos [N] cuadros».
- **Ventana** (`firuplayer.py`): `_draw_key()` usa `edit_key` (dibujar, la nota, la transparencia, borrar, pegar un
  dibujo). La capa (`DrawLayer`) recibe `drawing` (el de arriba) y `below` (los otros), y pinta primero los de abajo,
  cada uno con su transparencia. Cambiar la duración es un paso de deshacer.
- **Línea de tiempo** (`Timeline.spans`): debajo del triangulito de cada dibujo, una raya roja de su largo.
  Ctrl+← / Ctrl+→ (ya existían) saltan al inicio del dibujo anterior/siguiente.
- **Preferencias → Edición**: «Los dibujos largos, al cortar cuadros: Siguen pegados a la imagen / Mantienen su
  cantidad de cuadros» (`long_cuts`, de fábrica `imagen`). Se aplica a `Doc.long_mode` al guardar.

## Copiar, cortar y pegar
- Copiar o cortar guarda los dibujos de los tramos copiados. Al pegar (cada vez), por cada tramo pegado y cada dibujo de su uid viejo que se cruce con sus cuadros del original,
  se crea en el uid nuevo un dibujo desde `max(n, primer cuadro)` con la duración recortada a ese tramo (con
  `hasta_fin_clip` se conserva la marca). Copiar sin cortar también los lleva (Juan Manuel 11/12; cambia REQ-B4-13):
  lo pegado es una copia independiente, con su propio uid.

## Exportar y guardar
- `_build_overlay`: los cuadros globales se parten en tramos donde el conjunto de dibujos visibles no cambia; cada
  tramo es un PNG (los dibujos compuestos, el de arriba al final) con su largo. `overlay["lens"] = {cuadro: largo}`
  y `overlay["starts"]` = inicio de cada dibujo (capítulos).
- `export_args_opts`: cada PNG se ve desde `kmap[a]` hasta `kmap[b−1]` inclusive (sin pisar el siguiente).
- Notas: `srt_text(..., lens)`: cada nota dura `max(largo del dibujo, mínimo)` cuadros, sin pisar la siguiente ni
  pasar el final (`note_end`).
- `.firudibujos` formato 2: cada dibujo con `cuadros` y `hasta_fin_clip`. Se lee el 1 (1 cuadro) y el 2; uno mayor
  se rechaza. Al exportar sólo los dibujos y al guardar `.mkv`, va un dibujo por intervalo visible con su largo;
  `hasta_fin_clip` sólo si el intervalo llega al final de la película.
- `.firuedit` (versión 5 si algún dibujo dura más de 1 cuadro) y recuperación: `cuadros` y `hasta_fin_clip` en cada
  dibujo, con la clave original. Abrir uno de versión 4 sigue andando.

## Sincro (REQ-F1-09)
- `w._sync_lead` (de fábrica 0,1 s): el salto apunta a la referencia + `lead`.
- Después de un salto, la primera medición válida calcula `sync_learn_lead(lead, d, fps) = clamp(lead − d/fps,
  0,1, 1,0)` (d < 0 = sigue atrás → apunta más adelante).
- Si `|d después| ≥ |d antes| − 1`, el salto no ayudó: `w._sync_no_jump` hasta que la diferencia baje de 1,5 cuadros
  o pasen 6 s; mientras tanto se corrige con velocidad aunque la diferencia sea grande (`sync_action`).
- Bitácora: «sincro: aprende … s», «sincro: el salto no ayudó, sigue con la velocidad».

## Instalador (REQ-F1-10)
- El instalador, `armar_windows.ps1` y `arreglar_vulkan.ps1` piden la versión a `https://vulkan.lunarg.com/sdk/latest/windows.txt`
  y prueban, en orden: `…/download/<v>/windows/VulkanRT-X64-<v>-Components.zip`,
  `…/download/<v>/windows/vulkan-runtime-components.zip` y el link «latest» viejo. Se queda con el primero que baje
  un zip con `vulkan-1.dll` de 64 bits.
- Actions (Windows) prueba esa misma búsqueda y avisa si ninguna dirección anda (sin frenar las pruebas).

## Criterios de aceptación
- CA-1 (F1-01): un dibujo con `cuadros=5` en el cuadro 10 se ve en 10..14 y no en 15; el panel tiene la fila y
  cambiarla cambia la duración (un paso de deshacer). · `prueba_35_modelo`, `prueba_35`.
- CA-2 (F1-02): con «Todo el clip», el dibujo cubre hasta el último cuadro de su tramo; si se pega otro video después,
  no lo cubre. · `prueba_35_modelo`.
- CA-3 (F1-03): dibujar en un cuadro cubierto suma el trazo al mismo dibujo (no hay clave nueva); con dos dibujos que
  se pisan, `drawings_at` da los dos, el de arriba es el que empieza después, la capa muestra los dos.
  · `prueba_35_modelo`, `prueba_35`.
- CA-4 (F1-04): `"imagen"`: 10 cuadros con 2 borrados en el medio se ven 8; borrar el primero lo hace arrancar en el
  siguiente; el panel dice «(10 en el original)». `"cuadros"`: se ve 10. La preferencia existe en Edición.
  · `prueba_35_modelo`, `prueba_35`.
- CA-5 (F1-05): cortar 5 cuadros del medio de un dibujo de 20 y pegarlos al principio: lo pegado tiene un dibujo de 5
  cuadros; copiar (sin cortar) 2 cuadros de un dibujo y pegarlos da un dibujo nuevo de 2 cuadros, independiente.
  · `prueba_35`, `prueba_dibujos` (CA-15 ajustada).
- CA-6 (F1-06): la línea de tiempo tiene una raya por dibujo largo; la lista dice «cuadros a–b · nota»; Ctrl+→ va al
  inicio del dibujo siguiente. · `prueba_35`.
- CA-7 (F1-07): el video exportado con un dibujo de 10 cuadros lo tiene en los 10 (píxel rojo) y no en el 11; el .srt
  hace durar la nota 10 cuadros con mínimo 1, y 15 con mínimo 15, sin pisar la siguiente. · `prueba_35`,
  `prueba_35_modelo`.
- CA-8 (F1-08): ida y vuelta de la duración por `.firudibujos` 2, `.firuedit`, recuperación y `.mkv`; un
  `.firudibujos` 1 se lee con 1 cuadro. · `prueba_35_modelo`, `prueba_35`.
- CA-9 (F1-09): `sync_learn_lead(0,1, −12, 30) = 0,5`; tope 1,0 y piso 0,1; con `no_jump`, `sync_action` elige velocidad
  aunque haya 12 cuadros. · `prueba_35_modelo`.
- CA-10 (F1-10): ninguna dirección de Vulkan del instalador usa sólo el «latest» viejo; `chequeo_ps.py` y
  `prueba_instalador` pasan. Lo que baja de verdad sólo se ve en Actions (Windows). · `prueba_instalador`, Actions.
- CA-11 (F1-11): Acerca de dice 3.5 beta. · `prueba_acerca`.
- Sin regresiones: la suite de siempre.

## Casos borde
- Dibujo cuyo cuadro inicial ya no está y ninguno de sus cuadros queda: no se ve y no está en la lista (como antes).
- Dos dibujos que empiezan en el mismo cuadro: no puede pasar con la misma clave; con claves distintas (tramos
  distintos), queda encima el de clave mayor.
- Exportar con otros cps: los largos se llevan con `output_frame_map`, como el inicio.

## Fuera de alcance
Ver `REQUISITOS-3.5.md`.
