"""Textos en inglés de FiruPlayer (Preferencias → General → Idioma).

La clave es el texto en español tal como está en el código (dentro de _() o tr()). Lo que no está acá se ve en
español. Los {a0}, {name}… son datos que se completan solos: tienen que quedar iguales.
"""

EN = {
    # --- menús y acciones ---
    "&Archivo": "&File", "Archivo": "File",
    "&Edición": "&Edit", "Edición": "Edit",
    "&Reproducción": "&Playback", "Reproducción": "Playback",
    "&Ver": "&View", "Ver": "View",
    "&Sonido": "&Sound", "Sonido": "Sound",
    "A&yuda": "&Help", "Ayuda": "Help",
    "Nuevo": "New",
    "Abrir": "Open", "Abrir…": "Open…",
    "Abrir reciente": "Open recent",
    "Guardar": "Save",
    "Guardar como": "Save as", "Guardar como…": "Save as…",
    "Guardar (como diga Preferencias)": "Save (as set in Preferences)",
    "Guardar sobrescribiendo el video": "Save overwriting the video",
    "Exportar": "Export",
    "Elegir el formato": "Choose the format", "Elegir el formato…": "Choose the format…",
    "Más formatos": "More formats", "Más formatos…": "More formats…",
    "(MOV, MKV, WebM, AVI, MXF, GIF, imágenes, solo audio…)": "(MOV, MKV, WebM, AVI, MXF, GIF, images, audio only…)",
    "Preferencias": "Preferences", "Preferencias…": "Preferences…",
    "Cerrar video": "Close video",
    "Cerrar ventana": "Close window",
    "Salir": "Quit",
    "Deshacer": "Undo", "Rehacer": "Redo",
    "Cortar": "Cut", "Copiar": "Copy", "Pegar": "Paste",
    "Borrar": "Delete",
    "Borrar (tramo marcado o cuadro actual)": "Delete (marked range or current frame)",
    "Recortar": "Trim",
    "Recortar a la selección": "Trim to selection",
    "Entrada": "In", "Salida": "Out",
    "Marcar entrada": "Mark in", "Marcar salida": "Mark out",
    "Seleccionar todo": "Select all",
    "Quitar selección": "Clear selection",
    "Play / pausa": "Play / pause",
    "Loop": "Loop",
    "Velocidad": "Speed",
    "Más lento": "Slower", "Más rápido": "Faster",
    "Cuadro siguiente": "Next frame", "Cuadro anterior": "Previous frame",
    "Adelantar 1 segundo": "Forward 1 second", "Retroceder 1 segundo": "Back 1 second",
    "Ir al principio": "Go to start", "Ir al final": "Go to end",
    "Ir a la entrada": "Go to in point", "Ir a la salida": "Go to out point",
    "Reproducir todas las ventanas a la vez": "Play all windows at once",
    "Todas": "All",
    "Acercar": "Zoom in", "Alejar": "Zoom out",
    "Zoom +": "Zoom +", "Zoom −": "Zoom −",
    "Sin zoom": "No zoom",
    "Ajustar la ventana al video": "Fit window to video",
    "Pantalla completa": "Full screen", "Pantalla": "Screen",
    "Salir de pantalla completa / quitar selección": "Exit full screen / clear selection",
    "Mostrar los íconos de arriba": "Show the icons at the top",
    "Fijar las barras": "Pin the bars",
    "\tAlt": "\tAlt",
    "Fijar / soltar las barras": "Pin / unpin the bars",
    "Cerrar la ventana": "Close the window",
    "Silenciar": "Mute",
    "Subir volumen": "Volume up", "Bajar volumen": "Volume down",
    "Atajos de teclado": "Keyboard shortcuts", "Atajos": "Shortcuts",
    "Acerca de FiruPlayer": "About FiruPlayer",
    "Acerca de {a0}": "About {a0}",
    " (hora de Argentina)": " (Argentina time)",
    "Reproductor y editor liviano para revisar y editar video.": "Lightweight player and editor for reviewing and editing video.",
    "Creado por Juan Manuel Alderete Núñez con colaboración de Gabriel Elías Sabsay.":
        "Created by Juan Manuel Alderete Núñez with the collaboration of Gabriel Elías Sabsay.",
    "Usa mpv (reproducción) y FFmpeg (exportación).": "Uses mpv (playback) and FFmpeg (export).",
    "Copiar información": "Copy information",
    "Copia la versión y los datos de tu equipo, para pegarlos cuando pidas ayuda.":
        "Copies the version and your computer's details, to paste when you ask for help.",
    "¡Copiado!": "Copied!",
    "Tutorial": "Tutorial",
    "Licencias y créditos…": "Licenses and credits…", "Licencias y créditos": "Licenses and credits",
    "Carpeta de preferencias": "Preferences folder",
    "Ahí está «errores.log», por si hay que mandarlo.": "errores.log is in there, in case it needs to be sent.",
    "Cerrar": "Close", "Sistema": "System", "Licencia": "License",
    "Conexión con mpv": "Connection to mpv", "Exportación y miniaturas": "Export and thumbnails",
    "Ventanas y botones": "Windows and buttons", "Lenguaje del programa": "The program's language",
    "FiruPlayer usa estos programas libres. El instalador no los incluye: los baja de sus sitios oficiales.":
        "FiruPlayer uses these free programs. The installer doesn't include them: it downloads them from their official sites.",
    "Herramientas": "Tools",
    "(vacío)": "(empty)",

    # --- detalle de los atajos ---
    "Abre una ventana vacía, para pegar tramos o soltar videos.": "Opens an empty window, to paste ranges or drop videos.",
    "Abre videos, imágenes o ediciones (.firuedit). Cada uno en su ventana.":
        "Opens videos, images or edits (.firuedit). Each one in its own window.",
    "De fábrica guarda como edición: apunta a los originales y recuerda los cortes. Se cambia en Preferencias → "
    "General.": "By default it saves as an edit: it points to the originals and remembers the cuts. Change it in "
                "Preferences → General.",
    "Genera el video de nuevo con los cambios y reemplaza el archivo.":
        "Renders the video again with the changes and replaces the file.",
    "Despliega la lista de formatos para exportar, igual que el botón Exportar de arriba.":
        "Opens the list of export formats, same as the Export button at the top.",
    "Exportar eligiendo formato, códec, calidad, tamaño, cuadros por segundo y audio.":
        "Export choosing the format, codec, quality, size, frame rate and audio.",
    "Vuelve atrás el último cambio de la edición.": "Takes back the last change to the edit.",
    "Vuelve a hacer lo que se deshizo.": "Does again what was undone.",
    "Borra el tramo marcado con I / O y une lo que queda. Sin tramo marcado, borra el cuadro actual.":
        "Deletes the range marked with I / O and joins what is left. With no range marked, deletes the current frame.",
    "Se queda sólo con el tramo marcado.": "Keeps only the marked range.",
    "El cuadro actual es el primero del tramo marcado.": "The current frame is the first one of the marked range.",
    "El cuadro actual es el último del tramo marcado.": "The current frame is the last one of the marked range.",
    "Pega antes del cuadro actual. Sirve entre ventanas.": "Pastes before the current frame. Works between windows.",
    "Repite el video (se recuerda por archivo). Con un tramo marcado, repite sólo el tramo.":
        "Repeats the video (remembered per file). With a marked range, repeats only that range.",
    "Super play: todas las ventanas se paran en el cuadro de la ventana activa y arrancan juntas.":
        "Super play: every window jumps to the active window's frame and they all start together.",
    "Abrir la carpeta de preferencias y registros": "Open the preferences and logs folder",
    "La última vez FiruPlayer se cerró de golpe.\n\nQuedó anotado lo que estaba haciendo. Si querés ayudar a arreglarlo, mandame los archivos «cierre-anormal.log» y «errores.log» de la carpeta que se abre.":
        "Last time FiruPlayer closed abruptly.\n\nWhat it was doing was written down. If you want to help fix it, send me the files «cierre-anormal.log» and «errores.log» from the folder that opens.",
    "Abrir la carpeta": "Open the folder",
    "Ahora no": "Not now",
    "Reproducción": "Playback",
    "Reproducir el video al abrirlo": "Play the video when it opens",
    "El clic que activa la ventana también hace play / pausa": "The click that activates a window also plays / pauses",
    "Con varias ventanas, sólo suena la ventana activa": "With several windows, only the active window plays sound",
    "De fábrica el video se abre en pausa, y el clic que trae una ventana al frente no hace play: los clics siguientes sí.":
        "By default a video opens paused, and the click that brings a window to the front doesn't play: later clicks do.",
    "Pasó un error inesperado: {a0}\n\nQuedó anotado en:\n{a1}\n\nPodés seguir trabajando. Si se repite, mandame ese archivo.":
        "An unexpected error happened: {a0}\n\nIt was written to:\n{a1}\n\nYou can keep working. If it happens again, send me that file.",
    "También con un clic en el video (sin zoom).": "Also with a click on the video (without zoom).",
    "Avanza un cuadro. En Preferencias → Sonido se puede pedir que suene.":
        "Goes forward one frame. In Preferences → Sound you can make it play sound.",
    "Retrocede un cuadro.": "Goes back one frame.",
    "25 % · 50 % · 100 % · 200 %, con audio.": "25 % · 50 % · 100 % · 200 %, with sound.",
    "Zoom. También con la rueda del mouse, hacia donde apunta.": "Zoom. Also with the mouse wheel, towards the pointer.",
    "Menos zoom.": "Less zoom.",
    "Quita el zoom y recentra. También con el botón del medio del mouse.":
        "Removes the zoom and recenters. Also with the middle mouse button.",
    "También con doble clic en el video (con zoom, lo mantiene). Esc para salir.":
        "Also with a double click on the video (keeps the zoom). Esc to exit.",
    "Muestra o esconde la barra de íconos. También con la flechita de arriba.":
        "Shows or hides the icon bar. Also with the little arrow at the top.",
    "Las barras quedan fijas por fuera del video (otra vez: vuelven a flotar). No se puede cambiar.":
        "The bars stay pinned outside the video (again: they float again). Can't be changed.",
    "Como en cualquier programa de Windows. No se puede cambiar.": "Like in any Windows program. Can't be changed.",
    "También con un clic en el parlante.": "Also with a click on the speaker.",
    "También con la rueda del mouse sobre el parlante.": "Also with the mouse wheel over the speaker.",
    "Abre esta lista (Preferencias → Atajos de teclado).": "Opens this list (Preferences → Keyboard shortcuts).",

    # --- ventana ---
    "Arrastrá videos acá": "Drag videos here",
    "Si arrastrás varios, se suman uno detrás del otro en la misma línea de tiempo.":
        "If you drag several, they are added one after the other on the same timeline.",
    "Abrir video…": "Open video…", "Abrir video": "Open video",
    "Recientes": "Recent",
    "Play / pausa (Espacio)": "Play / pause (Space)",
    "Quitar zoom (0 o botón del medio del mouse)": "Remove zoom (0 or middle mouse button)",
    "Cuadro anterior (←)": "Previous frame (←)", "Cuadro siguiente (→)": "Next frame (→)",
    "Clic: cambia entre timecode y número de cuadro": "Click: switch between timecode and frame number",
    "Repetir en loop (Ctrl+L). Si hay un tramo marcado, repite sólo ese tramo.":
        "Loop (Ctrl+L). If a range is marked, only that range repeats.",
    "Velocidad con audio  ([ más lento   ] más rápido)": "Speed with sound  ([ slower   ] faster)",
    "Volumen (↑ ↓)": "Volume (↑ ↓)",
    "Volumen: {a0} %  (↑ ↓)": "Volume: {a0} %  (↑ ↓)",
    "Silenciar (M)": "Mute (M)", "Volver a escuchar (M)": "Unmute (M)",
    "Exportar ▾": "Export ▾",
    "Exportar el video (Ctrl+E): elegí el formato": "Export the video (Ctrl+E): choose the format",
    "Fijar las barras (Alt)": "Pin the bars (Alt)",
    "Mostrar / esconder los íconos (A)": "Show / hide the icons (A)",
    "Minimizar": "Minimize", "Maximizar": "Maximize", "Restaurar": "Restore", "Cerrar": "Close",
    "Número de cuadro (desde 1). Clic: ver timecode": "Frame number (from 1). Click: show timecode",
    "Timecode (el último número son los cuadros). Clic: ver número de cuadro":
        "Timecode (the last number is frames). Click: show frame number",
    "{a0} cuadros": "{a0} frames",
    "Largo del tramo marcado (I / O)": "Length of the marked range (I / O)",
    "{a0:.1f}x  ·  quitar zoom": "{a0:.1f}x  ·  remove zoom",
    "Guardar como edición: guarda los cortes sin tocar los originales":
        "Save as edit: saves the cuts without touching the originals",
    "Se cambia en Archivo → Preferencias.": "Change it in File → Preferences.",
    "Sin título": "Untitled",

    # --- abrir / soltar / imágenes ---
    "Videos, imágenes y ediciones": "Videos, images and edits",
    "Ediciones": "Edits", "Imágenes": "Images", "Todos los archivos": "All files",
    "No encontré estos archivos de la edición:\n\n": "I couldn't find these files of the edit:\n\n",
    "No pude abrir {a0}:\n\n{a1}": "I couldn't open {a0}:\n\n{a1}",
    "No pude agregar {name}:\n\n{e}": "I couldn't add {name}:\n\n{e}",
    "No pude agregar las imágenes:\n\n{e}": "I couldn't add the images:\n\n{e}",
    "¿A cuántos cuadros por segundo va la película?": "How many frames per second is the movie?",
    "¿A cuántos cuadros por segundo va la película y cuánto dura la imagen?":
        "How many frames per second is the movie, and how long is the image?",
    "¿Cuántos cuadros dura «{name}»?": "How many frames does “{name}” last?",
    "¿Cuánto dura «{name}»?": "How long does “{name}” last?",
    "¿Cuántos cuadros dura cada una de las {n} imágenes?": "How many frames does each of the {n} images last?",
    "Cuadros por segundo": "Frames per second",
    "Duración": "Duration", "cuadros": "frames", "segundos": "seconds",
    "Hay videos o imágenes de otro tamaño que la película ({w}×{h}). ¿Qué hago?":
        "Some videos or images have a different size than the movie ({w}×{h}). What should I do?",
    "Encajar sin agrandar": "Fit without enlarging", "Encajar agrandando": "Fit, enlarging",
    "Estirar": "Stretch", "Llenar recortando": "Fill, cropping",
    "«Encajar» no recorta ni deforma: deja bordes negros.": "“Fit” doesn't crop or distort: it leaves black borders.",

    # --- ventana de pregunta ---
    "Aceptar": "OK", "Cancelar": "Cancel",
    "No volver a preguntar": "Don't ask again",
    "Podés cambiarlo en Preferencias → {tab}": "You can change it in Preferences → {tab}",
    "No volver a preguntar en esta edición": "Don't ask again in this edit",

    # --- edición, guardar ---
    "Marcá primero un tramo con I (entrada) y O (salida).": "First mark a range with I (in) and O (out).",
    "Hay cambios sin guardar.": "There are unsaved changes.",
    "Sobrescribir el video": "Overwrite the video", "Sobrescribir": "Overwrite",
    "No guardar": "Don't save",
    "Guardar como edición": "Save as edit",
    "Edición de FiruPlayer (*{a0})": "FiruPlayer edit (*{a0})",
    "Esta película no viene de un único video, así que no hay nada para sobrescribir.\n\nUsá «Guardar como edición» "
    "o Archivo → Exportar.": "This movie doesn't come from a single video, so there is nothing to overwrite.\n\n"
                            "Use “Save as edit” or File → Export.",
    "No hay cambios para guardar.": "There are no changes to save.",
    "Se va a reemplazar «{name}» con los cambios.": "“{name}” will be replaced with the changes.",
    "El video se genera de nuevo, puede tardar un poco.": "The video is rendered again, it may take a while.",
    "No pude guardar:\n\n{a0}": "I couldn't save:\n\n{a0}",
    "No puedo sobrescribir este tipo de archivo. Usá Archivo → Exportar o Guardar como edición.":
        "I can't overwrite this kind of file. Use File → Export or Save as edit.",
    "No pude reemplazar el archivo (¿está abierto en otro programa?):\n\n{a0}\n\nEl resultado quedó en:\n{a1}":
        "I couldn't replace the file (is it open in another program?):\n\n{a0}\n\nThe result is at:\n{a1}",

    # --- exportar ---
    "Exportar — {a0}": "Export — {a0}",
    "Video (*{a0})": "Video (*{a0})",
    "Exportar — elegí carpeta y nombre (se numeran: nombre_00001…)":
        "Export — choose folder and name (they get numbered: name_00001…)",
    "Elegí otro nombre: ese archivo se usa en esta película. Para reemplazarlo usá Archivo → Guardar → Sobrescribir.":
        "Choose another name: that file is used in this movie. To replace it use File → Save → Overwrite.",
    "Elegí otro nombre: ese archivo se usa en esta película.": "Choose another name: that file is used in this movie.",
    "No encontré ffmpeg. Tiene que estar en la misma carpeta que el programa.":
        "I couldn't find ffmpeg. It has to be in the same folder as the program.",
    "No puedo exportar:\n\n{a0}": "I can't export:\n\n{a0}",
    "Listo: {a0} imágenes en\n{a1}": "Done: {a0} images in\n{a1}",
    "Listo: {a0}  ({a1:.1f} MB)": "Done: {a0}  ({a1:.1f} MB)",
    "Preparando…": "Preparing…", "Preparando": "Preparing",
    "Exportando — {a0}": "Exporting — {a0}",
    "Exportando… {a0:.1f} %": "Exporting… {a0:.1f} %",
    "faltan ~{a0} min {a1:02d} s": "~{a0} min {a1:02d} s left",
    "faltan ~{a0} s": "~{a0} s left",
    "Falló la exportación:\n\n": "The export failed:\n\n",
    "Exportar — más formatos": "Export — more formats",
    "Formato": "Format", "Códec de video": "Video codec", "Calidad": "Quality", "Tamaño": "Size",
    "Audio": "Audio", "Formato de audio": "Audio format", "Imagen": "Image",
    "Exportar…": "Export…",
    "{a0}  (no disponible)": "{a0}  (not available)",
    "Va a quedar: ": "Result: ",
    "Se guarda una imagen por cuadro, numeradas: nombre_00001, nombre_00002…":
        "One image per frame is saved, numbered: name_00001, name_00002…",
    "Se guarda una imagen por cuadro, numeradas: nombre_00001, nombre_00002":
        "One image per frame is saved, numbered: name_00001, name_00002",
    "Los GIF no tienen sonido y pesan mucho: conviene bajar el tamaño y los cuadros por segundo.":
        "GIFs have no sound and are heavy: better lower the size and the frame rate.",
    "Para WhatsApp (lo deja listo para mandar)": "For WhatsApp (ready to send)",
    "Para Instagram": "For Instagram",
    "H.264 alta calidad": "H.264 high quality",
    "ProRes 422 HQ (para seguir editando)": "ProRes 422 HQ (to keep editing)",
    "cps": "fps", "audio": "audio",
    "MP4 (.mp4)": "MP4 (.mp4)", "QuickTime (.mov)": "QuickTime (.mov)", "Matroska (.mkv)": "Matroska (.mkv)",
    "GIF animado (.gif)": "Animated GIF (.gif)",
    "Secuencia de imágenes (una por cuadro)": "Image sequence (one per frame)",
    "Solo audio": "Audio only",
    "HAP (para VJ)": "HAP (for VJ)",
    "FFV1 (sin pérdida)": "FFV1 (lossless)", "Ut Video (sin pérdida)": "Ut Video (lossless)",
    "PNG (sin pérdida)": "PNG (lossless)", "FLAC (sin pérdida)": "FLAC (lossless)",
    "Sin compresión": "Uncompressed",
    "PCM 16 bits (sin compresión)": "PCM 16 bit (uncompressed)", "PCM 24 bits (sin compresión)": "PCM 24 bit (uncompressed)",
    "WAV 16 bits": "WAV 16 bit", "WAV 24 bits": "WAV 24 bit",
    "Sin audio": "No audio",
    "Máxima": "Maximum", "Alta": "High", "Media": "Medium", "Baja": "Low",
    "Original": "Original", "La mitad": "Half", "Un cuarto": "A quarter",
    "23,976": "23.976", "29,97": "29.97", "59,94": "59.94",
    "No encontré ffprobe (tiene que estar al lado del programa).":
        "I couldn't find ffprobe (it has to be next to the program).",
    "ffprobe falló": "ffprobe failed",
    "No pude leer la imagen.": "I couldn't read the image.",
    "No pude leer la duración del archivo.": "I couldn't read the file's duration.",
    "Es una imagen: hace falta saber cuántos cuadros dura.": "It's an image: I need to know how many frames it lasts.",
    "Este video no tiene audio.": "This video has no audio.",
    "No hay video para exportar.": "There is no video to export.",

    # --- WhatsApp ---
    "Arrastrá esto al chat de WhatsApp": "Drag this to the WhatsApp chat",
    "{a0:.1f} MB  ·  arrastrame al chat": "{a0:.1f} MB  ·  drag me to the chat",
    "Listo para WhatsApp": "Ready for WhatsApp",
    "El video está listo para mandar": "The video is ready to send",
    "{a0}\n1. Entrá al chat al que se lo querés mandar.\n2. Apretá Ctrl+V (ya está copiado), o arrastrá el video de "
    "abajo al chat.\n3. Tocá Enviar en WhatsApp.":
        "{a0}\n1. Go to the chat you want to send it to.\n2. Press Ctrl+V (it's already copied), or drag the video "
        "below to the chat.\n3. Press Send in WhatsApp.",
    "Es un archivo temporal: se borra cuando cerrás FiruPlayer.":
        "It's a temporary file: it's deleted when you close FiruPlayer.",
    "Abrir WhatsApp": "Open WhatsApp", "WhatsApp Web": "WhatsApp Web",
    "Copiar de nuevo": "Copy again",
    "Guardar una copia…": "Save a copy…", "Guardar una copia": "Save a copy",
    "Listo": "Done",
    "Video (*.mp4)": "Video (*.mp4)",
    "Se abrió WhatsApp.": "WhatsApp was opened.",
    "Se abrió WhatsApp Web en el navegador.": "WhatsApp Web was opened in the browser.",
    "No pude guardar la copia:\n\n{a0}": "I couldn't save the copy:\n\n{a0}",
    "Exportar para WhatsApp": "Export for WhatsApp",
    "Cuando termina de exportar (el video queda copiado para pegarlo con Ctrl+V):":
        "When the export finishes (the video is copied, to paste it with Ctrl+V):",

    # --- atajos ---
    "Nuevo atajo": "New shortcut",
    "Apretá la combinación de teclas para:\n«{a0}»": "Press the key combination for:\n“{a0}”",
    "Por ejemplo Ctrl+Shift+Z, o una sola tecla como A.   Esc: cancelar":
        "For example Ctrl+Shift+Z, or a single key like A.   Esc: cancel",
    "Elegí una acción y tocá «Modificar…»: después apretá la combinación de teclas nueva.\n«Alt» sola (fijar las "
    "barras) y Alt+F4 (cerrar) no se pueden cambiar.":
        "Choose an action and press “Change…”, then press the new key combination.\n“Alt” alone (pin the bars) and "
        "Alt+F4 (close) can't be changed.",
    "Menú": "Menu", "Acción": "Action", "Atajo": "Shortcut",
    "Modificar…": "Change…", "Modificar": "Change",
    "Agregar otro…": "Add another…", "Agregar otro": "Add another",
    "Quitar": "Remove", "De fábrica": "Default", "Todos de fábrica": "All to default",
    "Alt (sola)": "Alt (alone)", "(sin atajo)": "(no shortcut)",
    "<b>{a0}</b> — {a1}": "<b>{a0}</b> — {a1}", "<br>{a0}": "<br>{a0}",
    "Atajo en uso": "Shortcut in use",
    "{keys} ya lo usa «{action}».\n\n¿Se lo saco a esa acción y se lo pongo a esta?":
        "{keys} is already used by “{action}”.\n\nShould I take it from that action and give it to this one?",

    # --- Preferencias ---
    "General": "General", "Ventana": "Window",
    "Idioma": "Language", "El de Windows": "Same as Windows",
    "Se aplica al volver a abrir FiruPlayer. Si Windows no está en español ni en inglés, «El de Windows» usa inglés.":
        "Applies the next time you open FiruPlayer. If Windows is neither in Spanish nor in English, “Same as "
        "Windows” uses English.",
    "El idioma nuevo se ve al volver a abrir FiruPlayer.": "The new language shows the next time you open FiruPlayer.",
    "The new language shows the next time you open FiruPlayer.":
        "The new language shows the next time you open FiruPlayer.",
    "Botón «Guardar» y Ctrl+S": "“Save” button and Ctrl+S",
    "Guardar como edición (no toca los originales; recomendado)":
        "Save as edit (doesn't touch the originals; recommended)",
    "La primera vez pregunta el nombre; después guarda en el mismo archivo .firuedit.":
        "The first time it asks for a name; then it saves to the same .firuedit file.",
    "Preguntar antes de sobrescribir": "Ask before overwriting",
    "En el menú Archivo están las dos: «Guardar sobrescribiendo el video» y «Guardar como…».":
        "The File menu has both: “Save overwriting the video” and “Save as…”.",
    "No abrir nada (recomendado)": "Don't open anything (recommended)",
    "Abrir WhatsApp (la app de escritorio si está instalada; si no, WhatsApp Web)":
        "Open WhatsApp (the desktop app if installed; otherwise WhatsApp Web)",
    "Abrir siempre WhatsApp Web en el navegador": "Always open WhatsApp Web in the browser",
    "Al soltar una imagen": "When dropping an image",
    "Preguntar siempre cuánto dura": "Always ask how long it lasts",
    "Duración fija": "Fixed duration",
    "Varias imágenes juntas": "Several images together",
    "1 cuadro cada una": "1 frame each",
    "Preguntar una vez para todas": "Ask once for all of them",
    "Preguntar una por una": "Ask one by one",
    "Preguntar": "Ask", "Número fijo": "Fixed number",
    "Cuadros por segundo\n(en una ventana vacía)": "Frames per second\n(in an empty window)",
    "Entra exactamente lo que soltás: una imagen sola entra sola aunque el nombre parezca de una serie. Varias "
    "imágenes van en orden de nombre (2 antes que 10).":
        "Exactly what you drop goes in: a single image goes in alone even if its name looks like part of a series. "
        "Several images go in name order (2 before 10).",
    "Videos o imágenes de otro tamaño que la película": "Videos or images with a different size than the movie",
    "Encajar sin agrandar (bordes negros; recomendado)": "Fit without enlarging (black borders; recommended)",
    "Encajar agrandando (bordes negros)": "Fit, enlarging (black borders)",
    "Estirar (deforma)": "Stretch (distorts)",
    "Vale en la pantalla y al exportar. El tamaño de la película es el del primer video o imagen.":
        "Applies on screen and when exporting. The movie's size is the size of the first video or image.",
    "Preguntas": "Questions",
    "Si marcaste «No volver a preguntar» en alguna pregunta, con este botón vuelven a aparecer. Lo marcado «en esta "
    "edición» se guarda dentro de cada archivo .firuedit.":
        "If you ticked “Don't ask again” on a question, this button brings the questions back. What you ticked “in "
        "this edit” is saved inside each .firuedit file.",
    "Volver a preguntar todo": "Ask everything again",
    "Sonido en la línea de tiempo": "Sound on the timeline",
    "Escuchar el audio al arrastrar": "Hear the audio while dragging",
    "Escuchar el audio al pasar el mouse sin hacer clic (con el video en pausa)":
        "Hear the audio when moving the mouse without clicking (with the video paused)",
    "Escuchar el audio al avanzar cuadro por cuadro con las flechas ← →":
        "Hear the audio when stepping frame by frame with the ← → arrows",
    "En cada cuadro suena:": "Each frame plays:",
    "De fábrica: 3 cuadros (el cuadro y los de los costados): alcanza para escuchar una sílaba. Si arrastrás rápido, "
    "suena de corrido.": "Default: 3 frames (the frame and the ones beside it): enough to hear a syllable. If you "
                         "drag fast, it plays continuously.",
    "Usar el marco normal de Windows (barra de título arriba)": "Use the normal Windows frame (title bar at the top)",
    "De fábrica la ventana no tiene marco: sólo el video. Para moverla, arrastrá el video; para agrandarla, los "
    "bordes. Si algo de eso no anda bien en tu PC, prendé esta opción.":
        "By default the window has no frame: only the video. To move it, drag the video; to resize it, the edges. "
        "If any of that doesn't work well on your PC, turn this option on.",
    "Barras siempre fijas (por fuera del video) — también con Alt":
        "Bars always pinned (outside the video) — also with Alt",
    "Mostrar los íconos de arriba — también con la flechita o la tecla A":
        "Show the icons at the top — also with the little arrow or the A key",
    "Barras y botones": "Bars and buttons",
    "Barras fijas": "Pinned bars",
    "Gris oscuro, como cuando flotan": "Dark gray, like when they float",
    "Colores de Windows": "Windows colors",
    "Velocidades": "Speeds",
    "Un botón con la lista": "One button with the list",
    "Barrita con todas": "Small bar with all of them",
    "La rueda del mouse sobre el parlante cambia el volumen": "The mouse wheel over the speaker changes the volume",
    "Doble clic con zoom\n(pantalla completa)": "Double click with zoom\n(full screen)",
    "Mantener el zoom": "Keep the zoom", "Sacar el zoom": "Remove the zoom",
    "Botón Atajos y F1": "Shortcuts button and F1",
    "Preferencias → Atajos de teclado": "Preferences → Keyboard shortcuts",
    "Ventana de lectura (con «Modificar…»)": "Reading window (with “Change…”)",
    # --- 2.0: dibujos y notas ---
    "&Dibujos": "&Drawings", "Dibujos": "Drawings",
    "Modo dibujo": "Drawing mode", "Dibujar": "Draw",
    "Panel de notas": "Notes panel", "Notas": "Notes",
    "Dibujo siguiente": "Next drawing", "Dibujo anterior": "Previous drawing",
    "Borrar el dibujo de este cuadro": "Delete this frame's drawing",
    "Exportar sólo los dibujos…": "Export only the drawings…", "Exportar sólo los dibujos": "Export only the drawings",
    "Importar dibujos…": "Import drawings…", "Importar dibujos": "Import drawings",
    "Importé {n} dibujos.": "Imported {n} drawings.",
    "FiruPlayer se cerró sin que exportaras unos dibujos.": "FiruPlayer closed before you exported some drawings.",
    "Listo: {n} dibujos en\n{path}": "Done: {n} drawings in\n{path}",
    "Hay dibujos sin exportar.": "There are drawings that weren't exported.",
    "Compilado el {date} a las {time}": "Built on {date} at {time}",
    "Compilado: {a0}": "Built: {a0}",
    "Dibujos y deshacer": "Drawings and undo",
    "Pasos para deshacer": "Undo steps",
    "Exportar un video con dibujos": "Exporting a video with drawings",
    "Notas al exportar": "Notes when exporting",
    "Importar sobre un cuadro\ncon dibujo": "Importing over a frame\nthat has a drawing",
    "Quedaron {n} ventanas con dibujos.": "{n} windows had drawings.",
    "Esta película no tiene dibujos.": "This movie has no drawings.",
    "Dibujos de FiruPlayer": "FiruPlayer drawings",
    "{n} quedaban después del final de este video y no se importaron.":
        "{n} were after the end of this video and were not imported.",
    "Este video tiene dibujos. ¿Cómo lo exporto?": "This video has drawings. How should I export it?",
    "¿Qué hago con las notas de los dibujos?": "What should I do with the drawings' notes?",
    "Los dibujos no se guardan solos: si los querés conservar, exportalos.":
        "Drawings aren't saved automatically: if you want to keep them, export them.",
    "Con dibujos no se pueden cambiar: cada dibujo dura un cuadro.":
        "With drawings this can't be changed: each drawing lasts one frame.",
    "Valen para cortes y dibujos. Ocupan muy poca memoria (no guardan video); si igual llegaran a ocupar mucho, se "
    "descartan los más viejos solos.": "They count for cuts and drawings. They use very little memory (no video is "
                                       "stored); if they ever took a lot, the oldest are dropped automatically.",
    "Ya pasó: se guardan menos pasos para no llenar la memoria.":
        "It already happened: fewer steps are kept so memory doesn't fill up.",
    "Recuperar dibujos": "Recover drawings", "Descartarlos": "Discard them",
    "No pude importar los dibujos:\n\n{a0}": "I couldn't import the drawings:\n\n{a0}",
    "{n} cuadros ya tienen un dibujo. ¿Qué hago?": "{n} frames already have a drawing. What should I do?",
    "Cada dibujo se ve un solo cuadro, en su lugar.": "Each drawing shows for a single frame, in its place.",
    "Cuadro {frame}": "Frame {frame}",
    "«{name}» cambió (¿lo volviste a renderizar?).": "“{name}” changed (did you render it again?).",
    "Tiene {n} dibujos, hechos sobre el video anterior.": "It has {n} drawings, made over the previous video.",
    "Mantener los dibujos": "Keep the drawings", "Borrar los dibujos de ese video": "Delete that video's drawings",
    "Exportar dibujos…": "Export drawings…", "Exportar dibujos": "Export drawings",
    "Cerrar sin guardar": "Close without saving",
    "Con los dibujos": "With the drawings", "Sin los dibujos": "Without the drawings",
    "Como subtítulo": "As subtitles", "En un archivo de texto": "In a text file", "No ponerlas": "Leave them out",
    "Reemplazar": "Replace", "Juntar los dos": "Merge both", "Dejar el que estaba": "Keep the one that was there",
    "Escribí y apretá Enter": "Type and press Enter",
    "Dibujo": "Drawing", "Del dibujo entero de este cuadro": "Of the whole drawing on this frame",
    "Chico": "Small", "Mediano": "Medium", "Grande": "Large", "Muy grande": "Very large", "Enorme": "Huge",
    "Reborde": "Outline",
    "Borde del color contrario alrededor de las letras, para que se lean sobre cualquier fondo":
        "A border in the opposite color around the letters, so they read over any background",
    "Tab: volver al video\nBotón del medio o derecho:\nmover la imagen":
        "Tab: back to the video\nMiddle or right button:\nmove the image",
    "Color del dibujo": "Drawing color", "Otro color": "Other color",
    "Notas y dibujos": "Notes and drawings",
    "Nota de este cuadro…": "Note for this frame…", "Nota de este cuadro": "Note for this frame",
    "Borrar dibujo": "Delete drawing",
    "Grosor": "Thickness", "Transparencia": "Opacity", "Texto": "Text",
    "Lápiz": "Pencil", "Goma": "Eraser", "Flecha": "Arrow",
    "(sin nota)": "(no note)",
    "No pude recuperar algunos dibujos: no encontré los videos.":
        "I couldn't recover some drawings: I couldn't find the videos.",
    "Tab prende y apaga el modo dibujo: el video se pausa y arrastrar dibuja en el cuadro actual.":
        "Tab turns drawing mode on and off: the video pauses and dragging draws on the current frame.",
    "Abre o cierra el panel de notas, a la derecha. Elegir una nota va a su cuadro.":
        "Opens or closes the notes panel, on the right. Choosing a note goes to its frame.",
    "Va al cuadro del dibujo siguiente.": "Goes to the next drawing's frame.",
    "Va al cuadro del dibujo anterior.": "Goes to the previous drawing's frame.",
    "Guarda los dibujos y sus notas en un archivo que se puede abrir sobre otro video (por ejemplo el render nuevo).":
        "Saves the drawings and their notes to a file that can be opened over another video (for example the new "
        "render).",
    "Pone los dibujos de un archivo sobre esta película, en los mismos números de cuadro.":
        "Puts the drawings from a file over this movie, on the same frame numbers.",
    # --- 3.0 beta: asistente de bienvenida, recorrido y lecciones ---
    "FiruPlayer {v}: configuración inicial": "FiruPlayer {v}: first-time setup",
    "Paso {n} de {t}": "Step {n} of {t}",
    "Saltar": "Skip", "Atrás": "Back", "Siguiente": "Next", "Empezar": "Start", "Terminar": "Finish",
    "Bienvenido a FiruPlayer": "Welcome to FiruPlayer",
    "¿Para qué lo vas a usar?": "What will you use it for?",
    "Configuración rápida": "Quick setup",
    "Listo: atajos y dónde cambiar todo": "Done: shortcuts and where to change everything",
    "FiruPlayer es un reproductor y editor de videos simple: mirás, cortás, sumás videos, dibujás correcciones y exportás, todo en tu PC.":
        "FiruPlayer is a simple video player and editor: watch, cut, join videos, draw corrections and export, all on your PC.",
    "Idioma / Language": "Idioma / Language",
    "Elegí una opción: sólo prepara la pantalla siguiente, después podés cambiar lo que quieras.":
        "Pick one: it only sets up the next screen, then you can change whatever you like.",
    "Ver y comparar videos": "Watch and compare videos",
    "Mirar uno o varios videos. Arranca solo al abrir.": "Watch one or several videos. Plays on its own when opened.",
    "Editar y cortar": "Edit and cut",
    "Cortar y armar películas. Los íconos de edición quedan a la vista.": "Cut and build movies. The editing icons stay visible.",
    "Animación (revisar cuadro a cuadro)": "Animation (review frame by frame)",
    "Número de cuadro, sonido con ← → y los íconos a la vista.": "Frame numbers, sound with ← → and the icons visible.",
    "Que quede como viene": "Keep it as it comes",
    "Los valores de fábrica, sin cambiar nada.": "The factory settings, nothing changed.",
    "Estilo de ventana": "Window style",
    "Sin marco, controles ocultos": "Frameless, hidden controls",
    "Ventana normal de Windows": "Normal Windows window",
    "El tiempo se muestra como": "Time is shown as",
    "Tiempo (1:04:05)": "Time (1:04:05)", "Número de cuadro": "Frame number",
    "Al abrir un video": "When opening a video",
    "Queda en pausa": "Stays paused", "Arranca solo": "Plays on its own",
    "Sonido al arrastrar la línea de tiempo": "Sound when dragging the timeline",
    "Sí": "Yes", "No": "No",
    "Sonido al ir cuadro a cuadro con ← →": "Sound when stepping frame by frame with ← →",
    "Íconos de edición arriba": "Editing icons on top",
    "Escondidos": "Hidden", "Visibles": "Visible",
    "Ver y cambiar todos los atajos": "See and change all shortcuts",
    "Todo esto se cambia en Preferencias. Podés repetir este recorrido en Ayuda → Tutorial y configuración inicial.":
        "All of this can be changed in Preferences. You can repeat this tour in Help → Tutorial and initial setup.",
    "Usar FiruPlayer para abrir mis videos": "Use FiruPlayer to open my videos",
    "Abre la configuración de aplicaciones predeterminadas de Windows.": "Opens the Windows default apps settings.",
    "No pude preparar el video de práctica, así que salteé el recorrido. Lo podés repetir en Ayuda → Tutorial y configuración inicial.":
        "I couldn't prepare the practice video, so I skipped the tour. You can repeat it in Help → Tutorial and initial setup.",
    "No pude preparar el video de práctica.": "I couldn't prepare the practice video.",
    "Reproducir / pausar": "Play / pause", "Cuadro a cuadro": "Frame by frame", "Marcar entrada": "Mark in",
    "Marcar salida": "Mark out", "Borrar lo marcado": "Delete the marked part", "Girar a la derecha": "Rotate right",
    "Dibujar sobre el cuadro": "Draw on the frame", "Acercar (también la rueda)": "Zoom in (also the wheel)",
    "Sin zoom": "No zoom", "Pantalla completa": "Full screen", "Abrir un video": "Open a video",
    "Saltar recorrido": "Skip tour",
    "Reproducir y pausar": "Play and pause",
    "Hacé clic en el video o apretá {k} para reproducir y pausar.": "Click the video or press {k} to play and pause.",
    "Línea de tiempo": "Timeline",
    "Arrastrá la barra de abajo con el mouse y escuchá cómo suena el audio.": "Drag the bar at the bottom with the mouse and listen to the audio.",
    "Con el video en pausa, apretá {k} para ir de a un cuadro.": "With the video paused, press {k} to move one frame at a time.",
    "Barras": "Bars",
    "Las barras aparecen al mover el mouse. Apretá Alt para dejarlas fijas y {k} para mostrar los íconos de arriba.":
        "The bars appear when you move the mouse. Press Alt to pin them and {k} to show the icons on top.",
    "Cortar": "Cut",
    "Marcá una parte con {i} (entrada) y {o} (salida), borrala con {d} y volvé con {u}. No toca tu archivo.":
        "Mark a part with {i} (in) and {o} (out), delete it with {d} and come back with {u}. Your file is not touched.",
    "Zoom": "Zoom",
    "Girá la rueda del mouse sobre el video para acercar, arrastrá para mover y {k} para volver.":
        "Turn the mouse wheel over the video to zoom in, drag to move and press {k} to go back.",
    "Abrí el botón «Exportar» de arriba para ver los formatos. No exporta nada.": "Open the «Export» button on top to see the formats. It exports nothing.",
    "Sumar videos e imágenes": "Add videos and images",
    "Arrastrá más videos o imágenes sobre la ventana: se suman uno detrás del otro en la misma línea de tiempo.":
        "Drag more videos or images onto the window: they are added one after another on the same timeline.",
    "Loop y velocidad": "Loop and speed",
    "Apretá {l} para repetir el video sin parar. {m} y {r} cambian la velocidad.": "Press {l} to repeat the video non-stop. {m} and {r} change the speed.",
    "Dibujar y notas": "Draw and notes",
    "Apretá {k} para dibujar sobre el cuadro y {n} para ver las notas.": "Press {k} to draw on the frame and {n} to see the notes.",
    "Varias ventanas": "Several windows",
    "Podés abrir varios videos, cada uno en su ventana. {k} los reproduce todos a la vez.": "You can open several videos, each in its own window. {k} plays them all at once.",
    "Girar y espejar": "Rotate and flip",
    "Probá {r} para girar a la derecha y {h} para espejar. Está en Edición → Girar, espejar y recortar.": "Try {r} to rotate right and {h} to flip. It is in Edit → Rotate, flip and crop.",
    "Lección: Cortar": "Lesson: Cut", "Lección: Zoom y mover": "Lesson: Zoom and move",
    "Lección: Sumar videos e imágenes": "Lesson: Add videos and images", "Lección: Loop y velocidad": "Lesson: Loop and speed",
    "Lección: Dibujar y notas": "Lesson: Draw and notes", "Lección: Varias ventanas (Ctrl+Enter)": "Lesson: Several windows (Ctrl+Enter)",
    "Lección: Girar y espejar": "Lesson: Rotate and flip", "Lección: Exportar": "Lesson: Export",
    "Tutorial y configuración inicial": "Tutorial and initial setup",
    "Asistente de configuración inicial…": "Initial setup assistant…",
    "O apretá {k}": "Or press {k}",
    "Novedad: tutorial y configuración rápida": "New: tutorial and quick setup",
    "No mostrar": "Don't show",
    "Gira 90° hacia la derecha el tramo marcado con I / O o, si no hay, toda la película.": "Rotates the range marked with I / O (or the whole movie if none) 90° to the right.",
    "Gira 90° hacia la izquierda el tramo marcado o toda la película.": "Rotates the marked range or the whole movie 90° to the left.",
    "Invierte izquierda y derecha del tramo marcado o de toda la película.": "Swaps left and right in the marked range or the whole movie.",
    "Invierte arriba y abajo del tramo marcado o de toda la película.": "Swaps top and bottom in the marked range or the whole movie.",
    "Gira los grados que escribas (sentido horario), con vista previa. Suma al giro que ya tenga.": "Rotates the degrees you type (clockwise), with a preview. Adds to the rotation it already has.",
    "Vuelve a la orientación original el tramo marcado o toda la película.": "Returns the marked range or the whole movie to its original orientation.",
    # --- 3.0 beta: girar y espejar ---
    "Girar y espejar": "Rotate and flip",
    "Girar": "Rotate",
    "Girar a la izquierda": "Rotate left",
    "Espejo horizontal": "Flip horizontally", "Espejo vertical": "Flip vertically",
    "Ángulo…": "Angle…", "Restablecer el giro": "Reset rotation",
    "Desde el cabezal hasta el final": "From the playhead to the end",
    "Desde el cabezal: girar a la derecha": "From the playhead: rotate right",
    "Desde el cabezal: girar a la izquierda": "From the playhead: rotate left",
    "Desde el cabezal: espejo horizontal": "From the playhead: flip horizontally",
    "Desde el cabezal: espejo vertical": "From the playhead: flip vertically",
    "Desde el cabezal: ángulo…": "From the playhead: angle…",
    "Desde el cabezal: restablecer el giro": "From the playhead: reset rotation",
    "Con un ángulo que no es de 90°, las esquinas quedan vacías. ¿Qué hago?": "With an angle that isn't a multiple of 90°, the corners are left empty. What should I do?",
    "Bordes negros (no se recorta nada)": "Black borders (nothing is cropped)",
    "Agrandar para llenar el marco": "Enlarge to fill the frame",
    "Con «llenar» se pierde un poco de imagen en los costados.": "With «fill» a little of the image is lost at the sides.",
    "Al girar, la película pasa de {w}×{h} a {w2}×{h2}. ¿Qué hago?": "Rotating changes the movie from {w}×{h} to {w2}×{h2}. What should I do?",
    "Seguir al primer tramo (la ventana cambia de forma)": "Follow the first clip (the window changes shape)",
    "Mantener el tamaño actual (con bordes negros)": "Keep the current size (with black borders)",
    "Si hay más tramos, siempre entran sin recortar ni estirar.": "Any other clips always fit without cropping or stretching.",
    "Girar un ángulo": "Rotate by an angle",
    "Grados a girar de más (positivo = sentido de las agujas del reloj):": "Extra degrees to rotate (positive = clockwise):",
    "Seguir al primer tramo": "Follow the first clip",
    "Mantener el tamaño actual": "Keep the current size",
    "Bordes negros (no se recorta)": "Black borders (no cropping)",
    "Si girar cambia el tamaño\nde la película": "If rotating changes the\nmovie size",
    "Esquinas con un ángulo\nque no es de 90°": "Corners with an angle\nthat isn't 90°",
}


HELP_HTML_EN = """
<style> td { padding: 3px 14px 3px 0; } h3 { color: #b9a8ff; margin-top: 14px; } kbd { color: white; } </style>
<h3>Play</h3><table>
<tr><td><kbd>Space</kbd> or click on the video</td><td>Play / pause</td></tr>
<tr><td>Drag the video</td><td>Move the window (with zoom on, it moves the image)</td></tr>
<tr><td>Click on the time</td><td>Switches between timecode (4:05) and frame number (105, counting from 1)</td></tr>
<tr><td><kbd>←</kbd> <kbd>→</kbd></td><td>Previous / next frame</td></tr>
<tr><td><kbd>Shift</kbd>+<kbd>←</kbd> <kbd>→</kbd></td><td>1 second back / forward</td></tr>
<tr><td><kbd>Home</kbd> / <kbd>End</kbd></td><td>Go to the start / to the end</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>L</kbd></td><td>Loop (remembered per file). With a marked range, only that range repeats</td></tr>
<tr><td><kbd>[</kbd> <kbd>]</kbd> or the speed button</td><td>Slower / faster (25 % · 50 % · 100 % · 200 %, with sound)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Enter</kbd></td><td>Super play: every window jumps to the active window's frame and they all start together (also videos opened one by one from Windows)</td></tr>
<tr><td>Drag on the bar</td><td>Scrub through the video seeing the image and hearing a bit of audio per frame</td></tr>
<tr><td><kbd>↑</kbd> <kbd>↓</kbd> / <kbd>M</kbd> / wheel over the speaker</td><td>Volume up / down / mute</td></tr>
</table>
<h3>Zoom</h3><table>
<tr><td>Mouse wheel</td><td>Zoom towards the pointer (kept while looping)</td></tr>
<tr><td>Click and drag</td><td>Move around with zoom on (play moves to the corner button)</td></tr>
<tr><td><kbd>0</kbd> or middle button</td><td>Remove zoom (recenters)</td></tr>
<tr><td><kbd>F</kbd>, <kbd>Ctrl</kbd>+<kbd>F</kbd> or double click</td><td>Full screen, keeping the zoom (<kbd>Esc</kbd> to exit)</td></tr>
</table>
<h3>Window</h3><table>
<tr><td>Move the mouse over the video</td><td>The top and bottom bars show up</td></tr>
<tr><td><kbd>Alt</kbd> (alone) or the pin</td><td>Bars pinned outside the video (again: they float again)</td></tr>
<tr><td><kbd>A</kbd> or the little arrow at the top</td><td>Show / hide the icons</td></tr>
<tr><td>Window edges</td><td>Resize · double click on the name: maximize</td></tr>
</table>
<h3>Edit</h3><table>
<tr><td><kbd>I</kbd> / <kbd>O</kbd></td><td>Mark in / out (the current frame is included)</td></tr>
<tr><td><kbd>Shift</kbd> + drag on the bar</td><td>Mark a range with the mouse</td></tr>
<tr><td><kbd>Shift</kbd>+<kbd>I</kbd> / <kbd>Shift</kbd>+<kbd>O</kbd></td><td>Go to the in / out point</td></tr>
<tr><td><kbd>Del</kbd></td><td>Delete the marked range and join what is left. With no range: deletes the current frame</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>T</kbd></td><td>Trim to selection (keep only the range)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>X</kbd> <kbd>C</kbd> <kbd>V</kbd></td><td>Cut / copy / paste (pastes before the current frame; works between windows)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>N</kbd></td><td>New empty window, to paste things</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd> or <kbd>Ctrl</kbd>+<kbd>Y</kbd></td><td>Undo / redo</td></tr>
<tr><td>Drop videos or images on the window</td><td>On the first frame they go at the very start; on the last, at the end; otherwise right after the current frame. One image: it asks how many frames. Several: 1 frame each, in name order</td></tr>
<tr><td>Different size</td><td>Never cropped or stretched: fitted with black borders, without enlarging (Preferences → Edit)</td></tr>
<tr><td><kbd>Ctrl</kbd> + drop</td><td>Open each file in its own window</td></tr>
<tr><td><kbd>Esc</kbd></td><td>Clear the selection</td></tr>
</table>
<h3>Drawings and notes</h3><table>
<tr><td><kbd>Tab</kbd> or the Draw button</td><td>Drawing mode: the video pauses and dragging draws on the current frame (pencil, eraser, arrow, outlined text, colors, thickness and opacity). <kbd>Tab</kbd> again, <kbd>Esc</kbd> or play: back to the video</td></tr>
<tr><td>Wheel / middle or right button</td><td>In drawing mode: zoom and move the image</td></tr>
<tr><td><kbd>N</kbd></td><td>Notes panel on the right: one note per drawing; click one to go to its frame</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>→</kbd> / <kbd>Ctrl</kbd>+<kbd>←</kbd></td><td>Next / previous drawing (the red marks on the timeline)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>C</kbd> <kbd>V</kbd> <kbd>X</kbd> / <kbd>Del</kbd></td><td>In drawing mode: copy, paste, cut or delete the frame's drawing. In video mode: only the video</td></tr>
<tr><td>A drawing lasts one frame</td><td>It stays stuck to the image even if you cut. Ctrl+S saves it along with the notes (closing asks whether to save). Drawings menu → Export only the drawings / Import drawings (to take them to another render)</td></tr>
<tr><td>Export with drawings</td><td>Asks whether to include them and what to do with the notes (subtitles, .txt and/or .srt). Adds a chapter mark per drawing</td></tr>
</table>
<h3>Save and export</h3><table>
<tr><td><kbd>Ctrl</kbd>+<kbd>S</kbd> / Save button</td><td>Saves cuts, drawings and notes without touching the originals. A video without cuts goes to an .mkv with everything inside (it opens with editable drawings); with cuts it asks: .firuedit edit (light, needs the originals) or .mkv video with drawings. The first time it asks for the name</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd></td><td>Save as… (another name or place)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>E</kbd> / Export button (top)</td><td>Opens the list of formats: WhatsApp · Instagram · H.264 high quality · ProRes 422 HQ · More formats</td></tr>
<tr><td>Export → WhatsApp</td><td>Doesn't ask where to save: it prepares it in a temporary folder and copies it (Ctrl+V in the chat)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>W</kbd></td><td>Close the video (the window stays open)</td></tr>
</table>
<p>These are the default shortcuts: they can be changed in <b>File → Preferences → Keyboard shortcuts</b>.</p>
"""

# --- 3.2 beta: guardar con dibujos, notas en .txt / .srt ---
EN.update({
    "Guardar (Ctrl+S)": "Save (Ctrl+S)",
    "Guardar: dibujos, notas y cortes, sin tocar los originales": "Save: drawings, notes and cuts, without touching the originals",
    "Con cortes o uniones, guardar como:": "With cuts or joins, save as:",
    "Edición (.firuedit)": "Edit (.firuedit)",
    "Video con dibujos (.mkv)": "Video with drawings (.mkv)",
    "Video con dibujos (*.mkv)": "Video with drawings (*.mkv)",
    "Guardar video con dibujos": "Save video with drawings",
    "Guardar como edición": "Save as edit",
    " (dibujos)": " (drawings)",
    "Edición: al instante y todo editable, necesita los videos originales. Video con dibujos: un solo archivo con todo "
    "adentro. Un video sin cortes se guarda siempre como .mkv, sin volver a comprimir.":
        "Edit: instant and fully editable, needs the original videos. Video with drawings: a single file with everything "
        "inside. A video without cuts is always saved as .mkv, without re-compressing.",
    "Este video tiene cortes o uniones. ¿Cómo lo guardo?": "This video has cuts or joins. How should I save it?",
    "Edición: al instante y todo sigue editable, pero necesita los videos originales.\n"
    "Video con dibujos: un solo archivo; el video se vuelve a comprimir y los cortes quedan fijos.":
        "Edit: instant and everything stays editable, but it needs the original videos.\n"
        "Video with drawings: a single file; the video is compressed again and the cuts become permanent.",
    "Elegí otro nombre: ese es el video original.": "Choose another name: that is the original video.",
    "Hiciste cambios. ¿Querés guardarlos?": "You made changes. Do you want to save them?",
    "Si no los guardás, se pierden.": "If you don't save them, they are lost.",
    "No guardar": "Don't save",
    "FiruPlayer se cerró sin que guardaras unos cambios.": "FiruPlayer closed before you saved some changes.",
    "Archivos .txt y .srt": ".txt and .srt files",
    "Sólo .txt": "Only .txt",
    "Sólo .srt": "Only .srt",
    "El .txt es para leer; el .srt se carga como subtítulo en VLC u otro reproductor.":
        "The .txt is for reading; the .srt loads as a subtitle in VLC or another player.",
})

# --- 3.3 beta: ventana de archivos propia, duración de las notas ---
EN.update({
    "Usar la ventana de archivos de Windows (a veces se traba)": "Use the Windows file window (it sometimes hangs)",
    "De fábrica Firu usa su propia ventana para abrir, guardar y exportar: no depende del Explorador de Windows y no "
    "se cuelga.": "By default Firu uses its own window to open, save and export: it doesn't depend on Windows Explorer "
                  "and doesn't hang.",
    "cuadros": "frames",
    "Duración de cada nota\ncomo subtítulo": "Duration of each note\nas a subtitle",
    "(Nota: en algunos reproductores, como VLC, hace falta que dure más cuadros para que se vea al avanzar cuadro a "
    "cuadro.)": "(Note: some players, like VLC, need it to last more frames to show it when stepping frame by frame.)",
})
EN.update({"Ya existe «{a0}». ¿Lo reemplazo?": "«{a0}» already exists. Replace it?"})

# --- 3.4 beta: paneles con flechita, duración de la nota en el panel ---
EN.update({
    "Herramientas de dibujo": "Drawing tools",
    "Al exportar, cada nota dura": "When exporting, each note lasts",
    "Cuántos cuadros dura cada nota como subtítulo en el video exportado y en el .srt. (Nota: en algunos "
    "reproductores, como VLC, hace falta que dure más cuadros para que se vea al avanzar cuadro a cuadro.)":
        "How many frames each note lasts as a subtitle in the exported video and in the .srt. (Note: some players, "
        "like VLC, need it to last more frames to show it when stepping frame by frame.)",
})
EN.update({
    "Abre o cierra la paleta de dibujo, a la izquierda del video (igual que la flechita del borde izquierdo). En modo "
    "video, entra al modo dibujo con la paleta abierta.":
        "Opens or closes the drawing palette, to the left of the video (same as the arrow on the left edge). In video "
        "mode, it enters drawing mode with the palette open.",
})

# --- 3.5 beta: duración de los dibujos ---
EN.update({
    "Al exportar, cada nota dura al menos": "When exporting, each note lasts at least",
    "Cada dibujo se ve en su lugar, todos los cuadros que dura.": "Each drawing shows in its place, for all its frames.",
    "Cuántos cuadros se ve este dibujo (con su nota), desde su primer cuadro.":
        "How many frames this drawing (and its note) shows, from its first frame.",
    "Dura": "Lasts",
    "Todo el clip": "Whole clip",
    "El dibujo dura hasta el final de su clip, aunque después se lo alargue o se lo acorte.":
        "The drawing lasts until the end of its clip, even if the clip is later made longer or shorter.",
    "({n} en el original)": "({n} in the original)",
    "Duración mínima de cada\nnota como subtítulo": "Minimum length of each\nnote as a subtitle",
    "Los dibujos largos,\nal cortar cuadros": "Long drawings,\nwhen cutting frames",
    "Siguen pegados a la imagen": "Stay attached to the picture",
    "Mantienen su cantidad de cuadros": "Keep their number of frames",
    "Si se borran cuadros donde se ve un dibujo largo: pegado a la imagen, el dibujo dura menos (10 cuadros menos 2 "
    "borrados quedan en 8); si no, sigue durando 10.":
        "If frames are deleted where a long drawing shows: attached to the picture, the drawing gets shorter (10 frames "
        "minus 2 deleted leaves 8); otherwise it still lasts 10.",
    "Cuántos cuadros dura, como mínimo, cada nota como subtítulo en el video exportado y en el .srt (si el dibujo dura "
    "más, la nota dura lo mismo que el dibujo). (Nota: en algunos reproductores, como VLC, hace falta que dure más "
    "cuadros para que se vea al avanzar cuadro a cuadro.)":
        "The minimum number of frames each note lasts as a subtitle in the exported video and in the .srt (if the "
        "drawing lasts longer, the note lasts as long as the drawing). (Note: some players, like VLC, need it to last "
        "more frames to show it when stepping frame by frame.)",

    # --- 3.6 beta ---
    'Ecualizador y desfase…': 'Equalizer and audio delay…',
    'Recortar bordes…': 'Crop…',
    'Borde rojo': 'Red border',
    'Punto rojo en una esquina': 'Red dot in a corner',
    'Nada': 'Nothing',
    'Sólo se ve en la pantalla: no sale en lo exportado.': 'Only on screen: it never shows in the export.',
    'Sonido y barrita': 'Sound and bar',
    'Sólo sonido': 'Sound only',
    'Por ejemplo, Supr sin dibujo en el cuadro: en modo dibujo borra dibujos, no cuadros.': 'For example, Delete with no drawing on the frame: in drawing mode it deletes drawings, not frames.',
    'Marca en el video': 'Mark on the video',
    'Cuando algo no se puede\nen modo dibujo': 'When something can’t be done\nin drawing mode',
    'Volumen': 'Volume',
    'Volumen máximo': 'Maximum volume',
    'Arriba de 100 % la barrita se pinta de naranja: el sonido puede saturar. El ecualizador y el desfase están en el menú Sonido.': 'Above 100 % the bar turns orange: the sound may clip. The equalizer and the audio delay are in the Sound menu.',
    'Enter: listo. Shift+Enter: otro renglón. Tab: modo dibujo.': 'Enter: done. Shift+Enter: new line. Tab: drawing mode.',
    'Hasta el final': 'Until the end',
    'Estás en modo dibujo': 'You are in drawing mode',
    'Tab vuelve al modo video.': 'Tab goes back to video mode.',
    'No volver a mostrar': 'Don’t show again',
    'En fila para exportar ({n})': 'Queued to export ({n})',
    'Exportando {p} %': 'Exporting {p} %',
    '({n} en fila)': '({n} queued)',
    'exportando': 'exporting',
    'Todavía se está exportando «{name}» ({p} %).': '“{name}” is still exporting ({p} %).',
    'Seguir en segundo plano': 'Keep going in the background',
    'Cancelar exportación': 'Cancel export',
    '¿Qué querés hacer?': 'What do you want to do?',
    'Volver': 'Go back',
    'Ecualizador y desfase': 'Equalizer and audio delay',
    'Ecualizador (para todas las ventanas)': 'Equalizer (for all windows)',
    'Simple: graves, medios y agudos': 'Simple: bass, mids and treble',
    'Presets…': 'Presets…',
    'Plano': 'Flat',
    'Todas las bandas a 0 dB.': 'All bands at 0 dB.',
    'Apagarlo no pierde el ajuste.': 'Turning it off keeps the settings.',
    'Preamp.': 'Preamp',
    'Desfase del audio': 'Audio delay',
    'General (sólo para escuchar)': 'General (for listening only)',
    'De este archivo (se guarda y se exporta)': 'This file (saved and exported)',
    'Positivo: el audio suena más tarde. Negativo: más temprano. Vale también al arrastrar y al ir cuadro a cuadro.': 'Positive: the audio plays later. Negative: earlier. It also applies when scrubbing and stepping frame by frame.',
    'Apagar': 'Turn off',
    'Prender': 'Turn on',
    'Prendido': 'On',
    'Prendido (plano)': 'On (flat)',
    'Apagado': 'Off',
    '(no hay un video abierto)': '(no video open)',
    'Subir el volumen ({v} %)': 'Boost the volume ({v} %)',
    'Con ecualizador': 'With equalizer',
    'Con el desfase de este archivo ({ms:+d} ms; el largo del video no cambia)': 'With this file’s audio delay ({ms:+d} ms; the length doesn’t change)',
    'Sonido al exportar': 'Sound in the export',
    '¿Qué ajustes del sonido van en el video exportado?': 'Which sound settings go into the exported video?',
    'Recortar bordes': 'Crop',
    'La película mide {w} × {h}. ¿Cuántos píxeles saco de cada lado?': 'The movie is {w} × {h}. How many pixels do I remove from each side?',
    'Arriba y abajo iguales': 'Top and bottom the same',
    'Izquierda y derecha iguales': 'Left and right the same',
    'Arriba': 'Top',
    'Izquierda': 'Left',
    'Derecha': 'Right',
    'Abajo': 'Bottom',
    'Proporción:': 'Aspect ratio:',
    'Recorta lo justo, centrado, para que quede con esa proporción.': 'Crops just enough, centered, to get that aspect ratio.',
    'Sin recorte': 'No crop',
    'Queda de {w} × {h}': 'Result: {w} × {h}',
    'Graves': 'Bass',
    'Medios': 'Mids',
    'Agudos': 'Treble',
    'Graves y agudos': 'Bass and treble',
    'Voz': 'Voice',
    'Rock': 'Rock',
    'Pop': 'Pop',
    'Clásica': 'Classical',
    'Auriculares': 'Headphones',
    "Guardando {p} %": "Saving {p} %",
    "Guardando — {a0}": "Saving — {a0}",
    "Seguir en segundo plano": "Keep going in the background",

    # --- 3.7 beta ---
    "Girar, espejar y recortar": "Rotate, flip and crop",
    "máx. {n} px": "max. {n} px",
    "Lo que se saca se ve oscurecido hasta que confirmes. Vale para toda la película y los dibujos quedan pegados a la "
    "imagen.":
        "What gets removed looks darkened until you confirm. It applies to the whole movie, and drawings stay on the "
        "image.",
})
