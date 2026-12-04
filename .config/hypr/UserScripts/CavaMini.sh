#!/usr/bin/env bash
# 📊 Cava dans une petite fenêtre flottante (règle « cava-mini »). Relancer = fermer.
# Détaché du terminal : la commande rend la main tout de suite.
if pgrep -f "class cava-mini" >/dev/null; then pkill -f "class cava-mini"; exit 0; fi
setsid -f kitty --class cava-mini --title "Cava" -o font_size=9 -o background_opacity=0.6 -o window_padding_width=4 cava >/dev/null 2>&1 < /dev/null
