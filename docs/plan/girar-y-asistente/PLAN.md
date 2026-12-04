# PLAN técnico: girar/espejar por tramo, asistente y «Acerca de» (3.0 beta)

## Enfoque
1. **T-00 (hecho, 28/11):** prototipo en mpv con `lavfi` + `split` + `overlay=enable='between(t,a,b)'` sobre un EDL de 3 tramos (giro, giro, espejo).
   Los cuadros de mpv coinciden con los de FFmpeg y la salida mantiene el tamaño del lienzo. Se descartan `video-rotate` global (no es por tramo)
   y los EDL por tramo con filtros (mpv no los tiene).
2. **Modelo (`edicion.py`):** `Segment.rot/flip`, `transform_filter()`, `transformed_size()`, `Doc.transform_scope()`, `Doc.apply_transform()`;
   `_merge` une tramos sólo si el uid y el giro coinciden; `frame_size()` usa el tamaño girado.
3. **Pantalla (`firuplayer.py`):** `_apply_fit()` arma el `vf`: uniforme → filtros planos; mixto → grafo con ramas.
4. **Exportar (`edicion.py`):** el filtro de cada tramo antepone el giro. Sin copia directa si hay giros.
5. **Dibujos:** `Doc.reproject_drawings(old_layout, new_layout)` con matrices; el texto sólo mueve su ancla (en `dibujo_vista.paint_ops`).
6. **Guardado:** `.firuedit` v3, recuperación con `rot/flip`.
7. **UI:** menú Edición → «Girar y espejar», botón en los íconos, atajos con `sid=` fijo, preferencias («Tamaño al girar», «Esquinas»), diálogo «Ángulo…».
8. **Asistente (`bienvenida.py`, Qt):** QDialog de 5 pantallas, perfiles, recorrido con tarjeta flotante transparente a los clics, clip de práctica con FFmpeg
   (`lavfi testsrc2` + `drawtext`/beep), lecciones sueltas, aviso para quien ya usa el programa.
9. **Acerca de:** hecho (`AboutDialog`).

## Riesgos
- Rendimiento del grafo mixto (una rama por giro distinto): medir seek y arrastre. Plan B: aproximar el ángulo libre en pantalla.
- Re-proyección de dibujos: probar con giros de 90° (exacto) y ángulo libre (aproximado a 1 px).
- Un `lavfi` con `enable` largo si hay cientos de tramos: se agrupan tramos contiguos con el mismo giro en un único `between`.

## Alternativas descartadas
- Pre-renderizar los tramos girados a archivos temporales: pesado en disco y tiempo.
- Giro global de mpv: no es por tramo.
