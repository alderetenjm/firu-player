# Tareas 3.3 beta

| ID | Objetivo | CA | Verificación | Estado |
|----|----------|----|--------------|--------|
| T-01 | `ask_open_file(s)` / `ask_save_file` + preferencia `native_dialogs` + reemplazar las 8 llamadas | CA-1, CA-2 | `prueba_33` | hecha |
| T-02 | `probe`: r_frame_rate si está a < 1 %; duración de la pista de video; `frame_count` con tolerancia | CA-3, CA-4 | `prueba_33` | hecha |
| T-03 | Guardar `.mkv` sin mover la ventana | CA-5 | `prueba_33` | hecha |
| T-04 | mpv sin scripts Lua incorporados, con plan B | CA-6 | `prueba_33` | hecha |
| T-05 | Preferencia `note_frames` (Edición) en `srt_text`, `export_args_opts`, `mkv_copy_args`, `.srt` | CA-7 | `prueba_33`, `prueba_32` | hecha |
| T-06 | Versión 3.3 beta, textos en inglés, CHANGELOG, LEEME, ayuda | CA-8 | `prueba_acerca`, `prueba_idioma` | hecha |
| T-07 | Suite completa + revisión independiente contra la SPEC | todos | salidas | hecha (revisión: 6 hallazgos corregidos) |
| T-07b | Instalador sin rasgos de «dropper»: variantes `solo-cmd`/`solo-ps1` en la plantilla, `instalar.ps1` + `app.zip`, NSIS con `Exec` | CA-9 | `prueba_instalador.py` | hecha |
| T-08 | Avisar a Juan Manuel antes de compilar; después `.exe` + `chequeo_ps.py` + mensaje para el usuario | — | — | pendiente |
