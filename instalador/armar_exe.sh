#!/bin/sh
# Arma «Instalar Firu Player.cmd» y «Instalar Firu Player 3.3 beta.exe» en la carpeta dist/.
# Hace falta python3 y NSIS (makensis). Correr desde la carpeta firuplayer:  sh instalador/armar_exe.sh
set -e
VERSION="3.3 beta"
VNUM="3.3.0.0"
mkdir -p dist
python3 instalador/armar_instalador.py . "dist/Instalar Firu Player.cmd"
cd instalador
makensis -V2 -DVERSION="$VERSION" -DVNUM="$VNUM" -DPS1FILE="../dist/instalar.ps1" -DZIPFILE="../dist/app.zip" \
  -DOUTFILE="../dist/Instalar Firu Player $VERSION.exe" firuplayer.nsi
cd ..
ls -la dist
