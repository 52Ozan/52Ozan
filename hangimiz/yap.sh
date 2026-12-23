#!/bin/bash
# Filmi sıfırdan üretir: hangimiz.mp4   (gerekenler: g++, ffmpeg, node, python3 + numpy scipy pillow fonttools brotli)
# Kullanım: ./yap.sh [fps]     varsayılan 60; hızlı deneme için 10
set -e; cd "$(dirname "$0")"; FPS=${1:-60}; N=$(python3 -c "print(int(82.2*$FPS))"); mkdir -p out; rm -rf seg; mkdir seg
[ -d node_modules/@fontsource/literata ] || npm i --no-save @fontsource/literata @fontsource/jetbrains-mono
export NPM_DIR="$PWD/node_modules"
python3 prep.py; python3 audio.py
g++ -Ofast -march=native -mprefer-vector-width=512 -fopenmp-simd -o render render.cpp
parca() { a=$1; b=$((a+$2)); [ $b -gt $3 ] && b=$3; f=$(printf "seg/%05d.mp4" $a)
  ./render $2 $a $b | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r $2 -i - -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
    -c:v libx264 -threads 1 -preset medium -crf 21 -maxrate 14M -bufsize 28M -aq-mode 3 -bf 2 -g 60 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv $f; }
export -f parca; seq 0 $FPS $((N-1)) | xargs -P"$(nproc)" -I{} bash -c "parca {} $FPS $N"
for f in seg/*.mp4; do echo "file '$PWD/$f'"; done > seg/liste.txt
ffmpeg -v error -y -f concat -safe 0 -i seg/liste.txt -i out/ses.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart hangimiz.mp4
echo "hazır: hangimiz.mp4"
