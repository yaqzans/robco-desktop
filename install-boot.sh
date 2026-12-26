#!/bin/bash
# Optional: RobCo startup, shutdown and login screens for the whole computer. Needs sudo.
#   sudo ./install-boot.sh            install (Linux Mint / Ubuntu with Plymouth and slick-greeter)
#   sudo ./install-boot.sh --remove   put the old ones back
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }
SRC="$(cd "$(dirname "$0")" && pwd)"; T=/usr/share/plymouth/themes/robco; C=/etc/lightdm/slick-greeter.conf; F=/var/lib/lightdm/.config/fontconfig/fonts.conf; FONT="${ROBCO_FONT:-}"
# only the newest kernel's startup files are rebuilt: older kernels in the boot menu stay untouched as a fallback
if [ "${1:-}" = --remove ]; then
  update-alternatives --remove default.plymouth $T/robco.plymouth || true
  if [ -f $C.before-robco ]; then mv $C.before-robco $C; elif grep -q '^theme-name=RobCo$' $C 2>/dev/null; then rm -f $C; fi
  if grep -q 'login screen only' $F 2>/dev/null; then rm -f $F; fi
  update-initramfs -u; rm -rf /usr/share/plymouth/themes/robco /usr/share/themes/RobCo /usr/share/robco /usr/local/share/fonts/robco; fc-cache /usr/local/share/fonts || true; echo "Removed."; exit
fi
install -d $T /usr/share/themes/RobCo/gtk-3.0 /usr/share/robco /usr/local/share/fonts/robco
install -m644 "$SRC"/boot/plymouth/* $T/; install -m644 "$SRC"/boot/login.png /usr/share/robco/
install -m644 "$SRC"/boot/theme/index.theme /usr/share/themes/RobCo/; install -m644 "$SRC"/boot/theme/gtk-3.0/gtk.css /usr/share/themes/RobCo/gtk-3.0/
for f in "$FONT" /home/"${SUDO_USER:-none}"/.local/share/fonts/{robco,fixedsys}/FSEX302.ttf; do [ -f "$f" ] && { install -m644 "$f" /usr/local/share/fonts/robco/FSEX302.ttf; fc-cache /usr/local/share/fonts || true; break; }; done
if command -v slick-greeter >/dev/null; then
  if [ -f $C ] && ! grep -q '^theme-name=RobCo$' $C; then cp -p $C $C.before-robco; fi
  install -m644 "$SRC"/boot/slick-greeter.conf $C
  if id lightdm >/dev/null 2>&1 && [ ! -e $F ]; then install -d -o lightdm -g lightdm /var/lib/lightdm/.config /var/lib/lightdm/.config/fontconfig; install -m644 -o lightdm -g lightdm "$SRC"/boot/fonts.conf $F; fi
fi
if [ -e /usr/lib/x86_64-linux-gnu/plymouth/script.so ] || ls /usr/lib/*/plymouth/script.so >/dev/null 2>&1; then
  update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth $T/robco.plymouth 200; update-alternatives --set default.plymouth $T/robco.plymouth; update-initramfs -u
else echo "Startup screen skipped: Plymouth's script module is missing."; fi
echo "Installed. You will see it at the next restart."
