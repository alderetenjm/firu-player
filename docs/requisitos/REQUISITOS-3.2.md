# Requisitos — Firu Player 3.2 beta

Última actualización: 2026-11-30. Origen: feedback del usuario sobre la 3.1 beta (WhatsApp 30/11, 01:14–03:47, audios
WA0008, WA0016–WA0018, WA0027) y decisiones de Juan Manuel. Análisis completo: las notas internas del proyecto.

| ID | Tipo | Prioridad | Requisito | Origen | Estado |
|----|------|-----------|-----------|--------|--------|
| REQ-C1-01 | bug | alta | Las notas como subtítulo no deben provocar rayitas en Firu Player: mpv no dibuja subtítulos; Firu muestra el texto con su propio rótulo. | El usuario 01:14 «se pone con rayitas… parecería que está relacionado a los subtítulos»; Juan 03:47 «1 a, rápido y fácil» | aprobado |
| REQ-C1-02 | bug | alta | La nota-subtítulo empieza en el mismo cuadro que su dibujo en Firu, mpv y VLC. | El usuario 01:52 «el subtítulo aparece 1 frame antes que el dibujo»; Juan 03:47 «sistema universal» | aprobado |
| REQ-C1-03 | cambio | baja | El subtítulo de una nota dura un cuadro. | Juan 03:47 «c, … que se vea sólo un frame» | aprobado (sin cambios) |
| REQ-C1-04 | bug | media | El `.txt` de notas se lee bien en el Bloc de notas (sin «â€”») y no repite el número de cuadro: «Frame N — tiempo — nota». | El usuario 01:15 / 01:42 | aprobado |
| REQ-C1-05 | nuevo | media | Además del `.txt`, un `.srt` para cargar las notas como subtítulo en otro reproductor. Elegible al exportar (.txt y .srt / sólo .txt / sólo .srt), con «Recordar» y en Preferencias. | El usuario 01:42, Juan WA0008 | aprobado |
| REQ-C1-06 | bug | alta | El clic que activa una ventana inactiva no reproduce (en Windows pasaba siempre). | El usuario 01:22 y 01:43 «pasa siempre» | aprobado |
| REQ-C1-07 | nuevo | alta | Guardar (Ctrl+S) y Guardar como…: dos formatos. `.firuedit` = edición liviana que apunta a los originales, ahora con dibujos y notas. `.mkv` = un solo archivo con video, dibujos y notas editables. | Juan 02:20–03:29, el usuario WA0027, confirmado 03:38 | aprobado |
| REQ-C1-08 | nuevo | alta | Sólo dibujos/notas (video entero sin cortes ni giros) → `.mkv` sin preguntar el formato, copiando el video sin recomprimir. Con cortes, uniones o imágenes → pregunta Edición (de fábrica) / Video con dibujos, con «Recordar» y en Preferencias. | El usuario WA0027 | aprobado |
| REQ-C1-09 | cambio | alta | La primera vez siempre pregunta dónde y con qué nombre; nunca usa sólo el nombre del original (de fábrica «nombre (dibujos).mkv»). Después Ctrl+S guarda en el mismo archivo; un `.mkv` con cortes nuevos vuelve a preguntar. | Juan 03:29 | aprobado |
| REQ-C1-10 | cambio | alta | Al cerrar con cambios (cortes o dibujos): «Hiciste cambios. ¿Querés guardarlos?» Guardar / No guardar / Cancelar. Reemplaza el aviso «dibujos sin exportar». | Juan 02:45 | aprobado |
| REQ-C1-11 | cambio | media | Abrir el video original muestra el video limpio. Abrir un `.mkv` de Firu carga sus dibujos y notas editables. | Juan 02:50 | aprobado |
| REQ-C1-12 | cambio | media | Se saca «Sobrescribir el video original» (menú, Ctrl+Shift+S pasa a «Guardar como…», Preferencias). | Juan 03:15, el usuario 03:38 | aprobado |
| REQ-C1-13 | cambio | media | Recuperación tras cierre forzado: se mantiene; «Descartarlos» no borra al instante (7 días en `recuperar/descartados`). | Juan 02:50 | aprobado |
| REQ-C1-14 | cambio | baja | Versión «3.2 beta». | Juan 03:51 | aprobado |

## Supuestos
- [SUPUESTO] Exportar un video con dibujos quemados ya no cuenta como «guardado»: al cerrar igual pregunta si guardar.
- [SUPUESTO] La recompresión del `.mkv` con edición usa H.264 casi sin pérdida (crf 12) y audio FLAC.
- [SUPUESTO] El rótulo del subtítulo no se muestra en un `.mkv` de Firu (las notas ya vienen como dibujos editables).
- [SUPUESTO] La etiqueta del `.txt` sigue el idioma del programa («Frame» en inglés, «Cuadro» en español).

## Fuera de alcance
- Registro de cambios de notas y deshacer guardado (descartado por el usuario, WA0016).
- Guardado automático y carga automática junto al video (idea de WA0017/18, reemplazada).
- Opciones B (dibujos quemados + original) y C (paquete con originales).
- Diagnóstico de la placa de video del usuario.
