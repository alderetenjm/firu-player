# Firu Player 2.0 beta: requisitos de dibujos, notas y entrega

**Estación 1, Analista.**

Fuentes:
- Audios del usuario del 19/11 y del 22/11. Están en el proyecto, en las notas internas del proyecto.
- Respuestas escritas del usuario del 22/11 (4 preguntas) y del 23/11 00:58 (9 preguntas).
- Decisiones del desarrollador del 22/11 y del 23/11.
- La revisión del concepto: las notas internas del proyecto.

El criterio para desempatar es que el programa siga siendo liviano.

Los requisitos de la 1.2 (REQ-B3-xx) ya están programados: ver `REQUISITOS-1.2.md`.

## Requisitos

| ID | Tipo | Prioridad | Requisito | Origen |
|----|------|-----------|-----------|--------|
| REQ-B4-01 | nuevo | alta | **Modo dibujo.** Se prende y se apaga con **Tab** (atajo configurable) o con un botón. Al entrar, pausa el video. En este modo, el clic y el arrastre dibujan. El zoom con la rueda sigue andando, y el video se mueve arrastrando con el botón del medio o el derecho (Espacio sigue siendo play). Tab vuelve al modo video. | El usuario 23/11 #5 |
| REQ-B4-02 | nuevo | alta | **Herramientas:** lápiz, goma, texto y flecha, con colores y grosor. Se usa con el mouse; la tableta funciona como un mouse (sin presión). | El usuario 22/11; desarrollador 22/11 |
| REQ-B4-03 | nuevo | alta | **Transparencia** del dibujo entero del cuadro (por ejemplo 50 %). | El usuario 22/11 |
| REQ-B4-04 | nuevo | media | **Texto:** letra clara, 5 tamaños y opción de **reborde de otro color** alrededor de las letras (negra con borde blanco o al revés). Un texto ya puesto **no se edita**: se borra y se escribe de nuevo. | El usuario 22/11 y 23/11 #8 |
| REQ-B4-05 | nuevo | alta | **Un dibujo es de un solo cuadro**, también en el video exportado. Se ve con el video en pausa o yendo cuadro por cuadro. | El usuario 22/11 #1 |
| REQ-B4-06 | nuevo | alta | El dibujo queda **pegado a la imagen**. Ejemplo: un dibujo en el cuadro 10; parado en el 7 se borran 2 cuadros, y el dibujo pasa al 8. Si se borra el cuadro dibujado, el dibujo deja de verse y vuelve con Ctrl+Z. | El usuario 22/11 #2 |
| REQ-B4-07 | nuevo | alta | **Notas:** cada dibujo puede llevar una nota escrita. Se ven en un **panel lateral** que aparece y desaparece con un atajo configurable. Si se elige una nota, el video va a ese cuadro. En **pantalla completa**, si el panel está abierto, la pantalla no es del todo completa; si está cerrado, sí. | desarrollador 22/11; el usuario 23/11 #9 |
| REQ-B4-08 | nuevo | alta | Los dibujos **no se guardan solos** ni van en el `.firuedit`. Al cerrar la ventana o abrir otra cosa con dibujos sin exportar, **avisa** con tres opciones: «Exportar dibujos…», «Cerrar sin guardar» y «Cancelar». | El usuario 22/11 #3 |
| REQ-B4-09 | nuevo | media | **Recuperación:** si el programa se cuelga o se apaga la PC, al volver a abrir pregunta «¿Recuperar dibujos?». Se hace sólo si es liviano. | El usuario 23/11 #1 |
| REQ-B4-10 | nuevo | alta | **Exportar el video con los dibujos** pegados encima, cada uno visible un solo cuadro. Al exportar pregunta qué hacer con las notas: no ponerlas, como subtítulo, o en un archivo de texto aparte. Tiene «No volver a preguntar», y la elección también está en Preferencias. **Con dibujos no se pueden cambiar los cuadros por segundo.** | desarrollador 22/11; el usuario 23/11 #2 |
| REQ-B4-11 | nuevo | alta | **Exportar sólo los dibujos** a un archivo que se importa en cualquier video. Cada dibujo cae en su mismo número de cuadro y se **escala al ancho** del video. Los que caen fuera de un video más corto **se descartan con un aviso**. Si el cuadro de destino ya tiene un dibujo, **pregunta** qué hacer. | El usuario 22/11 #4; el usuario 23/11 #3 |
| REQ-B4-12 | nuevo | media | **Re-render:** si un original con dibujos cambia en disco, **avisa** y deja elegir entre mantener los dibujos o borrarlos para empezar de nuevo. | El usuario 23/11 #4 |
| REQ-B4-13 | nuevo | media | **Copiar y pegar:** en modo video se copia sólo el video; en modo dibujo, sólo el dibujo del cuadro. Las copias son **independientes**. | El usuario 23/11 #7 |
| REQ-B4-14 | nuevo | baja | **Marcas de capítulo** en el video exportado (MP4, MOV, MKV), una por dibujo y con la nota como nombre, sólo si es liviano. | El usuario 23/11 #6 |
| REQ-B4-15 | bug | alta | **Ctrl+Enter** reproduce **todos** los videos abiertos (comprobarlo, incluso con el foco en cualquier ventana). | desarrollador 23/11 |
| REQ-B4-16 | nuevo | media | **Acerca de** muestra la versión («2.0 beta») y la **fecha y hora de compilación**. | desarrollador 23/11 |
| REQ-B4-17 | nuevo | alta | **Instalador `.exe`**: instala o, si ya está instalado, actualiza. | desarrollador 23/11 |
| REQ-B4-18 | cambio | media | **Cantidad de deshacer configurable** en Preferencias → Edición. De fábrica: **200**, como la 1.1 (decisión del desarrollador del 23/11, después de medir). | desarrollador 23/11 01:13 |
| REQ-B4-19 | nuevo | media | **Cuidar la memoria:** si el historial de deshacer pasa un tope de memoria, se descartan los pasos más viejos solos (aunque la preferencia pida más). | desarrollador 23/11 01:13 |

## Supuestos

- [SUPUESTO] Las marcas en la línea de tiempo en los cuadros con dibujo y los atajos «dibujo siguiente / anterior» (Ctrl+→ / Ctrl+←) salieron de la revisión del concepto. No los pidió nadie.
- [SUPUESTO] Si la película tiene dibujos, al exportar se pregunta primero «¿con los dibujos o sin ellos?». La preferencia de fábrica es preguntar.
- [SUPUESTO] El deshacer es uno solo para cortes y dibujos.
- [SUPUESTO] El texto del reborde se pone automáticamente en el color contrario a la letra: blanco si la letra es oscura, negro si es clara.
- [SUPUESTO] El `.exe` es un instalador NSIS que lleva adentro el instalador actual. Igual que hoy, baja de internet Python, PySide6, libmpv y FFmpeg. Sin firma digital, Windows avisa la primera vez.

## Medición (23/11): cuánto pesa cada paso de deshacer

El historial no guarda video: sólo la lista de tramos y los dibujos (que son inmutables y se comparten entre pasos).
Caso pesado: 550 tramos (500 imágenes sueltas) y 200 dibujos de 30 trazos de 80 puntos.
- Cada paso ocupa unos **114 KB** y tarda unos **11 ms**.
- 5 pasos ocupan alrededor de 0,6 MB; 200 pasos, alrededor de 23 MB.
- En un caso común (un video con algunos cortes), cada paso ocupa menos de 1 KB.

El impacto es bajo; el tope de memoria es una red de seguridad.

## Beta 2: correcciones del feedback del usuario (23/11, tarde)

| ID | Tipo | Prioridad | Requisito | Origen |
|----|------|-----------|-----------|--------|
| REQ-B5-01 | bug | alta | **Exportar con dibujos y notas debe caer en el cuadro correcto con cualquier cps** (probado con 29,97: faltaban los dibujos de los cuadros 10, 100 y 160). | El usuario 23/11 tarde #2 |
| REQ-B5-02 | bug | media | Las **notas como subtítulo** se tienen que ver al pararse en su cuadro. | El usuario 23/11 tarde #2 |
| REQ-B5-03 | bug | media | **Ctrl+Enter** (decisión b): todas las ventanas se paran en el **mismo cuadro** que la ventana activa y arrancan juntas, para que las copias no se desfasen. | El usuario 23/11 tarde #3 y pregunta 1 |
| REQ-B5-04 | cambio | media | **Abrir un video no lo reproduce solo** (preferencia, apagada). | El usuario 23/11 tarde, detalle 1 |
| REQ-B5-05 | cambio | media | **El clic que activa una ventana no es play** (preferencia, apagada). | El usuario 23/11 tarde, detalle 1 |
| REQ-B5-06 | cambio | baja | El desplegable del **tamaño de la letra** es oscuro. | El usuario 23/11 tarde, detalle 3 |
| REQ-B5-07 | bug | media | **Recuperar dibujos** va a la ventana que ya tiene ese video; si hay que abrir una ventana, se abre **corrida en diagonal**. Los archivos de recuperación siguen ofreciéndose tras reiniciar la PC. | El usuario 23/11 tarde |
| REQ-B5-08 | bug | media | **Soltar la barra en un cuadro** (10, 100) no debe mostrar el siguiente. | El usuario 23/11 tarde |
| REQ-B5-09 | bug | media | **Cierre al exportar las notas en un `.txt`** (no reproducido): avisar y anotar el error en `errores.log` en vez de cerrar. | El usuario 23/11 tarde |

**Descartado:** cambiar el botón «Guardar» por «Exportar» (el usuario 23/11 tarde: «dejémoslo así»; el botón «Exportar ▾» ya
estaba arriba).

## Preguntas abiertas

Ninguna: el usuario respondió todo.
