# Changelog

## [3.7 beta] - 2026-12-22

Arreglos del feedback del usuario sobre la 3.6 beta (16/12), con las decisiones de Juan Manuel del 22/12. Requisitos y
criterios: `docs/requisitos/REQUISITOS-3.7.md`.

### Arreglado
- **Notas como subtítulo**: al reproducir, una nota de 1 cuadro casi nunca llegaba a verse (el reloj de la pantalla la
  salteaba). Ahora queda 0,8 s o hasta la nota siguiente; en pausa sigue exacta en su cuadro (REQ-37-01).
- **Enter en una casilla** de número o de texto sólo confirma esa casilla: ya no cierra Recortar ni Preferencias, ni
  aprieta «Plano» o «Apagar» en el ecualizador (REQ-37-04).
- **Preferencias** nunca es más alta que la pantalla: cada pestaña tiene su barra de desplazamiento (REQ-37-08).
- **«Hasta el final»** tiene su propio renglón en el panel de notas (REQ-37-02).
- **Recortar bordes**: se pueden escribir hasta 4 cifras; si se pasa, baja al máximo y lo dice al lado (REQ-37-05).
- **Borde rojo del modo dibujo**: se vuelve a pintar al entrar y al cambiar la imagen; queda anotado en la bitácora si se
  pintó (REQ-37-03).

### Cambiado
- **Vista previa del recorte**: el video queda del mismo tamaño y lo que se saca se ve oscurecido (REQ-37-10).
- **La ventana se ajusta sola** al girar, recortar o deshacerlo, con la imagen a la misma escala y sin saltar al centro;
  maximizada o en pantalla completa no se toca (REQ-37-11).
- El submenú se llama **«Girar, espejar y recortar»**; en inglés, el botón de recortar dice **«Crop»** y ya no «Trim»; cada
  candado lleva una flecha (↕ o ↔) (REQ-37-06, 07).
- En la lista de notas, el rango va sin «cuadros»: «96–160» (REQ-37-09).
- La bitácora anota la resolución de la pantalla y qué se eligió hacer con las notas al exportar (REQ-37-12).

## [3.6 beta] - 2026-12-14

Feedback del usuario sobre la 3.5 beta (11/12) y pedidos viejos de sonido y recorte, con las decisiones de Juan Manuel
del 11 al 14/12. Requisitos: `docs/requisitos/REQUISITOS-3.6.md`; spec: `docs/specs/2026-12-3.6/SPEC.md`; plan:
`docs/plan/3.6/TAREAS.md`.

### Nuevo
- **Exportar en segundo plano**: la ventanita de progreso ya no bloquea; se puede seguir mirando y editando. El título
  de la ventana dice «Exportando 42 %» y abajo aparece una barrita. Varias exportaciones esperan en fila. Cerrar la
  ventanita o la ventana pregunta «Seguir en segundo plano» o «Cancelar exportación»; si se cierra el programa y se
  sigue, queda un ícono junto al reloj hasta que termina, y el aviso final es el de siempre (REQ-36-E1).
- **El perrito persigue al triángulo de play** mientras exporta, en la ventanita y en la barrita de abajo (REQ-36-E2).
- **Recortar bordes** (Edición → Girar y espejar → Recortar bordes…): píxeles por lado, dos candaditos (arriba/abajo e izquierda/derecha
  iguales), proporciones 1:1, 4:5, 9:16 y 16:9, vista previa en vivo. Se guarda en el `.firuedit` y se exporta; los
  dibujos quedan en el mismo lugar de la imagen (REQ-36-D1).
- **Volumen por encima de 100 %**: 150 % de fábrica, hasta 200 % o 300 % en Preferencias → Sonido; la barra es verde
  hasta 100 y naranja arriba. Al exportar se pregunta si se aplica (REQ-36-C1).
- **Ecualizador** de 10 bandas con modo simple (graves, medios, agudos), presets, «Plano» y «Apagar». Vale para todo
  el programa; al exportar se pregunta si se aplica (REQ-36-C2).
- **Desfase de audio** general y por archivo, ±5000 ms, en la misma ventana del ecualizador. El del archivo se guarda
  en el `.firuedit` y al guardar `.mkv` (REQ-36-C3).
- **Modo dibujo más visible**: borde rojo de 2 px (o un punto, o nada) que no sale en lo exportado. Si se hace algo
  que no vale en modo dibujo, suena Windows y baja una barrita «Estás en modo dibujo» por 3 s, con «No volver a
  mostrar»; las dos cosas se eligen en Preferencias → Edición (REQ-36-A4, A5).
- **Íconos nuevos** (el perrito) en el programa, el instalador y la página (REQ-36-F1).

### Cambiado
- **Notas**: Enter termina la nota (Shift+Enter hace otro renglón) y Tab sale de la nota y cambia el modo dibujo; la
  tecla se cambia en Preferencias → Atajos (REQ-36-A1, A2).
- La casilla «Todo el clip» pasa a llamarse **«Hasta el final»**; el texto del mínimo de cuadros va en su propio
  renglón, sin cortarse (REQ-36-A3, A6).
- **Pegar con un tramo marcado lo reemplaza**, en un solo paso de deshacer (REQ-36-B1).
- **Copiar en modo dibujo con un tramo** copia los dibujos y notas de todo el tramo; al pegar en otra ventana caen
  desde el cuadro actual con la misma separación (REQ-36-B2). Copiar, cortar, pegar, borrar y deshacer se anotan en
  la bitácora con el modo y el tramo (REQ-36-B3).
- Versión 3.6 beta; instalador `Instalar.FiruPlayer.3.6.beta.exe`; `.firuedit` versión 6 sólo si hay recorte
  (REQ-36-G1).

### Arreglado
- La cantidad de cuadros de un tramo marcado contaba uno de menos en algunos cortes.
- El archivo de recuperación guarda también el recorte y el desfase.

## [3.5 beta] - 2026-12-11

Pedido del usuario sobre la 3.4 beta (09/12: un dibujo que dure más de un cuadro) y sus respuestas a la propuesta de
diseño, aprobadas por Juan Manuel el 11/12. Requisitos: `docs/requisitos/REQUISITOS-3.5.md`; spec:
`docs/specs/2026-12-duracion-dibujos/SPEC.md`.

### Nuevo
- **Dibujos que duran varios cuadros**: en el panel de notas, debajo de la nota, «Dura [N] cuadros ☐ Todo el clip»
  para el dibujo del cuadro actual. «Todo el clip» lo hace durar hasta el final de su clip, aunque después cambie de
  largo. La nota dura lo mismo que su dibujo (REQ-F1-01, F1-02).
- **Dibujar sobre un dibujo largo suma a ese mismo dibujo**. Si dos dibujos se pisan, se ven los dos y el que empieza
  después queda encima. Nunca se crea un dibujo nuevo por un cruce (REQ-F1-03).
- **Cortes**: el dibujo sigue pegado a la imagen (10 cuadros menos 2 borrados quedan en 8, y el panel dice
  «(10 en el original)»). Preferencias → Edición → «Los dibujos largos, al cortar cuadros» permite que mantengan su
  cantidad de cuadros (REQ-F1-04). Al copiar o cortar y pegar, cada dibujo viaja con su pedazo, como copia independiente (antes copiar no llevaba los dibujos) (REQ-F1-05).
- **Línea de tiempo**: una raya del largo de cada dibujo largo. En la lista de notas, «cuadros 12–41 · nota»
  (REQ-F1-06).
- **Exportar**: cada dibujo se ve todos sus cuadros, y su subtítulo dura lo mismo (el número del panel pasa a ser un
  mínimo: «cada nota dura al menos [N] cuadros») (REQ-F1-07).
- **Archivos**: `.firudibujos` formato 2 (el 1 se sigue leyendo), `.firuedit` versión 5 (sólo si hay dibujos largos),
  `.mkv` y recuperación guardan la duración (REQ-F1-08).

### Arreglado
- **Ctrl+Enter que saltaba una y otra vez sin alcanzar**: el salto de corrección aprende cuánto tarda en cada PC y, si
  un salto no ayudó, la próxima corrección es con la velocidad (REQ-F1-09).
- **Vulkan en el instalador**: el link «latest» de LunarG estaba roto; ahora se pregunta la última versión y se prueban
  sus nombres y las versiones anteriores. Actions (Windows) prueba esas direcciones (REQ-F1-10).

### Cambiado
- Versión 3.5 beta; instalador `Instalar.FiruPlayer.3.5.beta.exe` (REQ-F1-11).

## [3.4 beta] recompilada - 2026-12-10

Misma 3.4 beta, recompilada al pasar el proyecto a GitHub.
- El nombre que se ve pasa a ser **FiruPlayer**, todo junto: ventanas, menús, instalador, accesos directos y
  «Agregar o quitar programas». Lo interno no cambia (carpeta de instalación, preferencias, registros, `FiruPlayer.exe`).
  Al actualizar se borran los accesos viejos «Firu Player.lnk», así que no quedan dos.
- Licencia GPL-3.0. El instalador lleva `LICENSE` y `THIRD-PARTY-LICENSES.md`.
- El instalador se llama `Instalar.FiruPlayer.3.4.beta.exe`, sin espacios, igual que como lo muestra GitHub en la Release.

## [3.4 beta] - 2026-12-06

Feedback del usuario sobre la 3.3 beta (04/12, prueba de sincronía repetida, audio WA0062) y sus respuestas del 06/12.
Requisitos: `docs/requisitos/REQUISITOS-3.4.md`; spec: `docs/specs/2026-12-sincro-y-paneles/SPEC.md`.

### Arreglado
- **Desfase de Ctrl+Enter con loop**: cada ventana loopea sola y el salto del loop no tarda lo mismo en todas (en la
  PC del usuario, 8 a 10 cuadros, ±1 por vuelta), así que el desfase se iba sumando. Ahora, mientras dure el grupo de
  Ctrl+Enter, Firu compara cada ventana con la de referencia y corrige la que se corre: un poco de velocidad si es
  poco, un salto si es mucho. Una ventana sale del grupo si se la toca sola (REQ-E1-01).
- **La ventana nueva saltaba al centro** al terminar de cargar el video; ahora queda en cascada con la última abierta
  (REQ-E1-02).

### Cambiado
- **La paleta de dibujo ya no tapa el video**: va en una franja a la izquierda, arranca cerrada y se abre con la
  flechita del borde izquierdo (la ventana crece hacia ese lado). Menú Dibujos → «Herramientas de dibujo» (REQ-E1-04).
- **Flechitas en los bordes del video** para la paleta y las notas; aparecen al acercar el mouse al borde o sobre las
  barras. La botonera de arriba ya no tiene «Notas» (REQ-E1-05).
- **Registros**: `actividad.anteriores.log` guarda las últimas 20 sesiones (antes sólo una); `errores.log` marca cada
  inicio con la versión y no crece sin fin (REQ-E1-06).

### Agregado
- **Duración de la nota en el panel de notas** («Al exportar, cada nota dura N cuadros») (REQ-E1-03).

## [3.3 beta] - 2026-12-03

Feedback del usuario sobre la 3.2 beta (03/12) y sus registros. Requisitos: `docs/requisitos/REQUISITOS-3.3.md`; spec:
`docs/specs/2026-12-archivos-y-cps/SPEC.md`.

### Arreglado
- **Cuelgue al exportar o guardar**: el registro mostró que el programa quedaba trabado adentro de la ventana de
  Windows para elegir el archivo. Ahora Firu usa **su propia ventana de archivos** (abrir, guardar, exportar, importar,
  copia de WhatsApp). La de Windows se puede volver a elegir en Preferencias → General (REQ-D1-01).
- **Desfase con Ctrl+Enter** de un video exportado con notas: Firu lo leía con 29,972 cps y unos cuadros de más.
  Ahora toma los cps nominales cuando el promedio difiere menos de 1 % y cuenta los cuadros con la duración del video
  (no la del archivo) (REQ-D1-02).
- **Guardar (Ctrl+S) ya no mueve la ventana** al centro (REQ-D1-03).
- Se acabaron los «0xe24c4a02» en `errores.log`: mpv ya no carga sus scripts Lua incorporados (REQ-D1-04).

### Cambiado
- **Instalador `.exe`**: ahora lleva un script PowerShell común (`instalar.ps1`) y un zip común (`app.zip`) en vez del
  `.cmd` con PowerShell oculto, `Invoke-Expression` y los archivos en base64, que los antivirus confundían con un
  programa malicioso (el antivirus: «NSIS:MalwareX-gen»). Hace lo mismo, a la vista. Sin firma digital puede seguir habiendo
  avisos. El `.cmd` de siempre se sigue armando aparte (REQ-D1-07).

### Agregado
- Preferencias → Edición: **duración de cada nota como subtítulo** (en cuadros; de fábrica 1, como antes), con la
  aclaración de que algunos reproductores, como VLC, la necesitan más larga para mostrarla cuadro a cuadro (REQ-D1-05).

## [3.2 beta] - 2026-11-30

Feedback del usuario sobre la 3.1 beta (30/11). Requisitos: `docs/requisitos/REQUISITOS-3.2.md`; spec:
`docs/specs/2026-11-guardar-y-notas/SPEC.md`.

### Agregado
- **Guardar el trabajo con dibujos y notas** (REQ-C1-07..11):
  - **Guardar (Ctrl+S)** y **Guardar como… (Ctrl+Shift+S)**. La primera vez siempre pregunta dónde y con qué nombre;
    después Ctrl+S guarda en el mismo archivo.
  - **`.mkv`**: un solo archivo con el video, los dibujos y las notas. Firu Player lo abre con los dibujos y las notas
    editables; otros reproductores ven el video con las notas como subtítulo y un capítulo por dibujo. Un video sin
    cortes se copia sin volver a comprimir (segundos, sin pérdida).
  - **`.firuedit`**: la edición liviana que apunta a los originales, ahora también con los dibujos y las notas.
  - Con cortes o uniones pregunta «Edición» o «Video con dibujos» (con «Recordar» y en Preferencias → General).
- **Notas en archivos**: además del `.txt`, un `.srt` para cargarlas como subtítulo en VLC u otro reproductor. Al
  exportar se elige: subtítulo · .txt y .srt · sólo .txt · sólo .srt · no ponerlas (REQ-C1-05).

### Cambiado
- **Al cerrar con cambios** (cortes o dibujos): «Hiciste cambios. ¿Querés guardarlos?» Guardar / No guardar /
  Cancelar. Reemplaza al aviso de «dibujos sin exportar»; exportar un video ya no cuenta como guardar (REQ-C1-10).
- **Se sacó «Sobrescribir el video original»** (menú y Preferencias): el original no se toca nunca (REQ-C1-12).
- **Recuperación**: «Descartarlos» ya no borra al instante; quedan 7 días en `recuperar/descartados` (REQ-C1-13).

### Arreglado
- **Rayitas en la imagen** al pararse en un cuadro con nota como subtítulo: el subtítulo lo dibuja Firu Player con su
  propio rótulo y mpv ya no (REQ-C1-01).
- **La nota salía un cuadro antes en VLC**: el subtítulo empieza exactamente en el tiempo de su cuadro (el video se
  guarda en milisegundos, igual que el subtítulo), en Firu Player, mpv y VLC (REQ-C1-02).
- **`.txt` de notas**: se lee bien en el Bloc de notas (tildes y rayas) y ya no repite el número de cuadro:
  «Frame 10 — 0:09 — nota» (REQ-C1-04).
- **El clic que activa una ventana inactiva ya no reproduce** en Windows (aviso WM_MOUSEACTIVATE) (REQ-C1-06).

## [3.1 beta] - 2026-11-30

Correcciones del feedback del usuario sobre la 2.0 beta 3 (29/11). Trae todo lo de la 3.0 beta.

### Arreglado
- **Cierres de la 2.0 (explicados):** no venían del 29,97 ni del ajuste al cuadro. El registro de errores de la beta 2
  anotaba, leyendo la pila de todos los hilos, cada error interno de los scripts Lua de mpv (código 0xe24c4a02, que
  no es un cierre); esa lectura era la que rompía el programa. Ya estaba corregido desde la beta 3; ahora además mpv
  no carga esos scripts (el programa no los usa), así que `errores.log` queda limpio.
- **Dial / barra de tiempo:** mientras se arrastra, la imagen, el número de cuadro y el dibujo son siempre del mismo
  cuadro, y al soltar ya no se mueve. Moverse dentro del mismo cuadro no repite el salto.
- **Exportar:** antes de abrir la ventana del nombre (o de exportar para WhatsApp o sólo los dibujos), el texto a medio
  escribir queda como dibujo, se sale del modo dibujo y se pausa. Las veces que exportar se trabó, estaba en modo dibujo.
- **El clic que activa una ventana** tampoco da play cuando Windows avisa la activación después del clic.

### Agregado
- **Con varias ventanas suena sólo la ventana activa** (como QuickTime): dos copias del mismo audio desfasadas unos
  milisegundos se oían con eco. Al activar otra ventana, el sonido pasa a ésa. Se puede volver a «todas» en
  Preferencias → Ventana → Reproducción.
- **Vigilante de cuelgues:** si el programa deja de responder más de 20 s, `errores.log` anota dónde estaba cada hilo
  y la bitácora lo marca («CUELGUE»), para saber exactamente dónde se trabó.
- **Bitácora:** anota el modo dibujo y cada paso de exportar (ventana del nombre, imágenes de los dibujos, arranque y fin
  de FFmpeg).
- **Instalador:** si ya está instalada la misma versión pero de otra compilación, ofrece «Actualizar» (antes decía
  «Reparar»). Muestra la fecha de compilación.

## [3.0 beta] - 2026-11-28

Para que lo pueda usar cualquiera (no sólo el usuario original): un asistente de bienvenida con configuración rápida, y la
posibilidad de girar, espejar e inclinar el video.

### Agregado
- **Asistente de bienvenida** (sólo la primera vez, siempre salteable con «Saltar» o Esc):
  1. idioma (español / English, se traduce al instante);
  2. «¿Para qué lo vas a usar?»: Ver y comparar · Editar y cortar · Animación · Que quede como viene (sólo rellenan la pantalla siguiente);
  3. configuración rápida de seis ajustes (estilo de ventana, tiempo o cuadro, abrir en pausa, sonido al arrastrar, sonido con ← →, íconos de arriba);
  4. recorrido práctico sobre un video de práctica (se genera con FFmpeg, no entra en «Recientes»): reproducir, línea de tiempo, cuadro a cuadro, barras, cortar, zoom, exportar;
  5. atajos esenciales (se leen de los atajos actuales) y un resumen de lo elegido.
  Quien ya usaba el programa no lo ve solo: en la pantalla de inicio aparece, una sola vez, «Novedad: tutorial y configuración rápida».
- **Ayuda → Tutorial y configuración inicial**: repite el asistente y tiene una lección corta por tema (cortar, zoom,
  sumar, loop, dibujar, varias ventanas, girar, exportar). La pantalla de inicio tiene un botón **Tutorial**.
- **Girar y espejar** (Edición → Girar y espejar, y un botón en la barra de íconos), **por tramo**:
  - girar 90° a la derecha / izquierda (**Ctrl+R** / **Ctrl+Shift+R**), espejo horizontal / vertical (**Ctrl+H** / **Ctrl+Shift+H**),
    ángulo libre (**Ángulo…**, con vista previa; suma al giro que ya tenga) y restablecer;
  - se aplica a la selección I–O si hay, o a toda la película; «Desde el cabezal hasta el final» sólo desde el cabezal;
  - un solo paso de deshacer; los giros se guardan en el `.firuedit` (versión 3) y en la recuperación, y se exportan;
  - los dibujos giran con la imagen; el texto de los dibujos queda derecho;
  - si girar cambia el tamaño de la película, pregunta (seguir al primer tramo / mantener) y con un ángulo libre,
    qué hacer con las esquinas (bordes negros / agrandar para llenar). Las dos cosas están en Preferencias → Edición.
  - todos los atajos nuevos se pueden cambiar en Preferencias → Atajos.
- **Acerca de** nuevo: «Creado por Juan Manuel Alderete Núñez con colaboración de Gabriel Elías Sabsay», hora de compilación
  «(hora de Argentina)» y botones Copiar información, Tutorial, Licencias y créditos y Carpeta de preferencias.

### Agregado después (29/11/2026): correcciones del feedback del usuario (cierres inesperados) y de pantalla completa
- **Cierres de golpe** (parche «2.0 beta 3» llevado a la 3.0): al arrastrar la barra los saltos vuelven a ser crudos (el
  ajuste al cuadro queda sólo al soltar); Ctrl+Enter sólo salta las ventanas que no están ya en el cuadro de referencia y
  corrige sólo si la diferencia es de más de 3 cuadros; `faulthandler` sin volcar todos los hilos.
- **Bitácora** `actividad.log` en la carpeta de preferencias (termina con «CIERRE NORMAL»); si la vez anterior se cerró de golpe,
  al abrir avisa y deja `cierre-anormal.log`. **Ayuda → Abrir la carpeta de preferencias y registros**.
- **Pantalla completa**: ya no aparece el menú (Archivo, Edición…) ni los botones de ventana, que no respondían.
- **Línea de tiempo**: el cursor ahora se distingue siempre (antes, con el tema claro de Windows, se pintaba oscuro sobre la barra
  oscura): lo recorrido va en azul, el cursor es blanco con borde oscuro y los empalmes se ven claros.

### Cambiado
- Una edición `.firuedit` con giros es versión 3: una 3.0 avisa si abre una edición de versión más nueva. (Las versiones
  anteriores no pueden avisar y la verían sin giros.)
- **Ctrl+R** ahora gira a la derecha (antes no tenía función de fábrica).

### Pruebas
- Nuevas: `prueba_girar_modelo.py`, `prueba_girar_export.py`, `prueba_girar.py`, `prueba_bienvenida.py`, `prueba_acerca.py`.
- Conocido: `prueba_beta20` falla en este entorno de prueba (una comparación de cuadros con OpenGL por software que ya fallaba
  antes de esta versión).

## [2.0 beta 3] - 2026-11-28

Feedback del usuario sobre la beta 2: el programa se cerraba solo, sobre todo al arrastrar la barra y después de
varias reproducciones en loop con Ctrl+Enter. **No se pudo reproducir en Linux** (ni con 29,97 cps ni con loops
largos), así que esta versión hace dos cosas: saca los cambios de la beta 2 que podían ser la causa y agrega una
bitácora para ver qué estaba haciendo el programa cuando se cierra.

### Cambiado (por si era la causa)
- **Arrastrar la barra**: durante el arrastre los saltos vuelven a ser como en la beta 1 (al instante del mouse).
  El ajuste al cuadro de la beta 2 (para que soltar en el 10 no muestre el 11) queda sólo al **soltar**.
- **Ctrl+Enter**: sólo salta la ventana que no está ya en el cuadro de referencia (antes saltaban todas, y cada
  salto reinicia el audio), y la corrección posterior sólo actúa si la diferencia es de más de 3 cuadros.
  Cualquier error en una ventana se anota y no afecta a las demás.
- **Registro de errores**: se deja de volcar la traza de todos los hilos al registrar un fallo nativo.

### Agregado
- **Bitácora** `actividad.log` (carpeta de preferencias): una línea por hecho (abrir, arrastrar, soltar, play/pausa,
  loop, Ctrl+Enter, exportar, errores de mpv y de Python). Termina con «CIERRE NORMAL» si el programa se cerró bien.
- **Aviso de cierre de golpe**: si la última vez no terminó con «CIERRE NORMAL», al abrir ofrece abrir la carpeta, y
  deja la bitácora de esa corrida guardada como `cierre-anormal.log`.
- **Ayuda → Abrir la carpeta de preferencias y registros**: la carpeta es `%LOCALAPPDATA%\FiruPlayer` (AppData está
  oculta en Windows).

## [2.0 beta 2] - 2026-11-23

Correcciones del feedback del usuario sobre la 2.0 beta (23/11, tarde) y de la revisión del código. Los dibujos y las
notas de la 2.0 beta siguen igual; esto arregla cómo se exportan y varios detalles de uso.

### Corregido
- **Exportar con dibujos a 29,97 / 30 / 60 cps**: FFmpeg redondeaba los tiempos de los dibujos a una grilla de 25 cps,
  y los dibujos caían en otro cuadro, se repetían o faltaban (el usuario: faltaban los de los cuadros 10, 100 y 160 en un
  video de 29,97). Ahora los tiempos son exactos con cualquier cps (prueba: `pruebas/prueba_export_cps.py`).
- **Las notas como subtítulo** empiezan apenas antes de su cuadro: con el redondeo a milisegundos, 1 de cada 3 notas
  no se veía al pararse justo en su cuadro.
- **Soltar la barra en un cuadro** (por ejemplo el 10 o el 100) a veces mostraba el cuadro siguiente: ahora la
  imagen es la del cuadro que cuenta la barra.
- **Recuperación de dibujos**: si el mismo video ya está abierto, los dibujos van a esa ventana y no se abre otra.
  También se ofrecen los archivos de una corrida anterior aunque el número de proceso se repita después de reiniciar
  la PC (antes se podían saltear).
- **Ventanas nuevas**: no se abren exactamente arriba de otra; se corren en diagonal para que se note que se abrió una.
- **Ctrl+Enter** ahora alinea: todas las ventanas se paran en el cuadro de la ventana activa y arrancan juntas
  (las que ya reproducían también). Antes cada una seguía desde donde estaba, y las copias en loop se desfasaban.
- **Tamaño de la letra**: el desplegable usa fondo oscuro y letras claras, como el resto de la paleta.
- **Errores**: si algo falla, el programa avisa y lo anota en `errores.log` (carpeta de preferencias), en vez de
  cerrarse (puede haber sido la causa de los cierres al exportar las notas en un `.txt`, que no se pudieron reproducir).

### Cambiado
- **Abrir un video ya no lo reproduce solo**. En Preferencias → Ventana → «Reproducir el video al abrirlo» (apagado).
- **El clic que trae una ventana al frente no cuenta como play**. En Preferencias → Ventana → «El clic que activa la
  ventana también hace play / pausa» (apagado).

## [2.0 beta] - 2026-11-23

Junta lo que se pidió para la 1.2 (`REQUISITOS-1.2.md`, REQ-B3-01 a REQ-B3-13) y los **dibujos sobre el video**
(`docs/requisitos/REQUISITOS-2.0.md`, REQ-B4-01 a REQ-B4-19; SPEC en `docs/specs/2026-11-dibujos/SPEC.md`).

### Agregado: dibujos y notas
- **Modo dibujo** con **Tab** (o el botón Dibujar): pausa el video y arrastrar dibuja en el cuadro actual. Lápiz, goma,
  flecha y texto (5 tamaños, reborde del color contrario; el texto ya puesto no se edita), 7 colores y «Otro…»,
  grosor y **transparencia** del dibujo entero. Zoom con la rueda y mover la imagen con el botón del medio o derecho.
  La tableta anda como un mouse (REQ-B4-01 a 04).
- **Un dibujo es de un cuadro** y queda **pegado a la imagen** aunque se corte o se pegue. Se ve en pausa o cuadro por
  cuadro; marcas rojas en la línea de tiempo; Ctrl+→ / Ctrl+← saltan entre dibujos (REQ-B4-05, 06).
- **Panel de notas** a la derecha (tecla **N**): una nota por dibujo; elegirla va a su cuadro. En pantalla completa
  el panel ocupa su franja (REQ-B4-07).
- Los dibujos **no se guardan solos**: al cerrar o abrir otra cosa avisa («Exportar dibujos… / Cerrar sin guardar /
  Cancelar»). Si el programa se cuelga, al volver a abrir ofrece **recuperarlos** (REQ-B4-08, 09).
- **Exportar con los dibujos** (cada uno un cuadro, en su lugar): pregunta con / sin dibujos y qué hacer con las
  notas (subtítulo o archivo de texto). Con dibujos no se cambian los cps. Marcas de **capítulo** por dibujo en MP4,
  MOV y MKV (REQ-B4-10, 14).
- **Exportar / importar sólo los dibujos** (`.firudibujos`): por número de cuadro, escalados al ancho; los que no
  entran se descartan con aviso; si el cuadro ya tiene dibujo, pregunta (REQ-B4-11).
- **Re-render**: si un original con dibujos cambia, pregunta si mantenerlos o borrarlos (REQ-B4-12).
- **Copiar según el modo**: en modo video sólo el video; en modo dibujo sólo el dibujo. Las copias son independientes;
  cortar y pegar (mover) se lleva los dibujos (REQ-B4-13).
- **Deshacer** único para cortes y dibujos, con la cantidad de pasos en Preferencias → Edición (de fábrica 200) y un
  tope de memoria (10 % de la RAM, hasta 256 MB) (REQ-B4-18, 19).
- **Acerca de** muestra la versión y la fecha y hora de compilación (REQ-B4-16).
- Instalador **`.exe`** (instala o actualiza) (REQ-B4-17).

### Agregado
- **Imágenes**: una imagen soltada pregunta cuántos cuadros dura (arranca en 1); varias entran 1 cuadro cada una, en
  orden natural de nombre; en una ventana vacía pregunta los cps (y con una sola imagen, también la duración). Entra
  exactamente lo que se suelta. También se abren con doble clic / «Abrir» (REQ-B3-01).
- **Tamaño distinto**: nunca se recorta ni se estira: encaja con bordes negros sin agrandar, en pantalla y al
  exportar. Otras opciones en Preferencias → Edición (REQ-B3-13a).
- **Ventana de pregunta común** con «No volver a preguntar» (Preferencias) y «No volver a preguntar en esta edición»
  (se guarda en el `.firuedit`) (REQ-B3-12).
- **Idioma** español / inglés (Preferencias → General; de fábrica, el de Windows). Los atajos cambiados se mantienen
  (REQ-B3-10).
- **Instancia única**: abrir videos uno por uno desde Windows los abre en ventanas del mismo programa (REQ-B3-09).
- Preferencias: pestaña **Edición**; en Ventana: color de las barras fijas, velocidades, rueda del volumen, zoom en
  pantalla completa, qué abre el botón Atajos.

### Cambiado
- **Exportar** y la **chinche** van arriba, en el renglón del nombre. Exportar ya no tiene formato predeterminado:
  siempre despliega la lista; **Ctrl+E** abre la misma lista (REQ-B3-03).
- **Super play** (Ctrl+Enter): play en todas las ventanas, cada una desde su cuadro; ya no pausa (REQ-B3-09).
- Velocidades en **un botón** con la lista (REQ-B3-04). Volumen: sólo el **parlante**; la barrita aparece al pasar
  el mouse y la **rueda** cambia el volumen (REQ-B3-05). Menos espacio en la barra de abajo (REQ-B3-06).
- Barra de íconos sin Exportar ni + / − del zoom (las teclas siguen) (REQ-B3-07).
- Botón Atajos y F1 → **Preferencias → Atajos**, con el detalle de cada atajo (REQ-B3-08).
- Barras fijas en **gris oscuro** aunque Windows esté en modo claro (REQ-B3-11).
- Las ediciones se guardan con `"version": 2` (suman imágenes, «no preguntar» y tamaño). Las de la 1.1 se abren igual.

### Corregido
- Doble clic con zoom → pantalla completa manteniendo el zoom (REQ-B3-02).
- Soltar en el último cuadro dejaba un pedacito de menos de un cuadro al final de la película.

## [1.1 beta] - 2026-11-21

Pedidos de los audios del usuario del 20/11/2026 (las notas internas del proyecto en el proyecto: REQ-B2-01 a REQ-B2-13).

### Cambiado
- **Nuevo nombre: Firu Player** (antes GabyPlayer). Ícono nuevo (play con orejas).
- **Ventana sin marco de Windows**: sólo el video. Las barras flotan encima y aparecen al pasar el mouse; arriba van
  el menú, el nombre y minimizar / maximizar / cerrar (REQ-B2-13).
- **Barra de abajo en un solo renglón** (REQ-B2-01).
- **Alt** (sola) fija o suelta las barras; Alt+F4, Alt+Tab y las demás combinaciones no la tocan. Chinche en la barra.
- **Íconos de arriba plegables**: flechita o tecla **A**; escondidos de fábrica (REQ-B2-02).
- Arrastrar el video mueve la ventana (clic sin mover = play/pausa; con zoom = pan). Bordes para agrandar.
- **Soltar videos sobre la ventana: se meten después del cuadro actual** (en el primer cuadro, al principio; en el
  último, al final) (REQ-B2-05).
- **Tiempo corto** sin ceros de más (`4:05`, `1:04:05`, `2:01:04:05`); se sacó el reloj de duración total
  (REQ-B2-07, REQ-B2-09).
- La miniatura sobre la línea de tiempo se esconde mientras se hace clic y arrastra (REQ-B2-06).
- De fábrica: sin audio al pasar el mouse y WhatsApp no abre nada (sólo exporta y copia) (REQ-B2-11).
- Ediciones nuevas: `.firuedit`. Las `.gabyedit` se siguen abriendo.

### Agregado
- **Audio por cuadro al arrastrar**: suena un pedacito (3 cuadros de fábrica) y silencio; si se arrastra rápido,
  suena de corrido. Cantidad en cuadros o segundos en Preferencias → Sonido (REQ-B2-03).
- Opción: audio también con las flechas ← → (apagada de fábrica) (REQ-B2-04).
- **Clic sobre el tiempo**: número de cuadro total, contando desde 1 (REQ-B2-08).
- **Volumen** (barrita, ↑ ↓) y **silencio** (parlante o M), recordados (REQ-B2-10).
- **Preferencias → Atajos de teclado**: ver y cambiar cualquier atajo («Modificar…» y apretar la combinación; avisa
  si ya la usa otra acción; volver a los de fábrica).
- Botón **Rehacer** en los íconos. Preferencias en pestañas (General, Sonido, Ventana, Atajos).
- Las preferencias, loops y recientes de GabyPlayer se copian solos la primera vez.
- Instalador: si encuentra GabyPlayer 1.0, lo reemplaza, reusa lo ya bajado (Python, libmpv, FFmpeg) y lo quita de
  Windows.

### Corregido
- Arrastrando rápido en la línea de tiempo, el audio de la vista previa ya no se atrasa ni salta sin parar.
- Rehacer: Ctrl+Shift+Z y Ctrl+Y andan (probado con el teclado en la prueba automática). Si en la PC del usuario sigue
  sin andar, puede ser un atajo de Windows o de otro programa: se puede cambiar en Preferencias → Atajos.

## [1.0 beta] - 2026-11-19
- Primera versión para el usuario (GabyPlayer).
