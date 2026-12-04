#!/bin/sh
# Genera los videos de prueba en pruebas/videos (hace falta ffmpeg con drawtext).
mkdir -p videos && cd videos
ffmpeg -loglevel error -y -f lavfi -i "color=c=black:s=320x240:r=24:d=4" \
  -vf "drawtext=text='%{frame_num}':fontsize=120:fontcolor=white:x=40:y=60" -c:v prores_ks -pix_fmt yuv422p10le frames.mov
ffmpeg -loglevel error -y -f lavfi -i "testsrc2=size=1280x720:rate=24:duration=3" -f lavfi -i "sine=frequency=330:duration=3" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac plano2.mp4
ffmpeg -loglevel error -y -f lavfi -i "testsrc2=size=1280x720:rate=24:duration=30" -f lavfi -i "sine=frequency=330:duration=30" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac largo.mp4
cp frames.mov work.mov
echo "Listo: videos de prueba en pruebas/videos"
# 2.0 beta: imágenes sueltas (una chica, una grande y una "serie" para el orden natural)
ffmpeg -loglevel error -y -f lavfi -i "color=c=red:s=320x240" -frames:v 1 rojo_chico.png
ffmpeg -loglevel error -y -f lavfi -i "color=c=lime:s=1920x1080" -frames:v 1 verde_grande.png
ffmpeg -loglevel error -y -f lavfi -i "color=c=blue:s=1280x720" -frames:v 1 serie1.png
ffmpeg -loglevel error -y -f lavfi -i "color=c=yellow:s=1280x720" -frames:v 1 serie2.png
ffmpeg -loglevel error -y -f lavfi -i "color=c=magenta:s=1280x720" -frames:v 1 serie10.png
echo "Listo: imágenes de prueba"
