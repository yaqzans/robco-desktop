#!/bin/bash
# Removes the terminal and restores desktop icons. Your holotapes and projects are kept.
D="$HOME/.local/share/robco"
pkill -f "$D/start.sh"; pkill -f '^python3 robco.py$'
[ -f "$D/icons-before" ] && gsettings set org.nemo.desktop show-desktop-icons "$(cat "$D/icons-before")"
rm -f "$HOME/.config/autostart/robco.desktop"; rm -rf "$D" "$HOME/.local/share/fonts/robco"
echo "Removed."
