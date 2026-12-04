# SPEC: dibujos, notas y entrega de la 2.0 beta

**Estación 2, Product owner.** Requisitos REQ-B4-01 a REQ-B4-17 (`docs/requisitos/REQUISITOS-2.0.md`). Estado: **aprobada por el desarrollador (23/11 01:20)**. Versión objetivo: 2.0 beta.

## Problema y objetivo

El usuario corrige animación. Hoy, para dibujar una corrección sobre un cuadro y dejarle una nota, tiene que usar SyncSketch, que es online y pago.

Con la 2.0, en Firu Player puede:
- prender el modo dibujo con Tab;
- dibujar sobre el cuadro y escribirle una nota;
- saltar entre notas;
- exportar el video con los dibujos encima, o sólo los dibujos para llevarlos a otro render.

Todo en su PC, sin hacer más pesado el programa cuando no se dibuja.

## Comportamiento

1. **Modo dibujo.** Tab (o el botón «Dibujar») lo prende: el video se pausa, aparece la paleta de herramientas a la izquierda y el cursor pasa a una cruz. Arrastrar dibuja sobre el cuadro actual. Las flechas ← → siguen pasando de cuadro. La rueda hace zoom y arrastrar con el botón del medio o el derecho mueve la imagen (Espacio sigue siendo play). Tab, Esc o play vuelven al modo video.
2. **Paleta:**
   - lápiz, goma, flecha y texto;
   - 7 colores fijos y «Otro…»;
   - grosor;
   - transparencia del dibujo;
   - tamaño del texto (5) y casilla «Reborde».
3. **Texto.** Un clic abre un campo en ese lugar; Enter lo deja fijo y Esc lo cancela. Después ya no se edita.
4. **Qué se ve.** El dibujo del cuadro se muestra con el video en pausa (o yendo cuadro por cuadro). Mientras reproduce no se muestra: dura un cuadro y la pantalla no hace trabajo de más.
5. **Panel de notas** (N, configurable). Es una franja a la derecha del video, dentro de la misma ventana. Tiene una fila por dibujo («cuadro 12 · nota…»), un campo para la nota del cuadro actual y el botón «Borrar dibujo». Si se elige una fila, el video va a ese cuadro en pausa. Al abrir el panel, la ventana se agranda para que el video no se achique. En pantalla completa el panel ocupa su franja.
6. **Línea de tiempo.** Tiene marcas en los cuadros con dibujo. Ctrl+→ / Ctrl+← saltan al dibujo siguiente o anterior.
7. **Cerrar o abrir otra cosa** con dibujos sin exportar abre la ventana de pregunta con tres opciones: «Exportar dibujos…», «Cerrar sin guardar» y «Cancelar».
8. **Recuperación.** Un segundo después de cada cambio en los dibujos, se escribe en silencio un archivo en la carpeta de configuración. Se borra al cerrar bien, al exportar sólo los dibujos o al exportar el video con los dibujos (en esos dos casos tampoco avisa al cerrar). Si al arrancar queda alguno, pregunta «¿Recuperar dibujos?».
9. **Exportar el video (cualquier formato) cuando hay dibujos.** Primero pregunta «¿Con los dibujos o sin ellos?»; después pregunta qué hacer con las notas («No ponerlas / Como subtítulo / En un archivo de texto»). Las dos preguntas usan la ventana común, con «No volver a preguntar», y tienen su opción en Preferencias → Edición. Si va con dibujos, en «Más formatos…» el campo de cuadros por segundo queda trabado en «Original». En MP4, MOV y MKV se agregan marcas de capítulo.
10. **Menú Dibujos** (modo dibujo, panel de notas, dibujo siguiente / anterior, borrar el dibujo del cuadro, **Exportar sólo los dibujos…** ): exportar guarda un archivo `.firudibujos`. **Importar dibujos…** los aplica a la película abierta por número de cuadro y los escala al ancho. Los que no entran se descartan, con un aviso que dice cuántos. Si un cuadro ya tiene dibujo, pregunta: «Reemplazar / Juntar / Dejar el que estaba».
11. **Re-render.** Si un original que tiene dibujos cambia en disco, pregunta: «Mantener los dibujos / Borrar los dibujos de ese video».
12. **Copiar.** En modo video, Ctrl+C/V trabajan sólo con el video; **cortar y pegar mueve** el tramo con sus dibujos (revisión del 23/11). En modo dibujo trabajan sólo con el dibujo del cuadro, y Supr lo borra.
13. **Ctrl+Enter** pone play en todas las ventanas, tenga el foco cualquiera de ellas.
14. **Acerca de** muestra «Firu Player 2.0 beta», «Compilado el 23/11/2026 a las hh:mm» y los créditos.
15. **Deshacer.** Preferencias → Edición → «Cantidad de pasos para deshacer»: de 1 a 1000, de fábrica 200 (como la 1.1). Vale para cortes y dibujos. Después de cada cambio se calcula cuánto ocupa el historial:
    - el tope es el 10 % de la memoria de la PC, sin pasar de 256 MB;
    - si se pasa, se descartan los pasos más viejos hasta entrar;
    - si se descartaron pasos por memoria, Preferencias lo dice («se guardan menos pasos para no llenar la memoria»).
16. **Instalador.** `Instalar Firu Player 2.0 beta.exe` instala o actualiza. Con Firu Player ya instalado, actualiza en la misma carpeta y conserva las preferencias.

## Criterios de aceptación

| CA | Dado / cuando / entonces | Verificación |
|----|--------------------------|--------------|
| CA-01 | Dado un video reproduciendo, cuando aprieto Tab, entonces se pausa, se ve la paleta y un arrastre agrega un trazo al cuadro actual. Otro Tab vuelve al modo video, donde un clic es play/pausa. | `prueba_dibujos.py` |
| CA-02 | Dado el modo dibujo con zoom 2×, cuando dibujo en el centro de la ventana, entonces el trazo queda en el punto de la imagen que estaba bajo el mouse (con y sin zoom, y con otra escala de Windows). | prueba (conversión pantalla ↔ imagen) |
| CA-03 | Dado un dibujo con transparencia al 50 %, cuando miro un píxel del trazo, entonces está mezclado con el video. | prueba (píxel) |
| CA-04 | Dado el texto con reborde, cuando lo pongo, entonces el borde es del color contrario; y el texto ya puesto no se puede editar. | prueba (render) + manual |
| CA-05 | Dado un dibujo en el cuadro 10, cuando borro 2 cuadros antes, entonces se ve en el cuadro 8. Si borro el cuadro 10, deja de verse, y Ctrl+Z lo trae de vuelta. | prueba (modelo) |
| CA-06 | Dado un dibujo en el cuadro K, cuando reproduzco o me paro en K−1 o K+1, entonces no se ve. Parado en K, se ve. | prueba |
| CA-07 | Dado el panel cerrado, cuando aprieto N, entonces aparece a la derecha, la ventana se agranda y el video mantiene su tamaño. Si elijo una nota, el video va a su cuadro. En pantalla completa con el panel abierto, el video no lo tapa. | prueba |
| CA-08 | Dado un dibujo sin exportar, cuando cierro la ventana, entonces aparece la pregunta con las 3 opciones, y «Cancelar» no cierra. | prueba (ASK_HOOK) |
| CA-09 | Dado un dibujo, cuando pasan 2 s, entonces existe el archivo de recuperación. Al cerrar bien, se borra. Si quedó uno de otra corrida, al arrancar ofrece recuperarlo. | prueba |
| CA-10 | Dado un dibujo en el cuadro K, cuando exporto con dibujos, entonces el video exportado tiene el dibujo sólo en el cuadro K (K−1 y K+1 limpios) y la misma cantidad de cuadros. | prueba (píxeles con FFmpeg) |
| CA-11 | Dado «Más formatos…» con dibujos y «con los dibujos», entonces no se pueden cambiar los cuadros por segundo. | prueba |
| CA-12 | Dadas notas y la opción «como subtítulo», cuando exporto un MP4, entonces tiene una pista de subtítulos con un texto por dibujo. Con «archivo de texto», queda `nombre_notas.txt` al lado. En MP4, MOV y MKV también hay un capítulo por dibujo. | prueba (ffprobe) |
| CA-13 | Dado un `.firudibujos` de un video de 1280 de ancho, cuando lo importo en uno de 640, entonces el dibujo queda en el mismo lugar relativo. Si el video tiene menos cuadros, avisa cuántos descartó. Si un cuadro ya tenía dibujo, pregunta. | prueba |
| CA-14 | Dado un original con dibujos que cambia en disco, entonces pregunta «Mantener / Borrar», y «Borrar» saca sólo los dibujos de ese archivo. | prueba |
| CA-15 | Dado el modo video, cuando copio un tramo con dibujo y lo pego, entonces la copia no tiene dibujo. En modo dibujo, Ctrl+C / Ctrl+V copian el dibujo a otro cuadro, y si cambio uno, el otro no cambia. | prueba |
| CA-16 | Dadas 3 ventanas en pausa, cuando aprieto Ctrl+Enter en cualquiera, entonces las 3 reproducen. | prueba (QTest con el teclado) |
| CA-17 | Acerca de muestra «2.0 beta» y la fecha y hora de `version_build.py`, que genera el armado. | prueba |
| CA-18 | `makensis` genera el `.exe`. Al correrlo, extrae y abre el instalador, que instala o actualiza. | build + **prueba manual en Windows** |
| CA-20 | Dado «5 pasos» en Preferencias, cuando hago 7 cortes, entonces Ctrl+Z deshace sólo los últimos 5. De fábrica son 200. | prueba |
| CA-21 | Dado un tope de memoria chico (en la prueba), cuando el historial lo pasa, entonces se descartan los pasos más viejos y la película actual queda bien. | prueba |
| CA-19 | Sin dibujos, el programa abre, reproduce y exporta igual que antes. | pruebas 1.1, 1.2 e idioma en verde |

## Casos borde y errores

- Archivo `.firudibujos` roto o de una versión más nueva: un mensaje claro y no se importa nada.
- Exportar con dibujos a GIF o a secuencia de imágenes: los dibujos sí van; las notas, sólo como archivo de texto. A «sólo audio» no se pueden llevar dibujos.
- Una película que mezcla tramos de distintos cps: el dibujo se ubica en el cuadro de salida que corresponde a ese tramo.
- Dibujar sobre un tramo de imagen fija de 5 cuadros: cada uno de los 5 cuadros tiene su propio dibujo.
- Ventana vacía: el modo dibujo no se prende.
- Todo el texto nuevo va en español y en inglés.

## Fuera de alcance

- Presión de la tableta, goma del lápiz, Windows Ink.
- Papel cebolla.
- Dibujos que duran varios cuadros.
- Editar un texto ya puesto.
- Colaboración online.
- Firma digital del `.exe`.

## Preguntas abiertas

Ninguna.
