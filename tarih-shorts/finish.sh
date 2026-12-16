#!/bin/sh
# Kullanim: ./finish.sh <anahtar> "<Baslik>"  -> final/<Baslik>.mp4 (H.264, -14 LUFS)
set -e
cd "$(dirname "$0")"
mkdir -p final
ffmpeg -y -loglevel error -i "out/$2.mp4" -i "out/$1.wav" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 21 \
  -maxrate 14M -bufsize 28M -tune grain -pix_fmt yuv420p -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 \
  -c:a aac -b:a 192k -movflags +faststart -shortest "final/$2.mp4"
echo "final/$2.mp4"
