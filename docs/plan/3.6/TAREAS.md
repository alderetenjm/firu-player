# Tareas 3.6 beta

| ID | Objetivo | CA | Verificación | Estado |
|----|----------|----|--------------|--------|
| T-01 | Nota: Tab/atajo, Enter, «Hasta el final», texto del mínimo | CA-A1, A2, A3, A6 | `prueba_36` | hecha |
| T-02 | Aviso en modo dibujo y marca roja, con sus preferencias | CA-A4, A5 | `prueba_36` | hecha |
| T-03 | Pegar que reemplaza; copiar dibujos de un tramo; bitácora | CA-B1, B2, B3 | `prueba_36` | hecha |
| T-04 | Exportar en segundo plano, fila, cerrar, ícono junto al reloj, perrito | CA-E1, E2 | `prueba_36_exportar` | hecha |
| T-05 | Volumen > 100 %, ecualizador, desfase (en vivo y al exportar) | CA-C1, C2, C3 | `prueba_36_modelo`, `prueba_36_sonido` | hecha |
| T-06 | Recortar bordes | CA-D1 | `prueba_36_modelo`, `prueba_36_recorte` | hecha |
| T-07 | Íconos nuevos | CA-F1 | `prueba_36_modelo`, `prueba_instalador` | hecha |
| T-08 | Versión 3.6 beta, textos en inglés, CHANGELOG, notas de la versión | CA-G1 | `prueba_acerca`, `prueba_idioma` | hecha |
| T-09 | Suite completa + revisión independiente contra la SPEC | todos | salidas | hecha |

## Revisión independiente (T-09)

Un subagente revisó el código contra la SPEC (sólo correctitud) y encontró 19 puntos, casi todos de exportar en
segundo plano. Corregidos:

- Cerrar la última ventana a la vista mientras otra exporta escondida cerraba el programa: ahora el programa se cierra
  sólo cuando no queda ninguna ventana a la vista ni nada exportándose (`maybe_quit`). Archivo → Salir cierra cada
  ventana (antes `closeAllWindows` se cortaba en la que se escondía).
- Nombres de archivos temporales repetidos entre exportaciones en fila: ahora llevan un número único (`uniq()`).
- Guardar `.mkv` y sobrescribir corren aparte de la fila y bloquean su ventana (si no, lo editado mientras guardaba se
  perdía al recargar el archivo); su X no corta.
- En segundo plano, la siguiente de la fila no abre su ventanita. La ventanita tiene «Seguir en segundo plano».
- Cerrar la ventana: primero se pregunta por la exportación y después por lo sin guardar; se vuelve a mirar si la
  exportación terminó mientras se preguntaba. La ventana escondida se pausa y Ctrl+Enter no la cuenta.
- La siguiente de la fila arranca después de lo que hace la anterior al terminar.
- El recorte se ajusta si la película cambia de tamaño; la recuperación guarda recorte y desfase.
- El temporizador de la recuperación no se reinicia con cada avance; la barrita no anima con la ventana escondida.
- El ecualizador no muere con la ventana que lo abrió y se actualiza al cargar otro archivo.
- Bitácora: deshacer/rehacer anotan el tramo; pegar en modo dibujo que no pega nada avisa.

Quedó sin cambiar (bajo impacto): «Seguir en segundo plano» manda a segundo plano la fila entera, no sólo esa ventana.
