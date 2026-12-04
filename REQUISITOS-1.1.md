# Firu Player 1.1 beta — requisitos (audios del 20/11/2026)

Fuente: las notas internas del proyecto. Estado: **confirmado por el usuario y por el desarrollador (21/11).**

## Cambios del 21/11
- **Nombre nuevo: "Firu Player", versión "1.1 beta"** (antes GabyPlayer 1.0 beta).
- Ediciones: se guardan como `.firuedit`; las `.gabyedit` se siguen abriendo.
- Instalador: reemplaza GabyPlayer (lo desinstala) y migra preferencias, loops y recientes de `%APPDATA%\GabyPlayer`.
- Ícono nuevo: opciones A/B/C en la maqueta, falta elegir.
- **REQ-B2-13 (prioridad 1, reemplaza a REQ-B2-02):** ventana sin marco de Windows, como la maqueta: sólo el video; al pasar el mouse aparecen arriba (menú, nombre, flechita de íconos, minimizar/maximizar/cerrar) y abajo (un renglón) flotando sobre el video. Alt fija/suelta las barras (quedan por fuera del video). Arrastrar el video mueve la ventana (clic sin mover = play/pausa; con zoom = pan). Bordes para agrandar. Opción en Preferencias "Usar marco de Windows".
- **Alt: sólo cuenta si se aprieta y se suelta sola.** Alt+F4, Alt+Tab, Alt+Espacio y cualquier otra combinación no deben fijar ni soltar las barras.

| ID | Tipo | Prioridad | Requisito | Origen |
|----|------|-----------|-----------|--------|
| REQ-B2-01 | cambio | **1 (lo primero)** | Barra de abajo en un solo renglón: ◀ ▶ ▶, tiempo, línea de tiempo (no ocupa todo el ancho), velocidades, Loop, Exportar, volumen. | WA0061, WA0082 |
| REQ-B2-02 | cambio | **1** | Barra de íconos de arriba plegable: flechita para desplegar/plegar **y** Ctrl+T. Se recuerda el estado. | WA0061, WA0082, WA0085 |
| REQ-B2-03 | bug | alta | Audio al moverse cuadro a cuadro: suena un pedacito por cuadro y después silencio (no palabras enteras). Preferencias: cantidad en cuadros o segundos, a elección; por defecto 3 cuadros. Arrastre rápido: de corrido como ahora. | WA0069 |
| REQ-B2-04 | nuevo | media | Preferencia: que las flechas ← → también hagan sonar el pedacito. Por defecto apagada. | respuesta del desarrollador |
| REQ-B2-05 | bug | alta | Arrastrar un video sobre la ventana lo inserta **después del cuadro actual** (no al final). Ctrl + soltar sigue abriendo en ventanas aparte. | WA0073 |
| REQ-B2-06 | cambio | media | La miniatura sobre la línea de tiempo se oculta mientras se hace clic y arrastra; al pasar el mouse sin clic sigue apareciendo. | WA0061 |
| REQ-B2-07 | cambio | media | Sacar el reloj de duración total (a la derecha de la línea de tiempo). | WA0061 |
| REQ-B2-08 | nuevo | media | Clic sobre el tiempo alterna timecode ↔ número de cuadro total (desde 1, con los cps del video/edición). Se recuerda la elección. | WA0061, WA0062, WA0070, WA0071 |
| REQ-B2-09 | cambio | media | Timecode corto: las unidades que van según la duración del video (horas/minutos sólo si el video los tiene) y **nunca cero a la izquierda en la primera unidad**: `4:03`, `2:04:01`. | WA0080 + desarrollador |
| REQ-B2-10 | nuevo | media | Control de volumen en la barra de abajo, clic en el parlante = silencio; se recuerda. | WA0062 |
| REQ-B2-11 | cambio | baja | Defaults "más amigables": WhatsApp no abre nada (sólo exporta y copia) y **sin audio al pasar el mouse** por la línea de tiempo. | WA0062, WA0070, WA0084 |
| REQ-B2-12 | ya existe | — | Ctrl+F = pantalla completa (ya está, junto con F y doble clic). | desarrollador |

## Para más adelante
- (Ya no: la ventana sin marco pasó a REQ-B2-13, prioridad 1, tras la maqueta y el audio WA0103.)

## Supuestos
- [SUPUESTO] Edición con videos de distintos cps: el número de cuadro usa los cps de la edición (los del primero), como hoy el timecode.
- [SUPUESTO] Las unidades del timecode se eligen por la duración del video, no por la posición, para que el reloj no cambie de ancho.
