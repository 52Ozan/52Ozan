#!/bin/bash
# Filmi sıfırdan üretir: out/kara-delik.mp4
# Gerekenler (Linux): ffmpeg, Xvfb, python3-venv, curl, Montserrat yazı tipi (apt: fonts-montserrat)
# Kullanım: ./yap.sh [genişlik]     varsayılan 1920; hızlı deneme için 480
set -e; cd "$(dirname "$0")"; G=${1:-1920}; Y=$((G * 9 / 16)); mkdir -p out/ui
S=5.3.1; BL="${BLENDER:-$PWD/blender/blender-$S-linux-x64/blender}"
if [ ! -x "$BL" ]; then
  mkdir -p blender; U=https://download.blender.org/release/Blender${S%.*}
  curl -fL --output-dir blender -O "$U/blender-$S-linux-x64.tar.xz" -O "$U/blender-$S.sha256"
  (cd blender && sha256sum --ignore-missing -c "blender-$S.sha256" && tar xf "blender-$S-linux-x64.tar.xz")
fi
[ -d venv ] || { python3 -m venv venv; venv/bin/pip install -q numpy scipy pillow opencv-python-headless OpenEXR cairosvg; }

# 1) Final çekimi: 276 kare, Cycles (yarıda kalırsa kaldığı yerden sürer)
BAS=$(date +%s); "$BL" -b --python render.py -- "$PWD/out/exr$G" "$G" "$Y" 4 > out/render.log 2>&1; SN=$(($(date +%s) - BAS))

# 2) Arayüz çekimi: Blender'ın kendisi sanal ekranda açılır, her sahne ayrı oturumda
"$BL" -b --python arayuz.py -- "$PWD/out/sahne.blend" > out/sahne.log 2>&1
Xvfb :77 -screen 0 1920x1080x24 +extension GLX > /dev/null 2>&1 & X=$!; trap 'kill $X' EXIT; sleep 1
for a in "0 108" "108 204" "204 348" "348 420" "420 588"; do
  DISPLAY=:77 LIBGL_ALWAYS_SOFTWARE=1 "$BL" --gpu-backend opengl --factory-startup -p 0 0 1920 1080 out/sahne.blend \
    --python arayuz_cek.py -- "$PWD/out/ui" $a 1 >> out/arayuz.log 2>&1
done

# 3) Ses ve kurgu
venv/bin/python ses.py out/ses.wav
venv/bin/python -c "import cairosvg, sys; cairosvg.svg2png(url=sys.argv[1], write_to='out/logo.png', output_width=512)" "$(dirname "$BL")/blender-symbolic.svg"
[ -n "$SURE_METNI" ] || SURE_METNI="$((SN / 60)) dakika"
export SURE_METNI BLENDER_LOGO=out/logo.png
venv/bin/python montaj.py out/ui "out/exr$G" out/ses.wav out/kara-delik.mp4
echo "hazır: out/kara-delik.mp4"
