# TAREAS: dibujos, notas y entrega (2.0 beta)

**Estación 4, Planificador.** Cada tarea lleva su prueba en el mismo commit. La T-03 deja algo funcionando de punta a punta: dibujar y verlo.

| ID | Objetivo | Archivos | CA | Verificación | Depende de |
|----|----------|----------|----|--------------|-----------|
| T-01 | Uid de tramos, dibujos en `Doc`, historial único y conversión cuadro ↔ clave | `edicion.py`, `dibujos.py` | 05, 15 (modelo) | `prueba_dibujos.py` (parte modelo) + `prueba_edicion` | — |
| T-01b | Deshacer configurable (`undo_levels`, fábrica 200) + tope de memoria (estimado del tamaño de cada paso; 10 % de la RAM, sin pasar de 256 MB) | `edicion.py`, `firuplayer.py` | 20, 21 | prueba | T-01 |
| T-02 | Render de un dibujo a QImage (lápiz, goma, flecha, texto con reborde, transparencia) | `dibujo_vista.py` | 03, 04 | prueba de píxeles en modo offscreen | T-01 |
| T-03 | Capa de dibujo + modo dibujo (Tab, paleta, mouse, zoom y pan, sólo en pausa) | `dibujo_vista.py`, `firuplayer.py`, `tema.py` | 01, 02, 06 | `prueba_dibujos.py` (Tab con QTest, trazo, píxel en K y no en K±1) | T-02 |
| T-04 | Panel de notas lateral, marcas en la línea de tiempo y dibujo siguiente / anterior | `firuplayer.py`, `dibujo_vista.py` | 07 | prueba (N, ancho, pantalla completa, salto) | T-03 |
| T-05 | Copiar, cortar, pegar y borrar según el modo | `firuplayer.py` | 15 | prueba | T-03 |
| T-06 | Aviso al cerrar o abrir + recuperación | `firuplayer.py`, `dibujos.py` | 08, 09 | prueba (ASK_HOOK y archivo) | T-01 |
| T-07 | Exportar e importar `.firudibujos` (escala, descarte, conflicto) + aviso de re-render | `dibujos.py`, `firuplayer.py` | 13, 14 | prueba | T-01, T-06 |
| T-08 | Exportar video con dibujos, notas (subtítulo / texto), capítulos y cps trabado | `edicion.py`, `firuplayer.py` | 10, 11, 12 | prueba con FFmpeg (píxeles y ffprobe) | T-02 |
| T-09 | Ctrl+Enter en todas las ventanas + Acerca de con fecha de compilación | `firuplayer.py`, `instalador/armar_instalador.py` | 16, 17 | prueba (teclado) | — |
| T-10 | Textos en inglés, CHANGELOG, LEEME, Preferencias nuevas | `textos_en.py`, docs | todos | `prueba_idioma` + script de claves sin traducir | T-03 a T-08 |
| T-11 | Revisión independiente (subagente contra SPEC, sólo correctitud) y arreglos | — | todos | informe sin hallazgos abiertos | T-10 |
| T-12 | Armar: `version_build.py`, instalador `.cmd` y `.exe` con NSIS; zip del código | `instalador/*` | 18 | `makensis` OK; checklist manual de Windows para vos | T-11 |
