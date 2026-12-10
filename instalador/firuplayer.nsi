; Instalador .exe de Firu Player (NSIS). Lleva adentro instalar.ps1 (el asistente, un script PowerShell común) y
; app.zip (los archivos del programa). Instala, o si Firu Player ya está instalado lo actualiza (o repara) en la misma
; carpeta, sin pedir administrador.
; 3.3: antes llevaba un .cmd con PowerShell oculto, Invoke-Expression y los archivos en base64: los antivirus lo
; confundían con un programa malicioso. Ahora es un script y un zip comunes, que se ejecutan a la vista.
; Armar (en Linux o Windows con NSIS):  sh instalador/armar_exe.sh
Unicode true
!ifndef VERSION
  !define VERSION "3.4 beta"
!endif
!ifndef VNUM
  !define VNUM "2.0.0.0"
!endif
Name "Firu Player ${VERSION}"
Caption "Firu Player ${VERSION}"
OutFile "${OUTFILE}"
Icon "..\icono.ico"
RequestExecutionLevel user
SilentInstall silent
ShowInstDetails nevershow
SetCompressor /SOLID lzma
VIProductVersion "${VNUM}"
VIAddVersionKey "ProductName" "Firu Player"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "Instalador de Firu Player (instala o actualiza)"
VIAddVersionKey "CompanyName" "Firu Player"
VIAddVersionKey "LegalCopyright" "Juan Manuel Alderete Núñez, con colaboración de Gabriel Elías Sabsay"

Section
  ; carpeta que no se borra al terminar: si hace falta pedir permisos de administrador, el script se vuelve a abrir
  SetOutPath "$TEMP\FiruPlayer_instalador"
  File "/oname=instalar.ps1" "${PS1FILE}"
  File "/oname=app.zip" "${ZIPFILE}"
  ; abre el asistente (sus propias ventanas) y espera a que termine; la consola de PowerShell no se muestra
  ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy RemoteSigned -WindowStyle Hidden -File "$TEMP\FiruPlayer_instalador\instalar.ps1"' $0
  ; 1 = PowerShell no pudo correr el script (p. ej. Windows no lo dejó por estar en una carpeta de red) o se cortó
  ; con un error: que no quede en silencio
  StrCmp $0 "1" 0 +2
    MessageBox MB_ICONEXCLAMATION|MB_OK "No se pudo abrir el asistente de instalación de Firu Player.$\r$\n$\r$\nProbá de nuevo, o avisale a quien te mandó el instalador."
SectionEnd
