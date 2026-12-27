#!/bin/bash
# Installs for the current user only. No sudo. Use --no-start to install without launching.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"; DEST="$HOME/.local/share/robco"; FONTS="$HOME/.local/share/fonts/robco"
if ! python3 -c "
import gi
for n, v in (('Gtk','3.0'),('PangoCairo','1.0'),('Wnck','3.0'),('Gst','1.0')): gi.require_version(n, v)
import cairo" 2>/dev/null || ! command -v paplay parec curl >/dev/null; then
  echo "Some parts are missing. Install them, then run this again:"
  echo "  sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good gstreamer1.0-pulseaudio pulseaudio-utils curl"
  exit 1
fi
mkdir -p "$DEST/sounds" "$FONTS" "$HOME/.config/autostart"
cp "$SRC"/{robco.py,extras.py,quests.py,notices.py,start.sh,casing.jpg} "$DEST/"; rm -f "$DEST/warp.so"; gcc -O3 -march=native -shared -fPIC -o "$DEST/warp.so" "$SRC/warp.c" -pthread 2>/dev/null || echo "gcc is missing, so drawing will be slower. For full speed: sudo apt install gcc, then run this again."; cp "$SRC"/sounds/*.wav "$DEST/sounds/"; chmod +x "$DEST/start.sh"
get() { [ -s "$FONTS/$1" ] || { curl -fsSL --max-time 60 -o "$FONTS/$1.part" "$2" && mv "$FONTS/$1.part" "$FONTS/$1"; } || echo "Could not download $1; another font will be used."; }
get FSEX302.ttf https://github.com/kika/fixedsys/releases/download/v3.02.9/FSEX302.ttf
get VT323-Regular.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/vt323/VT323-Regular.ttf
fc-cache "$HOME/.local/share/fonts" || true
printf '[Desktop Entry]\nType=Application\nName=RobCo Desktop\nExec="%s/start.sh"\nX-GNOME-Autostart-enabled=true\nNoDisplay=true\n' "$DEST" > "$HOME/.config/autostart/robco.desktop"
if gsettings writable org.nemo.desktop show-desktop-icons >/dev/null 2>&1; then
  [ -f "$DEST/icons-before" ] || gsettings get org.nemo.desktop show-desktop-icons > "$DEST/icons-before"
  gsettings set org.nemo.desktop show-desktop-icons false   # the terminal takes the place of desktop icons
fi
[ "${1:-}" = --no-start ] || { setsid "$DEST/start.sh" >/dev/null 2>&1 </dev/null & }
echo "Installed. Press Super+D (Windows key + D) to see it."
