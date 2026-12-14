#!/usr/bin/env bash
# agy girişini arka planda başlatır; Google bağlantısını login.log'a yazar ve
# kullanıcının vereceği kodu "in" adlı FIFO'dan bekler.
# Kodu iletmek için:  printf '%s\n' '<kod>' > "$HOME/.cache/hydrogen-ses/login/in"
# Bu betik, kod gelene ya da 1 saat dolana kadar çalışır; arka planda başlat.
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
D="$HOME/.cache/hydrogen-ses/login"
mkdir -p "$D"; rm -f "$D/in" "$D/login.log"; mkfifo "$D/in"
sleep 3600 > "$D/in" & TUTUCU=$!
agy login < "$D/in" > "$D/login.log" 2>&1
echo "LOGIN_EXIT=$?" >> "$D/login.log"
kill "$TUTUCU" 2>/dev/null
