# SPEC: girar/espejar por tramo, asistente de primera ejecución y «Acerca de» (3.0 beta)

Requisitos: REQ-B6-01..16 (las notas internas del proyecto), REQ-B7-01..18 (las notas internas del proyecto).
Estado: aprobada por el desarrollador (requisitos cerrados el 28/11/2026). Versión objetivo: 3.0 beta.

## Modelo (decisiones de diseño)
- Cada `Segment` suma `rot` (grados, sentido horario, normalizado a (-180, 180]) y `flip` (espejo horizontal aplicado **antes** de girar).
  Orden de las operaciones de pantalla: girar φ → `rot += φ`. Espejo horizontal de pantalla → `rot = -rot`, `flip = not flip`.
  Espejo vertical = espejo horizontal + 180° → `rot = 180 - rot`, `flip = not flip`.
- Filtro de un tramo (FFmpeg y mpv): `hflip` si `flip`; luego `transpose=1` (90°), `hflip,vflip` (180°), `transpose=2` (-90°) o
  `rotate=…` con relleno negro y caja ampliada (otro ángulo). Después, el ajuste de tamaño de la 1.2 (`fit_filter`).
- Tamaño de la película = tamaño del primer tramo **ya girado** (par). Los demás tramos entran con `fit_filter`.
- Pantalla: si todos los tramos tienen el mismo giro, `vf` = giro + ajuste. Si no, un solo `lavfi` que parte el video en una rama por giro
  distinto y las compone con `overlay=…:enable='between(t,a,b)+…'` (los tiempos son los de la película). Prototipo T-00: verificado en mpv.
- Exportar: el filtro de cada tramo lleva su giro antes del ajuste; con giros no hay copia directa.
- Dibujos: se guardan en el espacio de la película (como hoy). Al cambiar el giro de un tramo, o el tamaño de la película, cada dibujo se
  re-proyecta con la composición «película → original → película nueva» (los trazos se mueven; el texto sólo cambia de punto, no de forma).
- `.firuedit` versión 3: cada tramo guarda `rot` y `flip` sólo si no son 0/falso. Una edición con giros abierta en una versión anterior
  se ve mal porque la versión 2 ignora claves desconocidas; por eso la versión sube a 3 y la 3.0 avisa si el archivo es de una versión más nueva.

## Criterios de aceptación
**Girar y espejar (B)**
- CA-B1: Dado un video de 1 tramo de 320×240, cuando se gira a la derecha, entonces la película pasa a 240×320, se ve girada y se exporta de 240×320.
- CA-B2: Dado un I–O marcado en el medio, cuando se espeja, entonces quedan 3 tramos y sólo el del medio está espejado; Ctrl+Z los vuelve a unir.
- CA-B3: Dado un cabezal en el medio y sin selección, cuando se elige «desde el cabezal hasta el final», entonces sólo se gira desde ahí.
- CA-B4: Dado un tramo en 30°, cuando se pide «Ángulo… 10», entonces queda en 40°. Dado 0° o 360°, no cambia nada ni deja un paso de deshacer.
- CA-B5: Dos espejos horizontales seguidos dejan el tramo sin espejo y los tramos vecinos se unen.
- CA-B6: Dados tramos con distinto giro, la pantalla muestra a cada uno con el suyo (cuadros comparados con FFmpeg) y el archivo exportado también.
- CA-B7: Un dibujo en un cuadro sigue pegado a la imagen después de girar; su texto queda derecho. Ctrl+Z restaura giro y dibujo juntos.
- CA-B8: Guardar y abrir el `.firuedit` conserva los giros; una edición vieja abre sin giros. La recuperación también los conserva.
- CA-B9: Con giro mixto y «preguntar», si cambia el tamaño de la película pregunta (seguir al primer tramo / mantener); con «no volver a preguntar» no pregunta.
- CA-B10: Los atajos de girar/espejar existen en Preferencias → Atajos y se pueden cambiar; los de fábrica son Ctrl+R, Ctrl+Shift+R, Ctrl+H, Ctrl+Shift+H.
- CA-B11: Los tramos de imagen también se giran. Copiar/cortar/pegar llevan el giro.
**Asistente (A)**
- CA-A1: Sin `estado.json` se abre el asistente; con `estado.json` (también migrado) no, y aparece el aviso una sola vez.
- CA-A2: «Saltar» o Esc marca el asistente como hecho y no cambia ninguna preferencia.
- CA-A3: Cada tarjeta de uso deja marcados los valores de la tabla de REQ-B6; «Siguiente» los guarda en sus claves y no toca los atajos.
- CA-A4: Cambiar el idioma en la primera pantalla cambia los textos del asistente y la preferencia.
- CA-A5: El recorrido avanza al hacer cada acción y el clip de práctica no queda en «Recientes».
- CA-A6: Un archivo recibido durante el asistente se abre al terminar. Los atajos esenciales muestran los atajos actuales.
- CA-A7: Ninguna cadena nueva queda sin traducir (es/en).
**Acerca de (C)**
- CA-C1: Versión «3.0 beta», autoría con los dos nombres, hora con la zona, y los botones Copiar información, Tutorial, Licencias y créditos y Carpeta de preferencias.

## Fuera de alcance
Ver los documentos de requisitos. Además: actualizador interno (el instalador `.exe` ya actualiza), Mac/Linux.
