#!/bin/sh
# Starts the program that fits this Mac.
cd "$(dirname "$0")" || exit 1
case "$(uname -m)" in arm64) app=wifi-radar-apple ;; *) app=wifi-radar-intel ;; esac
xattr -d com.apple.quarantine "$app" 2>/dev/null
chmod +x "$app"
exec "./$app"
