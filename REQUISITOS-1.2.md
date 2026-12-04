# Firu Player 1.2 (entra en la 2.0 beta) — requisitos

Copia de las notas internas del proyecto del proyecto (cerrado por el usuario el 22/11/2026). 

## Reglas generales
- Elecciones → Preferencias. Lo que respondió el usuario es el valor de fábrica. Donde tenga sentido, la preferencia suma «Preguntar».
- Ventana de pregunta común (REQ-B3-12): opciones como botones; ☐ «No volver a preguntar» («Podés cambiarlo en Preferencias → <pestaña>») guarda en la preferencia; ☐ «No volver a preguntar en esta edición» se guarda en el `.firuedit` (al reabrir tampoco pregunta; si no está guardada, vale mientras siga abierta).
- Idioma (REQ-B3-10): español / inglés en Preferencias. De fábrica, el del sistema; si no es ninguno de los dos, inglés.
- Dónde entra lo que se suelta: primer cuadro → adelante de todo; último → al final; otro → después del cuadro actual. Para videos, imágenes y secuencias.
- Ctrl + soltar abre cada archivo en su ventana; también imágenes.
- Liviano ante todo. Entra lo que se suelta: no se mira el nombre ni la carpeta.

## Requisitos
| ID | Requisito | Preferencia (fábrica en **negrita**) |
|----|-----------|--------------------------------------|
| REQ-B3-01a | Una imagen soltada: tramo fijo. Pregunta la duración en cuadros; el campo arranca siempre en 1. Entra sólo esa imagen, aunque el nombre parezca de una serie. | Duración: **preguntar siempre** / N fijos. Unidad: **cuadros** / segundos |
| REQ-B3-01b | Varias imágenes juntas: 1 cuadro cada una, orden natural de nombre (2 antes que 10), sin preguntar. | **1 cuadro cada una** / preguntar una vez / una por una |
| REQ-B3-01d | Imágenes en ventana vacía: pregunta los cps; con una sola imagen, la misma ventana pregunta también la duración. | **preguntar** / número fijo |
| REQ-B3-13a | Tamaño distinto (imágenes y videos): nunca recortar ni estirar. Más chico: a su tamaño, centrado, bordes negros. Más grande: se achica hasta entrar, bordes negros. En pantalla y al exportar. | **encajar sin agrandar** / encajar agrandando / estirar / llenar recortando / preguntar |
| REQ-B3-13b | cps distinto: se ve a su velocidad normal, como en la 1.1. Sin cambios. | — |
| REQ-B3-02 | Con zoom, el doble clic pasa a pantalla completa manteniendo el zoom. | **mantener** / sin zoom |
| REQ-B3-03 | Exportar y la chinche van al renglón del nombre (arriba, siempre visible). Orden: menú · nombre · … · Exportar ▾ · íconos ▾ · 📌 · — □ ✕ | — |
| REQ-B3-03b | El botón se llama «Exportar» y no tiene formato predeterminado: siempre despliega la lista. Se saca la preferencia «qué hace Exportar». Ctrl+E abre la misma lista; Ctrl+Shift+E igual que antes. Se saca Exportar de la barra de íconos. | — |
| REQ-B3-04 | Velocidades en un botón que muestra la velocidad actual y abre una lista. | **botón con lista** / barrita |
| REQ-B3-05 | Volumen: sólo el parlante (clic = silencio). Al pasar el mouse aparece la barrita para arriba; la rueda sobre el parlante cambia el volumen. | Rueda: **sí** / no |
| REQ-B3-06 | Menos espacio entre ◀ ▶ ▶ y alrededor del tiempo; línea de tiempo ~3/4 del ancho. | — |
| REQ-B3-07 | Sacar + y − del zoom de la barra de íconos; queda «Sin zoom». Las teclas + / − siguen. | — |
| REQ-B3-08 | Botón Atajos y F1 van directo a Preferencias → Atajos. El detalle de cada atajo aparece al pararse o elegir el renglón. | **Preferencias** / ventana de lectura + «Modificar…» |
| REQ-B3-09 | Super play (Ctrl+Enter): play en todas las ventanas, cada una desde su cuadro. No hay super stop. Tiene que andar con videos abiertos uno por uno con doble clic desde Windows → instancia única. Una ventana en el último cuadro arranca desde el principio. | — |
| REQ-B3-10 | Idioma español / inglés. Los atajos que cambió el usuario no se pierden. | **sistema** / español / inglés |
| REQ-B3-11 | Barras fijas gris oscuro, como flotando. Menús y Preferencias siguen el tema de Windows. | **gris oscuro** / colores de Windows |
| REQ-B3-12 | Ventana de pregunta común (ver reglas). | — |

## Supuestos
- Formatos de imagen: los que lee FFmpeg (PNG, JPG, TIFF, EXR, BMP, TGA, DPX…), EXR sin manejo de color.
- Tamaño y cps de la película: los del primer tramo. Ventana vacía con imágenes: tamaño de la primera imagen.
- Instancia única: con Firu Player abierto, doble clic / «Abrir con» abre una ventana nueva del mismo programa; varios archivos juntos, cada uno en su ventana.
- Imágenes y videos en el mismo arrastre: en el orden en que vienen, las imágenes a 1 cuadro cada una.
