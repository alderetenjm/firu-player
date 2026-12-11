# Requisitos — FiruPlayer 3.5 beta

Última actualización: 2026-12-11. Origen: feedback del usuario sobre la 3.4 beta (09/12: audios y registros), sus
respuestas a la propuesta de diseño (09/12 y 11/12) y el OK de Juan Manuel del 11/12. Análisis: las notas internas del
proyecto.

| ID | Tipo | Prioridad | Requisito | Origen | Estado |
|----|------|-----------|-----------|--------|--------|
| REQ-F1-01 | nuevo | alta | **Duración de un dibujo.** Cada dibujo dura N cuadros (de fábrica 1), con su nota. Se elige en el panel de notas, en una fila chica debajo del recuadro de la nota: «Dura [N] cuadros ☐ Todo el clip», para el dibujo del cuadro actual. No hay una lista aparte ni controles nuevos en la lista. | El usuario 09/12 (audio); respuestas 1 y 2 | aprobado |
| REQ-F1-02 | nuevo | alta | **Todo el clip.** La casilla hace que el dibujo dure hasta el final de su tramo (el archivo o clip donde se dibujó), aunque después el tramo se alargue o se acorte. | Respuesta 2 | aprobado |
| REQ-F1-03 | nuevo | alta | **Cruces.** Dibujar o escribir la nota en un cuadro cubierto por un dibujo largo suma al mismo dibujo. Si dos dibujos se pisan, se ven los dos y el que empieza después queda encima (y es el que se edita). Nunca se crea un dibujo nuevo por un cruce. | Respuesta 3A; Juan Manuel 11/12 | aprobado |
| REQ-F1-04 | nuevo | alta | **Cortes.** De fábrica, el dibujo queda pegado a la imagen: si se borran cuadros de su tramo, dura menos (10 cuadros menos 2 borrados quedan en 8) y el panel lo dice («dura 8 (10 en el original)»). Si se borra su primer cuadro, arranca en el primero que quede. Preferencias → Edición permite elegir que mantenga su cantidad de cuadros. | Juan Manuel 11/12 | aprobado |
| REQ-F1-05 | nuevo | media | **Mover.** Al cortar y pegar cuadros, el dibujo viaja con ellos, recortado a esos cuadros. | Propuesta 3.5 | aprobado (copiar sin cortar: a confirmar por Juan Manuel) |
| REQ-F1-06 | nuevo | media | **Línea de tiempo.** La marca de cada dibujo es una raya de su largo. Ctrl+← y Ctrl+→ saltan al inicio del dibujo anterior o siguiente. En la lista de notas, un dibujo largo dice «cuadros 12–41 · nota». | Propuesta 3.5 | aprobado |
| REQ-F1-07 | nuevo | alta | **Exportar.** Cada dibujo se ve en el video exportado durante todos sus cuadros. Su nota, como subtítulo, dura lo más largo entre el dibujo y el mínimo general, sin pisar la nota siguiente. El mínimo general se muestra como «Al exportar, cada nota dura al menos [N] cuadros». | Juan Manuel 09/12; propuesta 3.5 | aprobado |
| REQ-F1-08 | nuevo | alta | **Archivos.** El `.firudibujos` pasa al formato 2 con la duración; el formato 1 se sigue leyendo (1 cuadro). La duración también se guarda en el `.mkv`, el `.firuedit` y la recuperación. | Propuesta 3.5 | aprobado |
| REQ-F1-09 | bug | media | **Sincro que aprende.** El salto de corrección aprende cuánto tarda cada ventana: si después de saltar sigue atrás, la próxima vez apunta más adelante (entre 0,1 s y 1 s). Si un salto no mejoró la diferencia, la próxima corrección es con la velocidad. | `actividad.log` del 09/12 17:11 (15 saltos seguidos sin alcanzar); Juan Manuel 09/12 | aprobado |
| REQ-F1-10 | bug | media | **Vulkan en el instalador.** El instalador baja los componentes de Vulkan de una dirección que funcione (el link «latest» de LunarG está roto). | Revisión del 10/12 | aprobado |
| REQ-F1-11 | cambio | baja | Versión «3.5 beta». Instalador `Instalar.FiruPlayer.3.5.beta.exe`. | Juan Manuel 11/12 | aprobado |

## Supuestos
- [SUPUESTO] El máximo de un dibujo son 9999 cuadros (con «Todo el clip» no hay máximo).
- [SUPUESTO] Con «mantener su cantidad», los N cuadros se cuentan en la película desde el primer cuadro que quede del
  dibujo, aunque pasen a otro tramo; nunca después del final de la película.
- [SUPUESTO] «Todo el clip» se comporta igual en las dos opciones de cortes: los cuadros de su tramo, desde el dibujo.
- [SUPUESTO] Al exportar sólo los dibujos o guardar como `.mkv`, cada dibujo se guarda con la duración que se ve en la
  película. Si quedó partido (se pegó otra cosa en el medio), cada pedazo va como un dibujo aparte, porque en el
  archivo guardado ya no hay tramos.
- [SUPUESTO] Copiar y pegar sin cortar sigue dejando una copia sin dibujos (REQ-B4-13), hasta que Juan Manuel decida.

## Fuera de alcance
- Papel cebolla, aviso de versión nueva, firma del `.exe`.
- Probar en la PC real del usuario (placa vieja, antivirus): no se puede desde acá.
