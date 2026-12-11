# Cómo se trabaja en FiruPlayer

## Ramas, tags y versiones

- **`main`** tiene siempre la última versión entregada a los usuarios.
- Cada versión nueva se trabaja en su rama **`version/X.Y-beta`** (por ejemplo `version/3.5-beta`), con un commit por
  tarea. Entra a `main` con un **pull request** que revisa el autor.
- Cada entrega lleva el tag **`vX.Y-beta`** (por ejemplo `v3.4-beta`) y una
  [Release](https://github.com/alderetenjm/firu-player/releases) marcada como *pre-release*, con dos archivos
  adjuntos: `Instalar.FiruPlayer.X.Y.beta.exe` y `FiruPlayer-X.Y-beta-instalador.zip` (el mismo `.exe` dentro de un
  zip, para los programas de mensajería que no dejan mandar un `.exe` suelto).
- **La Release la arma GitHub sola** (`.github/workflows/release.yml`): cuando se mergea a `main` el PR de una
  versión, si existe `docs/releases/vX.Y-beta.md` y esa Release todavía no está, arma el instalador, corre
  `prueba_instalador.py`, crea el tag y publica la pre-release con los dos adjuntos. Ese `.md` es el texto de la
  Release y se escribe en la rama de la versión. También se puede correr a mano: Actions → Release → Run workflow.
- El número de versión está en `version_build.py`, `armar_windows.ps1`, `instalador/armar_exe.sh`,
  `pruebas/prueba_acerca.py` y `pruebas/prueba_dibujos.py`: al cambiarlo, cambiarlo en todos.

## Cómo se decide qué entra

1. **Requisitos con ID** en `docs/requisitos/REQUISITOS-X.Y.md`.
2. **Spec** con criterios de aceptación verificables en `docs/specs/AAAA-MM-tema/SPEC.md`.
3. **Tareas** en `docs/plan/tema/TAREAS.md`: un commit por tarea.
4. **Una prueba automática por criterio** en `pruebas/`.
5. **Revisión independiente** contra la spec y corrección de lo encontrado.
6. **`CHANGELOG.md`** y notas de la versión.

Los ajustes de apariencia y las opciones menores siguen un camino más corto: pedido claro, pruebas de lo importante y
revisión.

## Pruebas

GitHub Actions corre las pruebas en **Linux** (con Xvfb) y en **Windows** en cada push y en cada pull request
(`.github/workflows/pruebas.yml`). En Linux además arma el instalador y corre `prueba_instalador.py`; el `.exe`
queda como artefacto del run por 14 días.

Para correrlas a mano (Linux):

```
sudo apt-get install -y libmpv-dev nsis xvfb p7zip-full ffmpeg libxcb-cursor0 libxkbcommon-x11-0 \
  libxcb-icccm4 libxcb-keysyms1 libxcb-image0 libxcb-render-util0 libxcb-xinerama0 libxcb-shape0 libegl1 libgl1-mesa-dri
pip install -r requirements.txt
python3 pruebas/correr_todas.py              # todas, de a una (en paralelo fallan por los tiempos)
python3 pruebas/correr_todas.py prueba_34    # una sola
sh instalador/armar_exe.sh && python3 pruebas/prueba_instalador.py
```

`correr_todas.py` vuelve a generar los videos de prueba antes de cada una, porque `prueba_edicion` sobrescribe
`videos/work.mov`. `prueba_beta20` falla en «todas se paran en el cuadro de la ventana activa» con OpenGL por
software (Xvfb, runner sin placa): es un problema de tiempos del entorno, no del programa. En Actions corre igual y se
muestra, pero como «tolerada» (`FIRU_TOLERADAS`): su falla no pone el run en rojo.
`prueba_34` también es tolerada sólo en el Linux de Actions: su punto «CA-1 atrasada 20 cuadros» a veces da 2 cuadros
en ese runner. Se revisa en la 3.5, que cambia la sincronía.

### Pruebas en Windows

El runner de Windows no tiene placa de video, así que usa el OpenGL por software de Qt (`QT_OPENGL=software`).
Primer run (10/12/2026, 3.4 beta): 15 de 23 pruebas pasan. Las otras están marcadas en el workflow con su motivo:
`prueba_edicion` se saltea (su resultado sale bien, pero no termina al cerrar); `prueba_whatsapp` (portapapeles),
`prueba_beta11` y `prueba_acerca` (dan por hecha la carpeta de configuración de Linux), `prueba_ventana30`,
`prueba_bienvenida`, `prueba_32` y `prueba_beta20` (dibujo y tiempos con OpenGL por software) corren como toleradas.
Hacer que anden en Windows queda pendiente.

Lo
que no se puede probar ahí ni en Linux (el instalador de verdad en Windows, los antivirus, placas de video viejas,
la interfaz real a mano) se prueba en la PC de quien hace de tester y se anota en las notas de la versión.
