#!/usr/bin/env bash
# 🟩 cmatrix dans une fenêtre normale (redimensionnable, pas flottante), aux couleurs de la Cava. Relancer = fermer.
KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
if pgrep -f "class cmatrix-win" >/dev/null; then pkill -f "class cmatrix-win"; exit 0; fi
exec "$KB" --class cmatrix-win --title "cmatrix" -o background_opacity=0.85 -e bash "$HOME/.config/hypr/UserScripts/bin/cmatrix"
