# Tareas 3.2 beta (plan liviano; el diseño está en la SPEC)

Archivos: `edicion.py` (modelo, FFmpeg), `firuplayer.py` (ventana, menús, Preferencias), `textos_en.py`, pruebas.

| ID | Objetivo | CA | Verificación | Estado |
|----|----------|----|--------------|--------|
| T-01 | `frame_ms`, `srt_text`, capítulos en ms; `-video_track_timescale 1000` con subtítulos en MP4/MOV | CA-2 | `prueba_32` | hecha |
| T-02 | Notas: modos txt_srt/txt/srt, `.txt` con BOM y sin número repetido, `.srt` | CA-3 | `prueba_32` | hecha |
| T-03 | `.firuedit` v4 con dibujos (guardar/abrir) | CA-6 | `prueba_32` | hecha |
| T-04 | `.mkv`: copia + adjunto + subtítulos; con edición vía `export_args_opts(burn=False)`; abrir carga dibujos | CA-5, CA-6 | `prueba_32` | hecha |
| T-05 | Guardar / Guardar como / pregunta de formato / nombre propuesto / cerrar; sacar sobrescribir | CA-7..9 | `prueba_32` | hecha |
| T-06 | Recuperación: descartados 7 días | CA-10 | `prueba_32` | hecha |
| T-07 | Subtítulo propio (`sub-visibility=no` + rótulo con `sub-text`) | CA-1 | `prueba_32` | hecha |
| T-08 | `WM_MOUSEACTIVATE` | CA-4 | `prueba_32` | hecha |
| T-09 | Textos en inglés, versión 3.2 beta, CHANGELOG/LEEME | CA-11 | `prueba_idioma`, `prueba_acerca` | hecha |
| T-10 | `prueba_32` y suite completa | todos | salida de cada prueba | hecha |
| T-11 | Revisión independiente contra la SPEC (sólo correctitud) | todos | informe | hecha |
| T-12 | Instalador `.exe` + `chequeo_ps.py`, notas de versión y mensaje para el usuario | — | `armar_exe.sh` | hecha |
