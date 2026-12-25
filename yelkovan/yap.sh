#!/bin/sh
# Yelkovan: tek komutla üretim. Kullanım: ./yap.sh taslak | film | blend
set -e
K="$(cd "$(dirname "$0")" && pwd)"; B="${BLENDER:-/opt/blender/blender}"; C="$K/cikti"; HEPSI=a1,c1,c2,c3,cv,a2,c4,a3,c5,c6,c7,a4
export BLENDER_VERI="${BLENDER_VERI:-$(ls -d "$(dirname "$B")"/[0-9]*.[0-9]* | head -1)}" OMP_WAIT_POLICY=passive
[ -f "$K/motor/libzifir.so" ] && [ "$K/motor/libzifir.so" -nt "$K/motor/zifir.cpp" ] || sh "$K/motor/derle.sh"
mkdir -p "$C"
cek() { "$B" -b --factory-startup -P "$K/blender/cek.py" -- $HEPSI "$@"; }
case "$1" in
  taslak) cek --olcek .34 --oran 1 --adim 6 --ek 3 --gspp 4 --cikti "$C/taslak"
          python3 "$K/kurgu/ses.py" "$C/ses.wav"; python3 "$K/kurgu/film.py" "$C/taslak" "$C/ses.wav" "$C/Yelkovan_taslak.mp4" --adim 6 --crf 21 --en 1280 ;;
  film)   cek --gspp 10 --faz 0/2 --cikti "$C/kareler" & P=$!; cek --gspp 10 --faz 1/2 --cikti "$C/kareler"; wait $P
          python3 "$K/kurgu/ses.py" "$C/ses.wav"; python3 "$K/kurgu/film.py" "$C/kareler" "$C/ses.wav" "$C/Yelkovan.mp4" ;;
  blend)  "$B" -b --factory-startup -P "$K/blender/blend_yap.py" -- "$C/Yelkovan.blend" ;;
  *) echo "Kullanım: ./yap.sh taslak | film | blend"; exit 1 ;;
esac
