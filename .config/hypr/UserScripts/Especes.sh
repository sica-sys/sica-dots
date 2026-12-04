#!/usr/bin/env bash
# 🗂️ Espaces spéciaux (« tiroirs » Hyprland) : Super+Shift+Z · tuile du Bureau
#   Un espace spécial = un bureau caché qu'on ouvre / ferme par-dessus ce qu'on fait (scratchpad). Plusieurs, avec un nom.
#   Hyprland en accepte jusqu'à 97 nommés en même temps. Ta liste est dans ~/.config/hypr/UserScripts/especes.txt (un nom par ligne).
#   Especes.sh            → la fenêtre EspacesPoste.py (style HUD, 18/11 ; l'ancien menu Rofi est retiré)
#   Especes.sh ouvrir NOM → ouvre / ferme l'espace NOM (pour un raccourci ou un script)
U="$HOME/.config/hypr/UserScripts"
# Hyprland en config Lua : « hyprctl dispatch » veut une expression Lua (les anciennes commandes en clair sont ignorées)
basculer() { { date +%T; echo "ouvrir/fermer [$1]"; hyprctl dispatch "hl.dsp.workspace.toggle_special(\"$1\")"; } >> "$HOME/.cache/especes.log" 2>&1; }
[ "${1:-}" = ouvrir ] && { basculer "${2:?nom de l espace}"; exit 0; }
exec python3 "$U/EspacesPoste.py"
