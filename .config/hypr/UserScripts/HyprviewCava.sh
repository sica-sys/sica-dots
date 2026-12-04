#!/usr/bin/env bash
# 🪟 Super+A : Hyprview aux couleurs de la Cava.  Calcule la couleur du moment, redémarre Hyprview seulement si elle a changé,
# puis lance le script habituel (scripts/toggle-qs-hyprview.sh).
U="$HOME/.config/hypr/UserScripts"; MEM="$HOME/.cache/hyprview-accent"; mkdir -p "$HOME/.cache"
ACC=$(python3 -c "import sys; sys.path.insert(0,'$U'); import CouleurCava as c; print('#%02x%02x%02x' % tuple(c.accent()))" 2>/dev/null)
if [ -n "$ACC" ]; then
  export SICA_ACCENT="$ACC"
  if [ "$(cat "$MEM" 2>/dev/null)" != "$ACC" ]; then       # couleur changée : on relance Hyprview pour qu'il la prenne
    pkill -u "$UID" -f 'qs .*-p .*qs-hyprview' 2>/dev/null; sleep 0.5; echo "$ACC" > "$MEM"
  fi
fi
exec bash "$HOME/.config/hypr/scripts/toggle-qs-hyprview.sh" "$@"
