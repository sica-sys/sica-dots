#!/usr/bin/env bash
# 🪟 Menus qui suivent le thème Rofi choisi avec Super+Ctrl+R.
# Affiche le chemin d'un thème « menus-actuel.rasi » à donner à `rofi -theme`. Ce fichier reprend le thème actif de
# ~/.config/hypr/rofi/config.rasi (le dernier @theme) et s'assure que le texte des menus reste lisible quel que soit le thème.
# Il n'est réécrit que si le thème a changé. Aucun thème trouvé → Cava-Verre-opaque.
R="$HOME/.config/hypr/rofi"; CFG="$R/config.rasi"; OUT="$R/menus-actuel.rasi"; DEF="$R/themes/Cava-Verre-opaque.rasi"
t=$(grep -oP '^\s*@theme\s*"\K[^"]+' "$CFG" 2>/dev/null | tail -n1); t=${t/#\~/$HOME}
case "$t" in ""|*/menus-actuel.rasi) t=$DEF ;; esac
[ -f "$t" ] || t=$DEF
[ -f "$t" ] || { echo "$OUT"; exit 0; }
cols='listview { columns: 1; }'                                                       # une colonne, sauf thèmes plein écran (grille voulue)
grep -qE 'fullscreen:\s*true' "$t" && cols=''
txt="/* Généré par RofiMenus.sh : suit le thème choisi avec Super+Ctrl+R (ne pas modifier à la main). */
@theme \"$t\"
/* le texte des menus doit toujours s'afficher (certains thèmes, comme sidebar-v2, n'affichent que des icônes) */
element { children: [ element-icon, element-text ]; }
element-text { enabled: true; }
$cols
"
printf '%s' "$txt" | cmp -s - "$OUT" 2>/dev/null || printf '%s' "$txt" > "$OUT"
echo "$OUT"
