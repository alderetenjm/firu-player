# PLAN técnico: dibujos, notas y entrega (2.0 beta)

**Estación 3, Arquitecto.** Se basa en `docs/specs/2026-11-dibujos/SPEC.md`.

## Enfoque

**1. Identidad de los tramos y anclaje (`edicion.py`).**
- `Segment` suma un `uid`. Un tramo cortado en dos conserva el uid; lo que se pega, o lo que entra al soltar, recibe uid nuevo.
- Un dibujo se guarda con la clave `(uid, cuadro en el original)`. Así:
  - borrar cuadros antes, deshacer y re-render funcionan sin código extra (CA-05);
  - lo que se pega en modo video sale sin dibujo, y queda independiente (CA-15).
- `_merge` sólo une tramos que tienen el mismo uid.

**2. Modelo de dibujo (`dibujos.py`, nuevo, sin Qt).**
- `Dibujo`: dataclass inmutable con `ops` (tupla de trazos), `nota` y `opacidad`.
- Los trazos son de lápiz, goma, flecha o texto. Las coordenadas van divididas por el **ancho** de la película, así escalan al ancho al importar (CA-13).
- También tiene:
  - el formato `.firudibujos` (JSON con versión, datos de origen y la lista por cuadro global);
  - la conversión entre cuadro global y clave;
  - el archivo de recuperación.

**3. Historial único.** `Doc.undo_stack` guarda `(tramos, dibujos)`. Los dibujos se copian como dict superficial: son inmutables, así que la copia es liviana. `Doc.change_drawings()` cambia sólo los dibujos y prende `drawings_dirty`.

**3b. Deshacer configurable.**
- `Doc.max_undo` viene de Preferencias (`undo_levels`, de fábrica 200).
- Cada paso guarda su tamaño estimado: unos 200 B por tramo y unos 60 B por punto de los dibujos que **no** comparte con el paso anterior.
- Si la suma pasa el tope (`min(256 MB, 10 % de la RAM)`), se sacan los pasos más viejos.
- La RAM se lee con `GlobalMemoryStatusEx` en Windows y con `os.sysconf` en Linux; si no se puede, se toman 4 GB.

**4. Dibujar en pantalla (`dibujo_vista.py`, nuevo, Qt).**
- `render(dibujo, w, h) -> QImage` transparente con QPainter. La goma usa `CompositionMode_Clear` y el texto, `QPainterPath.addText` + `strokePath` para el reborde.
- **La misma función** sirve para la pantalla y para exportar.
- `DrawLayer`: widget hijo transparente del `VideoWidget`, igual que los botones superpuestos de la 1.1, que andan en Windows.
  - Calcula el rectángulo visible de la imagen con las mismas cuentas de zoom y pan de `VideoWidget`.
  - En modo video deja pasar el mouse (`WA_TransparentForMouseEvents`).
  - Sólo pinta en pausa.
- `ToolPalette` (izquierda) y `NotesPanel` (derecha): widgets del `Stage`, que reparte el espacio en `_layout_stage`.

**5. Modo dibujo en `PlayerWindow`.**
- Acciones registradas con id fijo: `modo_dibujo` (Tab), `panel_notas` (N), `dibujo_sig` / `dibujo_ant` (Ctrl+→ / Ctrl+←), y en el menú **Dibujos**: exportar e importar.
- Copiar, cortar, pegar y borrar miran el modo.
- Tab: hay que sacarlo del recorrido de foco (`focusNextPrevChild` → False en la ventana) para que llegue al atajo.

**6. Exportar.**
- `export_args_opts(..., overlay=...)`:
  1. Se renderizan los dibujos a PNG en `%TEMP%\FiruPlayer_<pid>`.
  2. Se arma un `.ffconcat` con un PNG transparente de relleno y los dibujos, con duraciones en cuadros exactos, para que sea **una sola entrada**.
  3. Se aplica `overlay` sobre `[vc]`, antes de los filtros de tamaño del usuario.
- El cuadro de salida K se calcula con la cantidad de cuadros que da cada entrada (sirve también con cps mezclados).
- Subtítulos: `.srt` con un texto de 1 cuadro por dibujo → `mov_text` (MP4/MOV) o `srt` (MKV).
- Capítulos: archivo `ffmetadata` con `-map_chapters`.
- El archivo de texto aparte se escribe en Python.

**7. Recuperación.** `QTimer` de 1 s después de cada cambio. Escribe `config/recuperar/<pid>-<n>.json` con los tramos (y sus uid) y los dibujos. Se borra al cerrar bien. Al arrancar, en la instancia principal, se buscan los que quedaron.

**8. Re-render.** `_reload_changed_sources`: si hay dibujos con el uid de tramos de ese archivo, se pregunta.

**9. Acerca de.** `armar_instalador.py` escribe `version_build.py` con `VERSION` y `BUILD = "AAAA-MM-DD HH:MM"`. El programa lo importa; si no existe (cuando se corre desde el código), muestra la fecha de `firuplayer.py`.

**10. `.exe`.** NSIS (`makensis`, que corre en Linux). `instalador/firuplayer.nsi`:
- `RequestExecutionLevel user` e ícono propio;
- copia `Instalar Firu Player.cmd` a `%TEMP%\FiruPlayer_instalador` y lo corre con `nsExec`.

El `.cmd` ya instala, actualiza o repara solo, así que no se duplica esa lógica. Se arma con `instalador/armar_exe.sh`.

## Archivos

- **Nuevos:** `dibujos.py`, `dibujo_vista.py`, `instalador/firuplayer.nsi`, `instalador/armar_exe.sh`, `pruebas/prueba_dibujos.py`.
- **Cambian:**
  - `edicion.py`: uid, historial y overlay al exportar;
  - `firuplayer.py`: modo, paneles, menú, exportar, avisos, recuperación y Acerca de;
  - `tema.py`: estilos de la paleta y del panel;
  - `textos_en.py`;
  - `instalador/armar_instalador.py`: `version_build.py` y archivos nuevos;
  - `armar_windows.ps1`;
  - `CHANGELOG.md`.

## Riesgos

1. **Qué cuadro muestra mpv en pausa.** Se usa `doc.frame_at(time_pos)`, igual que el contador de cuadros, que ya es exacto. La prueba CA-06 lo controla.
2. **Tab y el foco de Qt:** se cubre con la prueba de teclado.
3. **Muchos dibujos al exportar:** van en una sola entrada `.ffconcat` y el grafo en un archivo, así que no hay límite de largo del comando.
4. **NSIS sin firma:** Windows avisa la primera vez, igual que hoy con el `.cmd`.

## Alternativas descartadas

- **Pintar con QPainter dentro de `paintGL`, después de mpv:** mpv deja el estado de OpenGL cambiado y el resultado depende de la placa. El widget hijo ya está probado en Windows.
- **Guardar cada dibujo como PNG:** pierde calidad al escalar y el archivo pesa más. Los trazos escalan sin pérdida, y la misma rutina los pasa a PNG sólo al exportar.
- **Inno Setup:** sólo corre en Windows, o con Wine. NSIS corre en Linux y alcanza.
- **Reescribir el instalador entero en NSIS:** duplicaría la lógica de bajar Python, libmpv y FFmpeg que ya funciona en el `.cmd`.

## Cómo se verifica cada criterio

- CA-01 a CA-17 y CA-19: `pruebas/prueba_dibujos.py` (nuevo) y las pruebas que ya existen (`prueba_beta11`, `prueba_beta20`, `prueba_idioma`, `prueba_edicion`, `prueba_formatos`).
- CA-18: `makensis` sin errores, y prueba manual tuya en Windows.
