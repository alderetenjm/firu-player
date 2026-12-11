#!/bin/sh
# Arma «Instalar.FiruPlayer.cmd» y «Instalar.FiruPlayer.3.5.beta.exe» en la carpeta dist/ (sin espacios: así los
# muestra GitHub en la Release).
# Hace falta python3 y NSIS (makensis). Correr desde la carpeta firuplayer:  sh instalador/armar_exe.sh
set -e
VERSION="3.5 beta"
VNUM="3.4.0.0"
mkdir -p dist
python3 instalador/armar_instalador.py . "dist/Instalar.FiruPlayer.cmd"
cd instalador
makensis -V2 -DVERSION="$VERSION" -DVNUM="$VNUM" -DPS1FILE="../dist/instalar.ps1" -DZIPFILE="../dist/app.zip" \
  -DOUTFILE="../dist/Instalar.FiruPlayer.$(echo "$VERSION" | tr ' ' '.').exe" firuplayer.nsi
cd ..
ls -la dist
