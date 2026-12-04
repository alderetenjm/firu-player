# Pruebas automáticas de Firu Player

Pensadas para correr en Linux con una pantalla virtual (Xvfb). Necesitan ffmpeg/ffprobe, libmpv, PySide6 y
python-mpv instalados.

```
sh generar_videos.sh        # crea pruebas/videos con los videos de prueba
cd videos
python3 ../prueba_formatos.py
xvfb-run -a python3 ../prueba_edicion.py
xvfb-run -a python3 ../prueba_pausa.py
xvfb-run -a python3 ../prueba_whatsapp.py
xvfb-run -a python3 ../prueba_boton_exportar.py
xvfb-run -a python3 ../prueba_rehacer.py
xvfb-run -a python3 ../prueba_beta11.py
```

Resultado esperado (1.1 beta):
- `prueba_formatos`: `OK 71 FALLAS 0`
- `prueba_edicion`: cortado 86 cuadros, pegado 96, borrado 95, sumado 168, exportado, `work.mov` sobrescrito a 24
  cuadros ProRes
- `prueba_pausa`: 5 cambios de pausa/play
- `prueba_whatsapp`: ventanita visible, portapapeles correcto, carpeta temporal borrada al cerrar
- `prueba_boton_exportar`: el botón cambia a Instagram / H.264 / ProRes / Matroska en todas las ventanas
- `prueba_rehacer`: `REHACER OK` (Ctrl+Z, Ctrl+Shift+Z y Ctrl+Y con el teclado)
- `prueba_beta11`: `BETA11 OK n/n` (tiempo corto, migración y valores de fábrica, ventana sin marco, Alt / Alt+F4,
  tecla A, soltar después del cuadro actual, miniatura al arrastrar, audio por cuadro, volumen, atajos editables)

`prueba_edicion` sobrescribe `videos/work.mov`: `generar_videos.sh` lo vuelve a crear.
