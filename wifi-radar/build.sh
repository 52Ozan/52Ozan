#!/bin/sh
# Builds the downloads for Windows, Mac and Linux into dist/.
set -eu
cd "$(dirname "$0")"
rm -rf dist && mkdir -p dist
build() { CGO_ENABLED=0 GOOS=$1 GOARCH=$2 go build -trimpath -ldflags "-s -w" -o "$3" . ; }
pack() { # name, program, start file
  d=dist/$1; mkdir -p "$d"; cp LICENSES.txt "$d/"; cp "packaging/$3" "$d/"
}
pack windows wifi-radar.exe "READ ME FIRST (Windows).txt"; build windows amd64 "dist/windows/Wi-Fi Radar.exe" &
pack mac wifi-radar "READ ME FIRST (Mac).txt"; cp "packaging/Wi-Fi Radar.command" dist/mac/
build darwin arm64 dist/mac/wifi-radar-apple & build darwin amd64 dist/mac/wifi-radar-intel &
pack linux wifi-radar "READ ME FIRST (Linux).txt"; build linux amd64 dist/linux/wifi-radar &
wait
chmod +x dist/mac/* dist/linux/wifi-radar
for s in windows mac linux; do (cd "dist/$s" && zip -q -X "../Wi-Fi-Radar-$s.zip" ./*); done
ls -la dist/*.zip
