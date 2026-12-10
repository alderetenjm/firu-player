# Requisitos — Firu Player 3.4 beta

Última actualización: 2026-12-06. Origen: feedback del usuario sobre la 3.3 beta (WhatsApp 04/12, audio WA0062,
`actividad.log` de la prueba repetida, videos de ejemplo) y respuestas del usuario del 06/12 (1A 2B 3B 4B 5B), pasadas
por Juan Manuel. Análisis: las notas internas del proyecto.

| ID | Tipo | Prioridad | Requisito | Origen | Estado |
|----|------|-----------|-----------|--------|--------|
| REQ-E1-01 | bug | alta | **Sincronía con loop.** Después de Ctrl+Enter, las ventanas siguen sincronizadas vuelta tras vuelta: cada una loopea sola, y Firu corrige la que se corre más de un cuadro respecto de la ventana de referencia. Se prioriza que el loop no se frene nunca; un saltito o un corte de audio corto al corregir es aceptable. Una ventana sale del grupo si se la pausa, se le da play/pausa sola, se mueve su barra, se pasa de cuadro o se entra al modo dibujo. | `actividad.log` 04/12 18:37 (8–10 cuadros perdidos por vuelta, ±1 por ventana); el usuario 06/12 «5B» | aprobado |
| REQ-E1-02 | bug | media | **Ventana nueva en cascada.** Una ventana que se abre al lado de otra queda en cascada con la última abierta: no salta al centro cuando el video termina de cargar. Sólo se acomoda si se sale de la pantalla. La primera ventana se sigue centrando. | El usuario audio WA0062 (04/12) | aprobado |
| REQ-E1-03 | cambio | media | **Duración de la nota en el panel de notas**: un solo número para todas (la misma preferencia `note_frames`), en un control chico dentro del panel. Sigue también en Preferencias → Edición. | El usuario 04/12 (no la encontró); 06/12 «1A» | aprobado |
| REQ-E1-04 | cambio | alta | **Paleta de dibujo afuera del video.** La paleta pasa a una franja a la izquierda del video (no lo tapa). Arranca cerrada cada vez que se entra al modo dibujo; se abre con la flechita del borde izquierdo. Al abrirla, la ventana crece hacia la izquierda y el video no se achica ni se mueve (si está pegada al borde de la pantalla, se corre lo necesario). En pantalla completa o maximizada, la franja le quita ancho al video. | El usuario 04/12; 06/12 «2B» | aprobado |
| REQ-E1-05 | cambio | alta | **Flechitas laterales.** Borde izquierdo: abre/cierra la paleta; si se toca en modo video, entra al modo dibujo con la paleta abierta. Borde derecho: abre/cierra el panel de notas (reemplaza al botón «Notas» de la botonera de arriba; N y el menú siguen). Aparecen sólo al acercar el mouse al borde del video o al estar sobre las barras de botones; no son minúsculas. Apuntan hacia donde se mueve el panel. | El usuario 04/12 (captura de Blender); 06/12 «3B», «4B» | aprobado |
| REQ-E1-06 | cambio | media | **Bitácora de 20 sesiones.** `actividad.log` es la sesión actual; las 20 anteriores quedan en `actividad.anteriores.log` (tope 8 MB, se tiran las más viejas). `errores.log` marca cada inicio con fecha y versión y, si al arrancar pasa 4 MB, se queda con los últimos 2 MB. | Juan Manuel 04/12 18:26 (la prueba del usuario se pisó) | aprobado |
| REQ-E1-07 | cambio | baja | Versión «3.4 beta». | propuesta 04/12, Juan Manuel 06/12 «empezá a compilar» | aprobado |

## Supuestos
- [SUPUESTO] La corrección de la sincronía primero ajusta un poco la velocidad de la ventana corrida (hasta ±8 %, sin
  salto) y, si la diferencia es grande (8 cuadros o más), salta al cuadro de la referencia. No se corrige cerca del
  punto de loop (lo que tarda el salto del loop no es un desfase).
- [SUPUESTO] Sólo se sincronizan ventanas con la misma velocidad elegida y, si loopean, con un tramo del mismo largo.
- [SUPUESTO] La ventana de referencia es la que estaba activa al apretar Ctrl+Enter; si se la pausa, el grupo se
  deshace.
- [SUPUESTO] Menú Dibujos → «Herramientas de dibujo» (sin atajo de fábrica) abre/cierra la paleta, para quien prefiera
  el teclado.

## Fuera de alcance
- Achicar la pausa propia del loop de mpv (8–10 cuadros en la PC del usuario): no se puede medir acá.
- Firma del `.exe`.
