# Requisitos — FiruPlayer 3.7 beta

Última actualización: 2026-12-22. Origen: feedback del usuario sobre la 3.6 beta (16/12) y decisiones de Juan Manuel del
22/12. Son arreglos y ajustes de apariencia: cada fila trae su criterio, y la prueba es `prueba_37`.

| ID | Tipo | Requisito y criterio |
|----|------|----------------------|
| REQ-37-01 | bug | **Notas como subtítulo.** Al reproducir en FiruPlayer un exportado con notas se ven todas, también las de 1 cuadro: cada una queda por lo menos 0,8 s o hasta la siguiente. En pausa, sólo en sus cuadros. |
| REQ-37-02 | bug | **«Hasta el final»** va en su propio renglón del panel, con lugar de sobra para la letra de Windows. |
| REQ-37-03 | bug | **Marca de modo dibujo.** Al entrar en modo dibujo la marca se pinta sin abrir ningún panel, se repinta cuando cambia la imagen, y la bitácora dice si se pintó. |
| REQ-37-04 | bug | **Enter en una casilla** de número o de texto confirma esa casilla y nada más, en todas las ventanas del programa. En el panel de notas, además, la suelta. La ventana de archivos queda como siempre. |
| REQ-37-05 | bug | **Cifras del recorte.** Se escriben hasta 4 cifras. Si el número se pasa, queda el máximo de ese lado (contando lo que saca el de enfrente) y al lado dice «máx. N px». |
| REQ-37-06 | bug | **Textos del recorte.** En inglés el botón dice «Crop». El candado de arriba y abajo lleva ↕ y el de los costados ↔. |
| REQ-37-07 | cambio | **Menú.** El submenú de Edición se llama «Girar, espejar y recortar» («Rotate, flip and crop»). |
| REQ-37-08 | bug | **Preferencias** nunca es más alta que la pantalla; cada pestaña se desplaza. La rueda sobre una lista o casilla sin usar mueve la pestaña, no el valor. |
| REQ-37-09 | cambio | **Lista de notas.** El rango de un dibujo largo va sólo con números: «96–160». |
| REQ-37-10 | cambio | **Vista previa del recorte.** La imagen se ve entera y del mismo tamaño; lo que se saca, oscurecido. Cancelar vuelve todo a como estaba. |
| REQ-37-11 | cambio | **Ventana.** Al girar, recortar o deshacerlo, la ventana se ajusta al nuevo tamaño con la imagen a la misma escala (o lo que entre en la pantalla); girar dos veces vuelve al tamaño del principio. Maximizada o en pantalla completa no se toca. |
| REQ-37-12 | nuevo | **Bitácora.** Anota el tamaño y la escala de cada pantalla, el de Preferencias al abrirla y qué se hace con las notas al exportar. |

## Supuestos
- [SUPUESTO] La ventana no baja del ancho mínimo de los controles (620 px): un recorte más angosto queda con negro a los
  costados, sin agrandar la imagen.

## Fuera de alcance
- El ícono de Python en «Abrir con» y en las miniaturas: espera la firma del `.exe`.
- No se puede probar fuera de la PC del usuario: el borde rojo la primera vez, el alto de Preferencias en su pantalla.
