#!/bin/bash
# Filmi sıfırdan üretir: tekillik.mp4   (gerekenler: g++, ffmpeg, node, python3 + numpy scipy pillow fonttools brotli)
# Kullanım: ./yap.sh [fps]     varsayılan 60; hızlı deneme için 15
set -e; cd "$(dirname "$0")"; FPS=${1:-60}; N=$(python3 -c "print(int(99.6*$FPS))"); CH=$((FPS*2)); mkdir -p out; rm -rf seg; mkdir seg
[ -d node_modules/world-atlas ] || npm i --no-save @fontsource/literata @fontsource/jetbrains-mono @fontsource/noto-sans-cuneiform world-atlas topojson-client
export NPM_DIR="$PWD/node_modules"
python3 prep.py; python3 schedule.py; python3 audio.py
g++ -Ofast -march=native -fopenmp-simd -o render render.cpp
parca() { a=$1; b=$((a+$3)); [ $b -gt $4 ] && b=$4; f=$(printf "seg/%05d.mp4" $a)
  ./render $2 $a $b | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r $2 -i - -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
    -c:v libx264 -threads 1 -preset medium -crf 23 -maxrate 11M -bufsize 22M -aq-mode 3 -bf 2 -g 120 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv $f; }
export -f parca; seq 0 $CH $((N-1)) | xargs -P"$(nproc)" -I{} bash -c "parca {} $FPS $CH $N"
for f in seg/*.mp4; do echo "file '$PWD/$f'"; done > seg/liste.txt
ffmpeg -v error -y -f concat -safe 0 -i seg/liste.txt -i out/ses.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart tekillik.mp4
echo "hazır: tekillik.mp4"
