# Requisitos — FiruPlayer 3.6 beta

Última actualización: 2026-12-14. Origen: feedback del usuario sobre la 3.5 beta (11/12: audio y registros), sus
audios viejos (30/11 y 03/12, recorrido de VLC), sus respuestas del 12/12 y 13/12, y las decisiones de Juan Manuel del
11/12 al 14/12 (plan aprobado el 14/12). Análisis: las notas internas del proyecto.

| ID | Tipo | Prioridad | Requisito | Origen | Estado |
|----|------|-----------|-----------|--------|--------|
| REQ-36-A1 | bug | alta | **Tab en la nota.** Con el foco en el recuadro de la nota, la tecla del atajo «Modo dibujo» (de fábrica Tab; se cambia en Preferencias → Atajos) guarda la nota, deja de escribir y cambia el modo dibujo. Nunca se escribe un tabulador en una nota. | El usuario 11/12; Juan Manuel 11/12 | aprobado |
| REQ-36-A2 | nuevo | alta | **Enter termina la nota.** Enter guarda la nota y deja de escribir (como Esc). Shift+Enter hace otro renglón. | Respuesta 1A del usuario (12/12) | aprobado |
| REQ-36-A3 | cambio | baja | **«Hasta el final».** La casilla «Todo el clip» pasa a decir «Hasta el final» («Until the end»). Funciona igual. | Respuesta del usuario (12/12) | aprobado |
| REQ-36-A4 | nuevo | media | **Aviso en modo dibujo.** Si en modo dibujo se hace algo que no hace nada (Supr, Ctrl+X o Ctrl+C sin dibujo; Ctrl+V sin dibujos copiados), suena el sonido de Windows y baja arriba una barrita «Estás en modo dibujo» que se va sola a los 3 s, con X y «No volver a mostrar». Preferencias → Edición: «Sonido y barrita» (de fábrica), «Sólo sonido» o «Nada». | Juan Manuel 12/12 | aprobado |
| REQ-36-A5 | nuevo | media | **Marca de modo dibujo.** En modo dibujo, un borde rojo finito alrededor del video (de fábrica). Preferencias → Edición: borde, punto rojo en una esquina o nada. No sale en lo exportado. | Pedido del usuario 12/12; Juan Manuel 12/12 | aprobado |
| REQ-36-A6 | bug | baja | **Texto cortado.** En el panel de notas, «Al exportar, cada nota dura al menos [N] cuadros» se lee entero. | Captura del usuario 11/12 | aprobado |
| REQ-36-B1 | nuevo | alta | **Pegar reemplaza el tramo.** En modo video, pegar con un tramo marcado borra el tramo y pone lo copiado en su lugar (un solo paso de deshacer). Después de pegar no queda nada marcado (así un segundo Ctrl+V no reemplaza lo recién pegado). | Respuesta 2A del usuario (12/12) | aprobado |
| REQ-36-B2 | nuevo | alta | **Copiar dibujos de un tramo.** En modo dibujo con un tramo marcado, Ctrl+C copia los dibujos y notas que empiezan en el tramo (sin el video); Ctrl+V los pega desde el cuadro actual, con la misma separación, también en otra ventana. Fuera de modo dibujo, copiar lleva video, dibujos y notas (como en la 3.5). | Respuesta 3A del usuario (12/12) | aprobado |
| REQ-36-B3 | nuevo | media | **Bitácora.** Se anotan copiar, cortar, pegar, borrar, deshacer y rehacer (con el modo y el tramo). La ventana de un `.firuedit` se anota con el nombre del `.firuedit`. | Análisis de los registros 12/12 | aprobado |
| REQ-36-C1 | nuevo | media | **Volumen arriba de 100 %.** De fábrica hasta 150 %; Preferencias → Sonido permite hasta 200 % o 300 %. La barrita se pinta verde hasta 100 y de otro color arriba de 100, como VLC. Al exportar, una casilla «Subir el volumen». | Audios 30/11; Juan Manuel 12/12 (V1, V2 A, V3 B) | aprobado |
| REQ-36-C2 | nuevo | media | **Ecualizador.** Menú Sonido → «Ecualizador y desfase…»: ventanita que queda abierta. 10 bandas con presets, más un modo simple de 3 controles (graves, medios, agudos) que mueve las 10. Uno para todas las ventanas. De fábrica plano y apagado; se prende solo al mover algo. Botones «Plano» y «Apagar». Al exportar, una casilla «Con ecualizador». | Audios 30/11; Juan Manuel 12/12 (E1–E5) | aprobado |
| REQ-36-C3 | nuevo | baja | **Desfase de audio.** En la misma ventanita: uno general (sólo para escuchar) y uno de este archivo (se guarda y se exporta), ±5000 ms, sin atajos. Vale también al arrastrar y al ir cuadro a cuadro. Al exportar con desfase, pregunta si se aplica; el largo del video no cambia. | Juan Manuel 12/12 (D1 C, D2, D3, D4, D5 A) | aprobado |
| REQ-36-D1 | nuevo | media | **Recortar bordes (crop).** Edición → Girar y espejar → «Recortar bordes…»: píxeles por lado (izquierda, derecha, arriba, abajo) y botones de proporción (1:1, 4:5, 9:16, 16:9), con vista en vivo. Dos candaditos: arriba con abajo e izquierda con derecha. Vale para toda la película, se guarda como el giro (`.firuedit`, `.mkv`) y se exporta. Los dibujos quedan pegados a la imagen. | Pedido del usuario 12/12 (4A, C1 A); Juan Manuel 12/12 (C2 A) | aprobado |
| REQ-36-E1 | nuevo | alta | **Exportar en segundo plano.** El progreso ya no bloquea: el programa se sigue usando y el avance se ve en el título de la ventana y en una barrita abajo. Cerrar el progreso pregunta «Seguir en segundo plano» o «Cancelar exportación». Cerrar la ventana o el programa mientras exporta pregunta; si sigue, se esconde (con un ícono junto al reloj cuando no queda ninguna ventana a la vista), termina, avisa con la ventanita de siempre y se cierra. Las exportaciones hacen fila. | Juan Manuel 12/12 y 13/12 (S1 A, S2 A, S3 A, S4 B, S5 A) | aprobado |
| REQ-36-E2 | nuevo | baja | **El perrito persigue el triángulo** mientras exporta, en la barrita de abajo y en la ventanita de progreso, a unas 10 imágenes por segundo y sólo mientras exporta. | Juan Manuel 13/12 | aprobado |
| REQ-36-F1 | cambio | media | **Íconos nuevos del perrito.** Cuerpo entero de 48 a 256 px; la cabeza recortada de 16 a 32 px. En el `.exe`, el instalador y la ventana. | Juan Manuel 12/12 | aprobado |
| REQ-36-G1 | cambio | baja | Versión «3.6 beta». Instalador `Instalar.FiruPlayer.3.6.beta.exe`. | Juan Manuel 14/12 | aprobado |

## Supuestos
- [SUPUESTO] En modo dibujo con un tramo marcado, Ctrl+X copia los dibujos del tramo y los borra, y Supr los borra
  (sin tramo, como en la 3.5: el dibujo del cuadro). Así las tres teclas hacen lo mismo con o sin video.
- [SUPUESTO] Un dibujo copiado de un tramo se recorta al final del tramo (si seguía después, se copia la parte que
  se ve en el tramo). Al pegarlo sobre un cuadro que ya tiene un dibujo, se juntan (como el pegado de la 3.5).
- [SUPUESTO] Los presets del ecualizador son propios (Graves, Agudos, Voz, Graves y agudos, Rock, Pop, Clásica,
  Auriculares), con los nombres de VLC pero sin copiar sus valores.
- [SUPUESTO] El volumen de más de 100 % se exporta con el valor de la barrita; con 100 % o menos no hay casilla.
- [SUPUESTO] Al guardar `.mkv` el desfase de este archivo se aplica al audio (y el `.mkv` queda con desfase 0); el
  volumen y el ecualizador no se aplican (son para escuchar o para exportar).
- [SUPUESTO] Girar o espejar con un recorte: el recorte se mantiene si la película sigue del mismo tamaño; si cambia
  de tamaño (90°), el recorte se quita.
- [SUPUESTO] El recorte se aplica después del giro, sobre el cuadro de la película; queda par (como al exportar) y
  deja al menos 16 × 16 píxeles.

## Fuera de alcance
- Clips que se arrastran en la línea de tiempo (para después de la 3.6 y del logo).
- Rehacer el logo; firma del `.exe`; papel cebolla; aviso de versión nueva.
- Sincro con tramos de distinto largo (queda como está).
- Probar en la PC real del usuario (sonido de Windows, ícono junto al reloj, placa vieja, antivirus): no se puede desde
  acá.
