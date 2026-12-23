# FiruPlayer 3.7 beta

Reproductor y editor liviano estilo QuickTime. Se hizo junto a un usuario real y ahora lo puede usar cualquiera: la primera vez abre un
asistente con configuración rápida y un recorrido. (Antes se llamaba GabyPlayer: el instalador
lo reemplaza y se lleva las preferencias, loops y recientes; las ediciones `.gabyedit` se siguen abriendo.)

Usa el mismo modo que Windows (claro u oscuro) y cambia solo si lo cambiás en Configuración → Personalización → Colores.

## Cómo armarlo en Windows

1. Tener Python 3.10 o más nuevo (python.org, marcando **"Add python.exe to PATH"**).
2. Copiar estos archivos en una carpeta `firuplayer`.
3. Clic derecho en `armar_windows.ps1` → **Ejecutar con PowerShell**.
   Esta vez baja también `ffprobe.exe` (lo necesita para leer los videos) y pone el ícono.
4. El programa queda en `dist\FiruPlayer\FiruPlayer.exe`.

(Lo normal es instalarlo con **`Instalar.FiruPlayer.3.7.beta.exe`** (o el `.cmd`), que no necesita nada de esto: instala,
o si ya está instalado lo actualiza en la misma carpeta. Para armar el `.exe`: `sh instalador/armar_exe.sh`, que
necesita python3 y NSIS.)

## Novedades de la 3.7 beta

- **Recortar bordes**: el video queda del mismo tamaño y lo que se saca se ve oscurecido hasta confirmar.
- La ventana se ajusta sola al girar o recortar.
- Enter en una casilla sólo confirma el número. Preferencias entra siempre en la pantalla.
- Las notas de 1 cuadro se ven al reproducir el video exportado.

## Novedades de la 3.6 beta

- **Exportar en segundo plano**, con varias exportaciones en fila.
- **Recortar bordes**, volumen por encima de 100 %, ecualizador y desfase de audio.
- Modo dibujo con borde rojo y aviso; Enter termina la nota y Tab cambia de modo.
- Pegar con un tramo marcado lo reemplaza.

## Novedades de la 3.5 beta

- **Dibujos que duran varios cuadros**: en el panel de notas, «Dura [N] cuadros ☐ Todo el clip». Dibujar sobre un
  dibujo largo suma a ese dibujo; si se pisan dos, se ven los dos.
- Al cortar cuadros, el dibujo sigue pegado a la imagen (o mantiene su largo: Preferencias → Edición).
- En la línea de tiempo cada dibujo largo es una raya de su largo; al exportar se ve todos sus cuadros y su nota dura
  lo mismo.
- Ctrl+Enter: el salto de corrección aprende cuánto tarda en cada PC.
- El instalador vuelve a encontrar Vulkan.

## Novedades de la 3.4 beta

- **Ctrl+Enter con loop**: las ventanas siguen sincronizadas vuelta tras vuelta (Firu corrige la que se corre).
- **Paneles con flechita**: la paleta de dibujo va al costado izquierdo, afuera del video, y se abre con la flechita
  del borde izquierdo; las notas, con la del borde derecho (el botón «Notas» de arriba ya no está; N sigue). Las
  flechitas aparecen al acercar el mouse al borde o al pasar por las barras.
- La duración de cada nota al exportar se cambia en el mismo panel de notas.
- Una ventana nueva queda en cascada con la última abierta (ya no salta al centro).
- Los registros guardan las últimas 20 sesiones (`actividad.anteriores.log`).

## Novedades de la 3.3 beta

- Ventana de archivos propia (no se cuelga); la de Windows se puede elegir en Preferencias → General.
- Los videos exportados con notas se leen con sus cps reales (no se desfasan en Ctrl+Enter).
- Guardar no mueve la ventana. Preferencia de duración de la nota como subtítulo (para VLC cuadro a cuadro).

## Novedades de la 3.2 beta

- **Guardar (Ctrl+S)** guarda dibujos, notas y cortes: en un `.mkv` con todo adentro o en un `.firuedit` liviano.
  Al cerrar con cambios pregunta si guardar.
- Las notas como subtítulo caen justo en su cuadro y ya no rompen la imagen; además se pueden exportar en `.txt` y `.srt`.
- El clic que activa una ventana ya no reproduce.

## Novedades de la 3.1 beta

- La barra de tiempo: al arrastrar, la imagen y el número de cuadro coinciden siempre, y al soltar no se mueve.
- Con varias ventanas suena sólo la activa (se cambia en Preferencias → Ventana).
- Exportar sale solo del modo dibujo antes de preguntar el nombre.
- Si el programa se traba, `errores.log` anota dónde (para mandarlo).

## Novedades de la 3.0 beta

- **Asistente de bienvenida** la primera vez (idioma, para qué lo usás, configuración rápida y un recorrido práctico).
  Se repite en **Ayuda → Tutorial y configuración inicial**, que también tiene lecciones cortas.
- **Girar y espejar** por tramo: **Ctrl+R / Ctrl+Shift+R** (90°), **Ctrl+H / Ctrl+Shift+H** (espejo) y **Edición → Girar y
  espejar → Ángulo…**. Va a la selección, a toda la película o desde el cabezal; se exporta y se guarda en la edición.
- **Acerca de** nuevo, con «Copiar información».

## Novedades de la 2.0 beta

- **Dibujos sobre el video**:
  - **Tab** prende el modo dibujo: lápiz, goma, flecha, texto con reborde, colores, grosor y transparencia.
  - Cada dibujo es de un cuadro y queda pegado a la imagen.
  - **N** abre el panel de notas.
  - Menú **Dibujos** → exportar / importar sólo los dibujos (para pasarlos a otro render).
  - Al exportar el video, pregunta si va con los dibujos y qué hacer con las notas.
- **Imágenes**: una pregunta cuántos cuadros dura; varias entran 1 cuadro cada una.
- **Tamaño distinto**: bordes negros, sin recortar ni agrandar.
- **Exportar** y la chinche están arriba; **Ctrl+E** abre la lista de formatos.
- **Super play** (Ctrl+Enter): todas las ventanas se paran en el cuadro de la ventana activa y arrancan juntas, también las abiertas con doble clic desde Windows.
- **Idioma** español / inglés.
- **Deshacer**: la cantidad de pasos se configura en Preferencias.
- **Ayuda → Acerca de**: muestra la versión y la fecha de compilación.

Detalle completo en `CHANGELOG.md`.

## La ventana

- **Sin marco**: sólo el video. Al pasar el mouse aparecen arriba el menú, el nombre y minimizar / maximizar /
  cerrar, y abajo los controles en **un solo renglón**. Se esconden solas a los segundos si el video está
  reproduciendo.
- **Mover la ventana**: arrastrar el video (un clic sin mover sigue siendo play/pausa; con zoom, arrastrar mueve la
  imagen). **Agrandar**: desde los bordes. Doble clic en el nombre: maximizar.
- **Alt** (sola) o la **chinche**: las barras quedan fijas, por fuera del video. Alt+F4, Alt+Tab y las demás
  combinaciones no la tocan.
- **A** o la **flechita** de arriba: mostrar / esconder los íconos.
- Si el sin-marco da problemas: **Preferencias → Ventana → Usar el marco normal de Windows**.

## Abrir

- **Archivo → Abrir…** (Ctrl+O), **Abrir reciente**, o el botón grande de la pantalla de inicio.
- Abrir varios con Ctrl+O: cada uno en su ventana (para comparar versiones).
- **Arrastrar videos sobre una ventana: se meten después del cuadro donde estás parado** (parado en el primer
  cuadro, van al principio; en el último, al final). Las uniones se ven como rayitas celestes en la barra.
  Ctrl + soltar: cada uno en su ventana.

## Reproducir

| Qué | Cómo |
|---|---|
| Play / pausa | Espacio, o clic en el video |
| Recorrer el video | Arrastrar en la barra: se ve la imagen **y por cada cuadro suena un pedacito de audio** (3 cuadros de fábrica: alcanza para una sílaba; si arrastrás rápido suena de corrido). Al pasar el mouse sin clic aparece una miniatura (se esconde al arrastrar). En **Preferencias → Sonido**: cuánto suena (en cuadros o segundos), audio al pasar el mouse y con las flechas |
| Cuadro a cuadro | ← / →   (Shift+← / → = 1 segundo) |
| Loop | Ctrl+L. Se recuerda por archivo. **Con un tramo marcado, repite sólo el tramo** |
| Velocidad con audio | Botones 25 % · 50 % · 100 % · 200 % siempre a la vista, o [ y ] |
| Zoom | Rueda del mouse (hacia donde apunta). Se mantiene en loop. Arrastrar para moverse; el play pasa a la esquina. 0 = sin zoom |
| Comparar versiones | Abrir cada una en su ventana y **Ctrl+Enter**: todas se alinean al cuadro de la ventana activa y arrancan juntas |
| Pantalla completa | F, Ctrl+F o doble clic (Esc para salir) |
| Volumen | Barrita al lado de Exportar, ↑ / ↓; M o el parlante = silencio. Se recuerda |

El tiempo se muestra corto, según el largo del video: `4:05` (segundos:cuadros), `1:04:05` si tiene minutos,
`2:01:04:05` si tiene horas. **Clic sobre el tiempo**: pasa al número de cuadro total (`105`, contando desde 1) y
vuelve. Se recuerda.

## Editar (como QuickTime, una sola pista)

| Qué | Cómo |
|---|---|
| Marcar un tramo | **I** = entrada, **O** = salida (el cuadro actual queda incluido). O Shift + arrastrar en la barra |
| Borrar el tramo y unir lo que queda | Supr |
| Borrar el cuadro actual | Supr sin tramo marcado |
| Quedarse sólo con el tramo | Ctrl+T (Recortar a la selección) |
| Cortar / copiar / pegar | Ctrl+X / C / V. Se pega antes del cuadro actual. Funciona entre ventanas |
| Video nuevo vacío | Ctrl+N, y pegarle cosas |
| Deshacer / rehacer | Ctrl+Z / Ctrl+Shift+Z o Ctrl+Y (también en los íconos) |

Los cortes son exactos al cuadro.

## Guardar y exportar

Hay dos formas de guardar, en el menú Archivo:

- **Guardar como…** — guarda una **edición** (`.firuedit`): un archivo chiquito que apunta a los originales y
  recuerda los cortes. No toca los originales ni pierde calidad. **Si volvés a renderizar los originales, la edición
  los toma sola**, y la ventana abierta se actualiza en el momento.
- **Guardar sobrescribiendo el video** (Ctrl+Shift+S): genera el archivo de nuevo con los cambios y reemplaza el
  original (tarda). Si el original es ProRes sale ProRes 422 HQ; si es MP4/MOV H.264, sale H.264 de alta calidad.

El botón **Guardar** de la barra y **Ctrl+S** guardan como edición (la primera vez preguntan el nombre; después
guardan en el mismo archivo). En **Archivo → Preferencias** se puede hacer que sobrescriban.

**Exportar**: el botón de la barra (y Ctrl+E) exporta con el último formato que elegiste en la flechita (empieza en WhatsApp; también se puede fijar
en Preferencias. La **flechita** al lado del botón muestra los otros formatos:
  - **Para WhatsApp**: no pregunta dónde guardar. Lo exporta (H.264 + AAC, misma resolución, alta calidad, con vista
    previa en WhatsApp) a una carpeta temporal que se borra al cerrar FiruPlayer y lo **copia**. En el chat: **Ctrl+V** y
    Enviar. De fábrica no abre nada; en Preferencias se puede pedir que abra WhatsApp (app o Web). También se puede
    arrastrar al chat desde la ventanita que aparece, o «Guardar una copia…». WhatsApp no permite que otro programa
    envíe solo, por eso el último paso (elegir el chat y tocar Enviar) es tuyo.
  - **Para Instagram**: máximo 1080 de ancho.
  - **H.264 alta calidad** y **ProRes 422 HQ** (para seguir editando).

**Más formatos…** (en la flechita del botón Exportar o Archivo → Exportar, Ctrl+Shift+E) abre una ventana para
elegir todo:

| Formato | Códecs de video | Audio |
|---|---|---|
| MP4 | H.264, H.265/HEVC, AV1, MPEG-4, MPEG-2 | AAC, MP3, Opus, FLAC |
| QuickTime (.mov) | ProRes 422 (HQ, 422, LT, Proxy), ProRes 4444, H.264, HEVC, DNxHR, CineForm, HAP, PNG, Animation, Motion JPEG, sin compresión | PCM 16/24 bits, AAC, MP3 |
| Matroska (.mkv) | H.264, HEVC, AV1, VP9, VP8, FFV1, Ut Video, ProRes, DNxHR, MJPEG, MPEG-4, MPEG-2 | FLAC, AAC, Opus, Vorbis, MP3, PCM |
| WebM | VP9, AV1, VP8 | Opus, Vorbis |
| AVI | Motion JPEG, MPEG-4/Xvid, Ut Video, FFV1, sin compresión, H.264 | PCM, MP3 |
| MXF | DNxHR, MPEG-2 | PCM 24/16 bits |
| MPEG-2 (.mpg) y Transport Stream (.ts) | MPEG-2, H.264, HEVC | MP2, AAC |
| GIF animado | — | — |
| Secuencia de imágenes | PNG, JPEG, TIFF, OpenEXR, DPX (una imagen por cuadro, numeradas) | — |
| Solo audio | — | WAV 16/24 bits, MP3, AAC (.m4a), FLAC, Opus, Ogg Vorbis |

Además: calidad (máxima, alta, media, baja), tamaño (original, 4K, 1440p, 1080p, 720p, 480p, 360p, la mitad,
un cuarto) y cuadros por segundo (original o 12 a 60). Recuerda lo último que elegiste, y en Preferencias se puede
poner como formato predeterminado del botón Exportar. Si a la versión de FFmpeg le falta algún códec, aparece como
«no disponible».

Mientras exporta muestra el porcentaje y cuánto falta.

**Archivo → Cerrar video** (Ctrl+Shift+W) cierra el video y deja la ventana abierta.

Si los planos sumados tienen distinto tamaño, al exportar se adaptan al del primero (con bandas negras si hace falta).

Todos los atajos: **Ayuda → Atajos de teclado** (F1). Se pueden cambiar en **Archivo → Preferencias → Atajos de
teclado**: elegir la acción, «Modificar…» y apretar la combinación nueva (avisa si ya la usa otra acción).
