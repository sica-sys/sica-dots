#!/usr/bin/env bash
W="$HOME/.config/hypr/waybar"
CUR=$(readlink "$W/config")
if echo "$CUR" | grep -q Cyber; then
  ln -sf "$W/configs/TOP-Default-Laptop-glass.bak" "$W/config"; notify-send Waybar "Principale"
else
  ln -sf "$W/configs/[TOP] Cyber" "$W/config"; notify-send Waybar "Cyber"
fi
# relance par WaybarStartup.sh : il applique le filtre du tiroir (sinon les éléments masqués réapparaissent)
setsid -f "$HOME/.config/hypr/scripts/WaybarStartup.sh" --restart >/dev/null 2>&1
